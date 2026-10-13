from sqlalchemy import select

from app.core.statuses import RunStatus, StoryStatus
from app.db.models import Run, Story

_FINISHED_STORY_STATUSES = (
    StoryStatus.APPROVED,
    StoryStatus.REJECTED,
    StoryStatus.FAILED,
)


async def recompute_run_status(session, run_id) -> None:
    """Move an in-progress run to `done` once every selected story is finished.

    Reversible: selecting or retrying a story later puts the run back to
    `in_progress`. The caller commits.
    """
    run = await session.get(Run, run_id)
    if run is None or run.status != RunStatus.IN_PROGRESS:
        return

    statuses = (
        await session.execute(
            select(Story.status).where(Story.run_id == run.id, Story.selected.is_(True))
        )
    ).scalars().all()

    if statuses and all(s in _FINISHED_STORY_STATUSES for s in statuses):
        run.status = RunStatus.DONE
