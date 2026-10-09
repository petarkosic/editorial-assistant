import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend import pipeline
from backend import repositories as repo
from backend.db import get_session
from backend.models import Story
from backend.statuses import RunStatus, StoryStatus
from backend.timing import elapsed_seconds
from backend.schemas import (
    CreateRunRequest,
    EvaluationOut,
    RunDetail,
    RunSummary,
    SelectStoriesRequest,
    StoryDetail,
    StoryOut,
    UpdateDraftRequest,
)
from common.models import AnalysisResult
from evaluation.judge import Judge

router = APIRouter(prefix="/runs", tags=["runs"])


def _parse_uuid(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw)
    except ValueError:
        raise HTTPException(status_code=404, detail="run not found")


def _summary(run, story_count: int = 0, is_busy: bool = False) -> RunSummary:
    return RunSummary(
        is_busy=is_busy,
        id=str(run.id),
        status=run.status,
        source_kind=run.source_kind,
        source_query=run.source_query,
        error=run.error,
        created_at=run.created_at,
        story_count=story_count,
    )


@router.post("", response_model=RunSummary, status_code=202)
async def create_run(
    body: CreateRunRequest,
    session: AsyncSession = Depends(get_session),
):
    run = await repo.create_run(session, body.source_kind, body.source_query)
    await session.flush()
    await session.commit()

    pipeline.enqueue(pipeline.run_scout_task(str(run.id)))
    
    return _summary(run, story_count=0, is_busy=True)


@router.get("", response_model=list[RunSummary])
async def list_runs(
    session: AsyncSession = Depends(get_session),
):
    rows = await repo.list_runs(session)

    return [
        _summary(run, count, is_busy=run.status == RunStatus.SCOUTING or active > 0)
        for run, count, active in rows
    ]


async def _run_detail(session, run) -> RunDetail:
    stories = await repo.get_stories_for_run(session, run.id)
    evaluation = await repo.get_scout_evaluation(session, run.id)

    return RunDetail(
        id=str(run.id),
        status=run.status,
        source_kind=run.source_kind,
        source_query=run.source_query,
        error=run.error,
        created_at=run.created_at,
        stories=[StoryOut.model_validate(s, from_attributes=True) for s in stories],
        scout_report=repo.scout_report_dict(run, stories),
        scout_evaluation=(
            EvaluationOut.model_validate(evaluation, from_attributes=True)
            if evaluation is not None
            else None
        ),
        scout_seconds=(
            elapsed_seconds(run.created_at, run.scouted_at)
            if run.scouted_at is not None or run.status == RunStatus.SCOUTING
            else None
        ),
    )


@router.get("/{run_id}", response_model=RunDetail)
async def get_run(
    run_id: str,
    session: AsyncSession = Depends(get_session),
):
    run = await repo.get_run(session, _parse_uuid(run_id))
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")

    return await _run_detail(session, run)


@router.delete("/{run_id}", status_code=204)
async def delete_run(
    run_id: str,
    session: AsyncSession = Depends(get_session),
):
    run = await repo.get_run(session, _parse_uuid(run_id))
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")

    if await repo.run_is_busy(session, run):
        raise HTTPException(
            409, detail="This run is still working. Wait for it to finish, then delete it."
        )

    await repo.delete_run(session, run)

    await session.commit()


async def _load_story_or_404(session, run_id: str, story_id: str) -> Story:
    try:
        run_uuid, story_uuid = uuid.UUID(run_id), uuid.UUID(story_id)
    except ValueError:
        raise HTTPException(404, detail="story not found")

    run = await repo.get_run(session, run_uuid)
    if run is None:
        raise HTTPException(404, detail="run not found")

    story = await repo.get_story(session, run_uuid, story_uuid)
    if story is None:
        raise HTTPException(404, detail="story not found")

    return story


async def _story_detail_response(session, story: Story) -> StoryDetail:
    brief = await repo.get_research_brief(session, story.id)
    tool_calls = await repo.get_tool_calls(session, story.id)
    research_eval = await repo.get_research_evaluation(session, story.id)
    draft = await repo.get_article_draft(session, story.id)
    draft_eval = await repo.get_story_evaluation(session, story.id, "draft")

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


@router.post("/{run_id}/select", status_code=202, response_model=RunDetail)
async def select_stories(
    run_id: str,
    body: SelectStoriesRequest,
    session: AsyncSession = Depends(get_session),
):
    try:
        run_uuid = uuid.UUID(run_id)
    except ValueError:
        raise HTTPException(404, detail="run not found")
        
    run = await repo.get_run(session, run_uuid)
    if run is None:
        raise HTTPException(404, detail="run not found")
    if run.status not in (RunStatus.SELECTING, RunStatus.IN_PROGRESS, RunStatus.DONE):
        raise HTTPException(409, detail=f"cannot select stories while run is {run.status!r}")

    try:
        story_uuids = [uuid.UUID(sid) for sid in body.story_ids]
    except ValueError:
        raise HTTPException(422, detail="story_ids must be valid uuids")

    await repo.mark_stories_selected(session, run.id, story_uuids)
    await session.commit()

    await pipeline.enqueue_research_for_run(session, run_id)

    return await _run_detail(session, run)


