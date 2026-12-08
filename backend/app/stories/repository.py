import uuid
from collections.abc import Collection

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.statuses import StoryStatus
from app.db.models import Story


async def get_stories_for_run(session: AsyncSession, run_id) -> list[Story]:
    return list(
        (
            await session.execute(
                select(Story)
                .where(Story.run_id == run_id)
                .order_by(Story.created_at.asc())
            )
        ).scalars()
    )


async def get_story(session: AsyncSession, run_id, story_id) -> Story | None:
    return (
        await session.execute(
            select(Story).where(Story.id == story_id, Story.run_id == run_id)
        )
    ).scalar_one_or_none()


async def transition_story(
    session: AsyncSession,
    story_id: uuid.UUID,
    from_statuses: Collection[str],
    to_status: str,
) -> bool:
    """Move a story to `to_status` only if it is still in one of `from_statuses`.

    A single UPDATE ... WHERE status IN (...), so when two requests race the
    database lets exactly one of them win. Returns whether this call changed the
    row. The caller commits.
    """
    result = await session.execute(
        update(Story)
        .where(Story.id == story_id, Story.status.in_(list(from_statuses)))
        .values(status=to_status)
    )

    return result.rowcount == 1


async def mark_stories_selected(session: AsyncSession, run_id, story_ids: list) -> None:
    """Only affects stories of this run that are still `pending` — ids from
    another run are ignored, and a stale/late resend of an id for an
    already-selected story is a no-op, never resets its progress."""
    await session.execute(
        Story.__table__.update()
        .where(
            Story.id.in_(story_ids),
            Story.run_id == run_id,
            Story.status == StoryStatus.PENDING,
        )
        .values(selected=True)
    )
