from sqlalchemy import select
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
