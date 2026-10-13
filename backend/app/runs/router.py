import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.statuses import RunStatus
from app.core.timing import elapsed_seconds
from app.db.session import get_session
from app.jobs.runner import enqueue
from app.judge import repository as judge_repo
from app.judge.schemas import EvaluationOut
from app.research.service import enqueue_research_for_run
from app.runs import repository as repo
from app.runs.schemas import CreateRunRequest, RunDetail, RunSummary
from app.scout.repository import scout_report_dict
from app.scout.service import run_scout_task
from app.stories import repository as stories_repo
from app.stories.schemas import SelectStoriesRequest, StoryOut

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

    enqueue(run_scout_task(str(run.id)))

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
    stories = await stories_repo.get_stories_for_run(session, run.id)
    evaluation = await judge_repo.get_scout_evaluation(session, run.id)

    return RunDetail(
        id=str(run.id),
        status=run.status,
        source_kind=run.source_kind,
        source_query=run.source_query,
        error=run.error,
        created_at=run.created_at,
        stories=[StoryOut.model_validate(s, from_attributes=True) for s in stories],
        scout_report=scout_report_dict(run, stories),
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

    await stories_repo.mark_stories_selected(session, run.id, story_uuids)
    await session.commit()

    await enqueue_research_for_run(session, run_id)

    return await _run_detail(session, run)
