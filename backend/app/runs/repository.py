from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.statuses import RunStatus, StoryStatus
from app.db.models import Run, Story


async def create_run(
    session: AsyncSession, source_kind: str, source_query: str | None
) -> Run:
    run = Run(
        status=RunStatus.SCOUTING, source_kind=source_kind, source_query=source_query
    )
    session.add(run)

    return run


# A story is "active" while background work is running for it or about to: a
# selected story waits as `pending` until a research slot opens, so it counts.
_ACTIVE_STORY = or_(
    Story.status.in_([StoryStatus.RESEARCHING, StoryStatus.SYNTHESIZING]),
    and_(Story.selected.is_(True), Story.status == StoryStatus.PENDING),
)


async def list_runs(session: AsyncSession) -> list[tuple[Run, int, int]]:
    """Each run with its story count and how many of those stories are active."""
    stmt = (
        select(
            Run,
            func.count(Story.id),
            func.count(Story.id).filter(_ACTIVE_STORY),
        )
        .outerjoin(Story, Story.run_id == Run.id)
        .group_by(Run.id)
        .order_by(Run.created_at.desc())
    )

    rows = (await session.execute(stmt)).all()

    return [(row[0], row[1], row[2]) for row in rows]


async def run_is_busy(session: AsyncSession, run: Run) -> bool:
    """True while the run is scouting or any of its stories has work in flight."""
    if run.status == RunStatus.SCOUTING:
        return True

    active = (
        await session.execute(
            select(func.count(Story.id)).where(Story.run_id == run.id, _ACTIVE_STORY)
        )
    ).scalar_one()

    return active > 0


async def get_run(session: AsyncSession, run_id) -> Run | None:
    return (
        await session.execute(select(Run).where(Run.id == run_id))
    ).scalar_one_or_none()


async def delete_run(session: AsyncSession, run: Run) -> None:
    await session.delete(run)
