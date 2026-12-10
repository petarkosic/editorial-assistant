import logging
import uuid
from collections.abc import Collection

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import friendly_error
from app.core.statuses import RunStatus, StoryStatus
from app.core.timing import elapsed_seconds
from app.db.models import Story
from app.db.session import get_session
from app.jobs.runner import enqueue, is_active, run_in_thread
from app.judge import repository as judge_repo
from app.judge.judge import Judge
from app.judge.schemas import EvaluationOut
from app.research import repository as research_repo
from app.research.service import run_research_task
from app.runs import repository as runs_repo
from app.runs.service import recompute_run_status
from app.scout.schemas import AnalysisResult
from app.stories import repository as repo
from app.stories.schemas import StoryDetail, UpdateDraftRequest
from app.synthesis import repository as synthesis_repo
from app.synthesis.service import enqueue_synthesis_for_story

logger = logging.getLogger("app.stories.router")

router = APIRouter(prefix="/runs/{run_id}/stories", tags=["stories"])


async def _transition_or_409(
    session, story: Story, from_statuses: Collection[str], to_status: str, action: str
) -> None:
    """Move the story to `to_status`, or raise 409 if another request got there first."""
    if await repo.transition_story(session, story.id, from_statuses, to_status):
        return

    await session.rollback()
    await session.refresh(story)

    raise HTTPException(409, detail=f"cannot {action} a story in status {story.status!r}")


def _409_if_task_active(key: str) -> None:
    """A failed task sets its story to `failed` a moment before its key is freed.
    Starting a new task in that gap would be dropped as a duplicate and leave the
    story stuck, so ask the user to try again."""
    if is_active(key):
        raise HTTPException(409, detail="The previous attempt is still finishing. Try again in a moment.")


async def _load_story_or_404(session, run_id: str, story_id: str) -> Story:
    try:
        run_uuid, story_uuid = uuid.UUID(run_id), uuid.UUID(story_id)
    except ValueError:
        raise HTTPException(404, detail="story not found")

    run = await runs_repo.get_run(session, run_uuid)
    if run is None:
        raise HTTPException(404, detail="run not found")

    story = await repo.get_story(session, run_uuid, story_uuid)
    if story is None:
        raise HTTPException(404, detail="story not found")

    return story


async def _story_detail_response(session, story: Story) -> StoryDetail:
    brief = await research_repo.get_research_brief(session, story.id)
    tool_calls = await research_repo.get_tool_calls(session, story.id)
    research_eval = await judge_repo.get_research_evaluation(session, story.id)
    draft = await synthesis_repo.get_article_draft(session, story.id)
    draft_eval = await judge_repo.get_story_evaluation(session, story.id, "draft")

    return StoryDetail(
        id=str(story.id),
        run_id=str(story.run_id),
        status=story.status,
        finding=story.finding,
        selected=story.selected,
        error=story.error,
        research_brief=brief.model_dump(mode="json") if brief else None,
        research_trace={"tool_calls": tool_calls} if tool_calls else None,
        research_evaluation=(
            EvaluationOut.model_validate(research_eval, from_attributes=True)
            if research_eval else None
        ),
        article_draft=draft.model_dump(mode="json") if draft else None,
        draft_evaluation=(
            EvaluationOut.model_validate(draft_eval, from_attributes=True)
            if draft_eval else None
        ),
        research_seconds=elapsed_seconds(
            story.research_started_at, story.research_finished_at
        ),
        synthesis_seconds=elapsed_seconds(
            story.synthesis_started_at, story.synthesis_finished_at
        ),
    )


