from sqlalchemy import select

from app.core.statuses import RunStatus, StoryStatus
from app.core.timing import now
from app.db.models import Run, Story
from app.db.session import SessionLocal
from app.jobs.runner import enqueue
from app.research.service import run_research_task


async def reconcile_orphans(session_factory=SessionLocal) -> None:
    """Startup sweep for work lost to a restart (tasks live in-process).

    A story stuck mid-stage or a run stuck scouting is failed, so the UI can
    show it and offer a retry. Stories that were selected but still waiting in
    the queue have not started, so they are simply queued again.
    """
    async with session_factory() as session:
        stuck_runs = (
            await session.execute(
                select(Run).where(Run.status == RunStatus.SCOUTING)
            )
        ).scalars().all()

        for run in stuck_runs:
            run.status = RunStatus.FAILED
            run.error = "interrupted by restart"

        orphans = (
            await session.execute(
                select(Story).where(
                    Story.status.in_(
                        [StoryStatus.RESEARCHING, StoryStatus.SYNTHESIZING]
                    )
                )
            )
        ).scalars().all()

        for story in orphans:
            # Stop the clock too, or its timer would keep counting after a restart.
            if story.status == StoryStatus.RESEARCHING:
                story.research_finished_at = now()
            else:
                story.synthesis_finished_at = now()

            story.status = StoryStatus.FAILED
            story.error = "interrupted by restart"

        queued_ids = (
            await session.execute(
                select(Story.id).where(
                    Story.selected.is_(True), Story.status == StoryStatus.PENDING
                )
            )
        ).scalars().all()

        await session.commit()

    for story_id in queued_ids:
        enqueue(run_research_task(str(story_id)), key=f"research:{story_id}")