@router.get("/{run_id}/stories/{story_id}", response_model=StoryDetail)
async def get_story_detail(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    story = await _load_story_or_404(session, run_id, story_id)
    
    return await _story_detail_response(session, story)


@router.post("/{run_id}/stories/{story_id}/approve", response_model=StoryDetail)
async def approve_story(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    story = await _load_story_or_404(session, run_id, story_id)

    if story.status == StoryStatus.RESEARCH_READY:
        story.status = StoryStatus.SYNTHESIZING
        await session.commit()

        pipeline.enqueue_synthesis_for_story(str(story.id))
    elif story.status == StoryStatus.DRAFT_READY:
        story.status = StoryStatus.APPROVED
        await pipeline.recompute_run_status(session, story.run_id)
        await session.commit()
    else:
        raise HTTPException(409, detail=f"cannot approve a story in status {story.status!r}")

    return await _story_detail_response(session, story)


@router.post("/{run_id}/stories/{story_id}/reject", response_model=StoryDetail)
async def reject_story(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    story = await _load_story_or_404(session, run_id, story_id)
    if story.status not in (StoryStatus.RESEARCH_READY, StoryStatus.DRAFT_READY):
        raise HTTPException(409, detail=f"cannot reject a story in status {story.status!r}")
    story.status = StoryStatus.REJECTED
    await pipeline.recompute_run_status(session, story.run_id)

    await session.commit()

    return await _story_detail_response(session, story)


@router.post("/{run_id}/stories/{story_id}/reconsider", response_model=StoryDetail)
async def reconsider_story(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    """Undo a rejection: back to the stage it was rejected at."""
    story = await _load_story_or_404(session, run_id, story_id)
    if story.status != StoryStatus.REJECTED:
        raise HTTPException(409, detail=f"cannot reconsider a story in status {story.status!r}")

    draft = await repo.get_article_draft(session, story.id)
    story.status = (
        StoryStatus.DRAFT_READY if draft is not None else StoryStatus.RESEARCH_READY
    )

    run = await repo.get_run(session, story.run_id)
    if run is not None and run.status == RunStatus.DONE:
        run.status = RunStatus.IN_PROGRESS

    await session.commit()

    return await _story_detail_response(session, story)


@router.post("/{run_id}/stories/{story_id}/retry", response_model=StoryDetail)
async def retry_story(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    story = await _load_story_or_404(session, run_id, story_id)
    if story.status != StoryStatus.FAILED:
        raise HTTPException(409, detail=f"cannot retry a story in status {story.status!r}")

    story.error = None
    run = await repo.get_run(session, story.run_id)
    if run is not None and run.status == RunStatus.DONE:
        run.status = RunStatus.IN_PROGRESS

    # A story that already has a brief failed while writing: put it back at the
    # approval step rather than silently re-running synthesis without a click.
    if await repo.get_research_brief(session, story.id) is not None:
        story.status = StoryStatus.RESEARCH_READY
        await session.commit()
    else:
        story.status = StoryStatus.RESEARCHING
        await session.commit()

        pipeline.enqueue(pipeline.run_research_task(str(story.id)))

    return await _story_detail_response(session, story)


@router.post("/{run_id}/stories/{story_id}/evaluate", response_model=StoryDetail)
async def evaluate_story(
    run_id: str, story_id: str, session: AsyncSession = Depends(get_session)
):
    story = await _load_story_or_404(session, run_id, story_id)
    if story.status != StoryStatus.RESEARCH_READY:
        raise HTTPException(409, detail=f"cannot evaluate a story in status {story.status!r}")

    brief = await repo.get_research_brief(session, story.id)
    if brief is None:
        raise HTTPException(409, detail="no research brief to evaluate yet")

    finding = AnalysisResult.model_validate(story.finding)
    trace = await repo.get_tool_calls(session, story.id) or None

    stage_eval = await pipeline.run_in_thread(
        Judge().evaluate_research, brief, finding, trace
    )

    existing = await repo.get_research_evaluation(session, story.id)
    if existing is not None:
        await session.delete(existing)
        await session.flush()

    session.add(repo.build_evaluation(story.run_id, story.id, "research", stage_eval))

    await session.commit()

    return await _story_detail_response(session, story)


@router.put("/{run_id}/stories/{story_id}/draft", response_model=StoryDetail)
async def update_draft(
    run_id: str,
    story_id: str,
    body: UpdateDraftRequest,
    session: AsyncSession = Depends(get_session),
):
    story = await _load_story_or_404(session, run_id, story_id)
    if story.status != StoryStatus.DRAFT_READY:
        raise HTTPException(409, detail=f"cannot edit a draft while the story is {story.status!r}")

    draft = await repo.get_article_draft(session, story.id)
    brief = await repo.get_research_brief(session, story.id)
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
    await repo.save_article_draft(session, story.id, updated)
    await session.commit()

    return await _story_detail_response(session, story)