@router.get("/{story_id}", response_model=StoryDetail)
async def get_story_detail(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    story = await _load_story_or_404(session, run_id, story_id)

    return await _story_detail_response(session, story)


@router.post("/{story_id}/approve", response_model=StoryDetail)
async def approve_story(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    story = await _load_story_or_404(session, run_id, story_id)

    if story.status == StoryStatus.RESEARCH_READY:
        from_status, to_status = StoryStatus.RESEARCH_READY, StoryStatus.SYNTHESIZING
    elif story.status == StoryStatus.DRAFT_READY:
        from_status, to_status = StoryStatus.DRAFT_READY, StoryStatus.APPROVED
    else:
        raise HTTPException(409, detail=f"cannot approve a story in status {story.status!r}")

    if to_status == StoryStatus.SYNTHESIZING:
        _409_if_task_active(f"synthesis:{story.id}")

    await _transition_or_409(session, story, {from_status}, to_status, "approve")

    if to_status == StoryStatus.APPROVED:
        await recompute_run_status(session, story.run_id)

    await session.commit()

    if to_status == StoryStatus.SYNTHESIZING:
        enqueue_synthesis_for_story(str(story.id))

    await session.refresh(story)

    return await _story_detail_response(session, story)


@router.post("/{story_id}/reject", response_model=StoryDetail)
async def reject_story(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    story = await _load_story_or_404(session, run_id, story_id)
    if story.status not in (StoryStatus.RESEARCH_READY, StoryStatus.DRAFT_READY):
        raise HTTPException(409, detail=f"cannot reject a story in status {story.status!r}")

    await _transition_or_409(
        session,
        story,
        {StoryStatus.RESEARCH_READY, StoryStatus.DRAFT_READY},
        StoryStatus.REJECTED,
        "reject",
    )
    await recompute_run_status(session, story.run_id)
    await session.commit()
    await session.refresh(story)

    return await _story_detail_response(session, story)


@router.post("/{story_id}/reconsider", response_model=StoryDetail)
async def reconsider_story(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    """Undo a rejection: back to the stage it was rejected at."""
    story = await _load_story_or_404(session, run_id, story_id)
    if story.status != StoryStatus.REJECTED:
        raise HTTPException(409, detail=f"cannot reconsider a story in status {story.status!r}")

    draft = await synthesis_repo.get_article_draft(session, story.id)
    await _transition_or_409(
        session,
        story,
        {StoryStatus.REJECTED},
        StoryStatus.DRAFT_READY if draft is not None else StoryStatus.RESEARCH_READY,
        "reconsider",
    )

    run = await runs_repo.get_run(session, story.run_id)
    if run is not None and run.status == RunStatus.DONE:
        run.status = RunStatus.IN_PROGRESS

    await session.commit()
    await session.refresh(story)

    return await _story_detail_response(session, story)


@router.post("/{story_id}/retry", response_model=StoryDetail)
async def retry_story(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    story = await _load_story_or_404(session, run_id, story_id)
    if story.status != StoryStatus.FAILED:
        raise HTTPException(409, detail=f"cannot retry a story in status {story.status!r}")

    # A story that already has a brief failed while writing: put it back at the
    # approval step rather than silently re-running synthesis without a click.
    has_brief = await research_repo.get_research_brief(session, story.id) is not None
    to_status = StoryStatus.RESEARCH_READY if has_brief else StoryStatus.RESEARCHING

    if to_status == StoryStatus.RESEARCHING:
        _409_if_task_active(f"research:{story.id}")

    await _transition_or_409(session, story, {StoryStatus.FAILED}, to_status, "retry")

    story.error = None
    run = await runs_repo.get_run(session, story.run_id)
    if run is not None and run.status == RunStatus.DONE:
        run.status = RunStatus.IN_PROGRESS

    await session.commit()

    if to_status == StoryStatus.RESEARCHING:
        enqueue(run_research_task(str(story.id)), key=f"research:{story.id}")

    await session.refresh(story)

    return await _story_detail_response(session, story)


@router.post("/{story_id}/evaluate", response_model=StoryDetail)
async def evaluate_story(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    story = await _load_story_or_404(session, run_id, story_id)
    if story.status != StoryStatus.RESEARCH_READY:
        raise HTTPException(409, detail=f"cannot evaluate a story in status {story.status!r}")

    brief = await research_repo.get_research_brief(session, story.id)
    if brief is None:
        raise HTTPException(409, detail="no research brief to evaluate yet")

    finding = AnalysisResult.model_validate(story.finding)
    trace = await research_repo.get_tool_calls(session, story.id) or None

    try:
        stage_eval = await run_in_thread(Judge().evaluate_research, brief, finding, trace)
    except Exception as exc:
        logger.exception("research evaluation failed for story %s", story.id)
        raise HTTPException(502, detail=friendly_error(exc))

    existing = await judge_repo.get_research_evaluation(session, story.id)
    if existing is not None:
        await session.delete(existing)
        await session.flush()

    session.add(judge_repo.build_evaluation(story.run_id, story.id, "research", stage_eval))

    try:
        await session.commit()
    except IntegrityError:
        # A concurrent /evaluate saved its result first (unique per story and
        # stage). Keep theirs and return the current state.
        await session.rollback()
        await session.refresh(story)

    return await _story_detail_response(session, story)


@router.put("/{story_id}/draft", response_model=StoryDetail)
async def update_draft(
    run_id: str,
    story_id: str,
    body: UpdateDraftRequest,
    session: AsyncSession = Depends(get_session),
):
    story = await _load_story_or_404(session, run_id, story_id)
    if story.status != StoryStatus.DRAFT_READY:
        raise HTTPException(409, detail=f"cannot edit a draft while the story is {story.status!r}")

    draft = await synthesis_repo.get_article_draft(session, story.id)
    brief = await research_repo.get_research_brief(session, story.id)
    if draft is None or brief is None:
        raise HTTPException(409, detail="there is no draft to edit yet")

    readable = {s.url for s in brief.sources if s.fetch_status == "ok"}
    unknown = [url for url in body.sources_cited if url not in readable]
    if unknown:
        raise HTTPException(
            422,
            detail="sources_cited may only include sources that were read: "
            + ", ".join(unknown),
        )

    updated = draft.model_copy(update={**body.model_dump(), "edited": True})
    await synthesis_repo.save_article_draft(session, story.id, updated)
    await session.commit()

    return await _story_detail_response(session, story)
