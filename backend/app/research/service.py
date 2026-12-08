import asyncio
import itertools
import logging
import uuid

from sqlalchemy import select

from app.core.errors import friendly_error
from app.core.statuses import RunStatus, StoryStatus
from app.core.timing import now
from app.db.models import Run, Story
from app.db.session import SessionLocal
from app.jobs.runner import enqueue, run_in_thread
from app.judge import repository as judge_repo
from app.judge.judge import Judge
from app.research import repository as research_repo
from app.research.agent import ResearchAgent
from app.runs.service import recompute_run_status
from app.scout.schemas import AnalysisResult

logger = logging.getLogger("app.research.service")


def _make_trace_callback(
    story_id: str, loop: asyncio.AbstractEventLoop, session_factory=SessionLocal
):
    """Builds the on_tool_call callback passed into ResearchAgent.research_story.

    Runs inside run_in_thread's worker thread. The shared `engine` (and its
    asyncpg connection pool) is bound to the *main* event loop, so a plain
    `asyncio.run()` here (which would spin up a second, unrelated event loop
    in this thread) fails with "attached to a different loop" the moment it
    touches a pooled connection. Instead, hand the write back to the real
    main loop via `run_coroutine_threadsafe` and block this worker thread on
    the result - correct, and still genuinely incremental (the caller sees
    the write complete before the next tool call runs).
    """

    positions = itertools.count()

    def _on_tool_call(entry: dict) -> None:
        position = next(positions)

        async def _write():
            async with session_factory() as session:
                research_repo.add_tool_call(session, uuid.UUID(story_id), position, entry)
                await session.commit()

        asyncio.run_coroutine_threadsafe(_write(), loop).result()

    return _on_tool_call


async def run_research_task(story_id: str, session_factory=SessionLocal) -> None:
    """Background research stage: agentic tool-calling loop -> brief + trace
    rows -> judge -> story.status transition.

    Concurrency is bounded by whatever scheduled this coroutine
    (enqueue_research_for_run uses jobs.runner.enqueue(), which already wraps
    the coroutine with the shared semaphore) - this task does not acquire
    the semaphore itself, to avoid a double-acquisition deadlock risk.
    """

    async with session_factory() as session:
        story = await session.get(Story, uuid.UUID(str(story_id)))

        if story is None:
            logger.warning("run_research_task: story %s not found", story_id)

            return

        try:
            story.status = StoryStatus.RESEARCHING
            # Committed below with the status, so the UI's timer can start now.
            story.research_started_at = now()
            story.research_finished_at = None
            # A retry starts a fresh trace instead of appending to the last attempt's.
            await research_repo.clear_tool_calls(session, story.id)
            await session.commit()

            finding = AnalysisResult.model_validate(story.finding)
            loop = asyncio.get_running_loop()
            on_tool_call = _make_trace_callback(story_id, loop, session_factory)
            agent = ResearchAgent()
            brief = await run_in_thread(agent.research_story, finding, on_tool_call)
            trace = list(agent.last_trace)

            await research_repo.save_research_brief(session, story.id, brief)

            # A re-run replaces the old evaluation along with the brief it judged.
            previous = await judge_repo.get_research_evaluation(session, story.id)
            if previous is not None:
                await session.delete(previous)
                # The delete must reach the database before the new evaluation
                # is added: inserts run before deletes in one flush, which would
                # break the one-evaluation-per-stage constraint.
                await session.flush()

            try:
                stage_eval = await run_in_thread(
                    Judge().evaluate_research, brief, finding, trace
                )
                session.add(
                    judge_repo.build_evaluation(
                        story.run_id, story.id, "research", stage_eval
                    )
                )
            except Exception:
                logger.exception(
                    "research judge failed for story %s - continuing (advisory only)",
                    story_id,
                )

            story.status = StoryStatus.RESEARCH_READY
            story.research_finished_at = now()
            await session.commit()
        except Exception as exc:
            logger.exception("research task failed for story %s", story_id)
            await session.rollback()
            story = await session.get(Story, uuid.UUID(str(story_id)))
            if story is not None:
                story.research_finished_at = now()
                story.status = StoryStatus.FAILED
                story.error = friendly_error(exc)
                await recompute_run_status(session, story.run_id)
                await session.commit()


async def enqueue_research_for_run(session, run_id) -> None:
    """Enqueues research only for newly-selected, still-`pending` stories -
    never re-enqueues a story whose research already started/finished, so
    calling this again later (selecting more stories mid-run) is safe."""

    run = await session.get(Run, uuid.UUID(str(run_id)))
    if run is None:
        return

    stories = (
        await session.execute(
            select(Story).where(
                Story.run_id == run.id,
                Story.selected.is_(True),
                Story.status == StoryStatus.PENDING,
            )
        )
    ).scalars().all()

    run.status = RunStatus.IN_PROGRESS
    await session.commit()

    for story in stories:
        enqueue(run_research_task(str(story.id)), key=f"research:{story.id}")
