import asyncio
import itertools
import logging
import uuid
from datetime import datetime, timezone
from urllib.parse import quote_plus

import openai
from pydantic import ValidationError
from sqlalchemy import select

from backend import repositories as repo
from backend.db import SessionLocal
from backend.models import Run, Story
from backend.statuses import RunStatus, StoryStatus
from common.config import RESEARCH_CONCURRENCY, SYNTHESIS_CONCURRENCY
from common.models import AnalysisResult
from evaluation.judge import Judge
from research_agent.agent import ResearchAgent
from scout_agent.agent import NewsScoutAgent
from synthesis_agent.agent import SynthesisAgent

logger = logging.getLogger("backend.pipeline")

def friendly_error(exc: BaseException) -> str:
    """A message that is safe to show in the UI; the full exception is logged."""
    if isinstance(exc, openai.RateLimitError):
        return "The AI provider is rate limiting requests. Wait a minute, then retry."
    if isinstance(exc, (openai.AuthenticationError, openai.PermissionDeniedError)):
        return "The AI provider rejected the API key. Check the key and try again."
    if isinstance(exc, openai.APIConnectionError):
        return "Couldn't reach the AI provider. Check the connection and try again."
    if isinstance(exc, openai.APIStatusError):
        return (
            f"The AI provider returned an error (HTTP {exc.status_code}). "
            "Try again shortly."
        )
    if isinstance(exc, ValidationError):
        return "The AI returned a response in an unexpected format. Try again."
    if isinstance(exc, (ValueError, RuntimeError)):
        return str(exc)

    return "Something went wrong. Check the server logs for details."


_GNEWS = "https://news.google.com/rss"
_GNEWS_LOCALE = "hl=en-US&gl=US&ceid=US:en"


def build_rss_url(source_kind: str, source_query: str | None) -> str:
    """Build a Google News RSS URL from a run's source."""
    if source_kind == "top_stories":
        return f"{_GNEWS}?{_GNEWS_LOCALE}"

    if source_kind == "category":
        if not source_query:
            raise ValueError("a 'category' run requires source_query")

        topic = quote_plus(source_query.strip().upper())
        
        return f"{_GNEWS}/headlines/section/topic/{topic}?{_GNEWS_LOCALE}"
        
    if source_kind == "search":
        if not source_query:
            raise ValueError("a 'search' run requires source_query")
        return f"{_GNEWS}/search?q={quote_plus(source_query.strip())}&{_GNEWS_LOCALE}"

    raise ValueError(f"unknown source_kind: {source_kind!r}")


_semaphore = asyncio.Semaphore(RESEARCH_CONCURRENCY)
# Synthesis is one short LLM call, so it gets its own limit instead of queueing
# behind long research jobs: a draft can be written while other stories research.
_synthesis_semaphore = asyncio.Semaphore(SYNTHESIS_CONCURRENCY)
_background_tasks: set[asyncio.Task] = set()


async def _bounded(coro, semaphore):
    async with semaphore:
        return await coro


def enqueue(coro, semaphore: asyncio.Semaphore | None = None) -> asyncio.Task:
    """Schedule a coroutine on the running loop behind a concurrency semaphore
    (the shared scout/research one unless another is given)."""
    task = asyncio.create_task(_bounded(coro, semaphore or _semaphore))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)

    return task


def _spawn(coro) -> asyncio.Task:
    """Schedule a coroutine WITHOUT the semaphore (already-bounded work)."""
    task = asyncio.create_task(coro)
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)

    return task


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def run_in_thread(fn, *args):
    """Run a synchronous callable in the default thread pool."""
    loop = asyncio.get_running_loop()
    
    return await loop.run_in_executor(None, fn, *args)


async def run_scout_task(run_id: str, session_factory=SessionLocal) -> None:
    """Background scout stage: RSS -> agent -> judge -> run summary + story rows.

    Uses its own DB session (never a request session). Judge failure is
    non-blocking; any other failure sets run.status='failed'.
    """
    async with session_factory() as session:
        run = await session.get(Run, uuid.UUID(str(run_id)))
        if run is None:
            logger.warning("run_scout_task: run %s not found", run_id)
            return

        try:
            run.status = RunStatus.SCOUTING
            await session.commit()

            rss_url = build_rss_url(run.source_kind, run.source_query)
            agent = NewsScoutAgent()
            report = await run_in_thread(agent.generate_scout_report, rss_url)

            # The judge reads scores and summaries, never links, so it can run
            # while the links are being decoded.
            stage_eval, resolved = await asyncio.gather(
                run_in_thread(Judge().evaluate_scout, report),
                run_in_thread(agent.resolve_original_links, report),
                return_exceptions=True,
            )
            if isinstance(resolved, BaseException):
                raise resolved

            report = resolved

            run.analyzed_articles = report.analyzed_articles
            run.excluded_articles = list(report.excluded_articles)
            run.scouted_at = datetime.now(timezone.utc)

            if isinstance(stage_eval, BaseException):
                logger.error(
                    "scout judge failed for run %s - continuing (advisory only)",
                    run_id,
                    exc_info=stage_eval,
                )
            else:
                session.add(repo.build_evaluation(run.id, None, "scout", stage_eval))

            for finding in report.important_findings:
                session.add(Story.from_finding(run.id, finding))

            run.status = RunStatus.SELECTING
            await session.commit()
            logger.info(
                "scout task complete for run %s: %d stories",
                run_id,
                len(report.important_findings),
            )
        except Exception as exc:  # hard failure -> fail the run
            logger.exception("scout task failed for run %s", run_id)
            await session.rollback()
            run = await session.get(Run, uuid.UUID(str(run_id)))
            if run is not None:
                run.status = RunStatus.FAILED
                run.error = friendly_error(exc)
                await session.commit()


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
                repo.add_tool_call(session, uuid.UUID(story_id), position, entry)
                await session.commit()

        asyncio.run_coroutine_threadsafe(_write(), loop).result()

    return _on_tool_call


async def run_research_task(story_id: str, session_factory=SessionLocal) -> None:
    """Background research stage: agentic tool-calling loop -> brief + trace
    rows -> judge -> story.status transition.

    Concurrency is bounded by whatever scheduled this coroutine
    (enqueue_research_for_run uses pipeline.enqueue(), which already wraps the
    coroutine with the module-level semaphore) - this task does not acquire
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
            story.research_started_at = _now()
            story.research_finished_at = None
            # A retry starts a fresh trace instead of appending to the last attempt's.
            await repo.clear_tool_calls(session, story.id)
            await session.commit()

            finding = AnalysisResult.model_validate(story.finding)
            loop = asyncio.get_running_loop()
            on_tool_call = _make_trace_callback(story_id, loop, session_factory)
            agent = ResearchAgent()
            brief = await run_in_thread(agent.research_story, finding, on_tool_call)
            trace = list(agent.last_trace)

            await repo.save_research_brief(session, story.id, brief)

            # A re-run replaces the old evaluation along with the brief it judged.
            previous = await repo.get_research_evaluation(session, story.id)
            if previous is not None:
                await session.delete(previous)

            try:
                stage_eval = await run_in_thread(
                    Judge().evaluate_research, brief, finding, trace
                )
                session.add(
                    repo.build_evaluation(story.run_id, story.id, "research", stage_eval)
                )
            except Exception:
                logger.exception(
                    "research judge failed for story %s - continuing (advisory only)",
                    story_id,
                )

            story.status = StoryStatus.RESEARCH_READY
            story.research_finished_at = _now()
            await session.commit()
        except Exception as exc:
            logger.exception("research task failed for story %s", story_id)
            await session.rollback()
            story = await session.get(Story, uuid.UUID(str(story_id)))
            if story is not None:
                story.research_finished_at = _now()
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
        enqueue(run_research_task(str(story.id)))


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


async def run_synthesis_task(story_id: str, session_factory=SessionLocal) -> None:
    """Background synthesis stage: research brief -> draft -> judge ->
    `draft_ready`. Concurrency is bounded by `enqueue()`, as for research."""

    async with session_factory() as session:
        story = await session.get(Story, uuid.UUID(str(story_id)))
        if story is None:
            logger.warning("run_synthesis_task: story %s not found", story_id)

            return

        try:
            story.synthesis_started_at = _now()
            story.synthesis_finished_at = None
            await session.commit()

            brief = await repo.get_research_brief(session, story.id)
            if brief is None:
                raise RuntimeError("There is no research brief to write from.")

            finding = AnalysisResult.model_validate(story.finding)

            draft = await run_in_thread(SynthesisAgent().synthesize, brief, finding)

            await repo.save_article_draft(session, story.id, draft)

            # A re-synthesis replaces the draft, so its old score must not linger.
            previous = await repo.get_story_evaluation(session, story.id, "draft")
            if previous is not None:
                await session.delete(previous)

            try:
                stage_eval = await run_in_thread(Judge().evaluate_draft, draft, brief)
                session.add(
                    repo.build_evaluation(story.run_id, story.id, "draft", stage_eval)
                )
            except Exception:
                logger.exception(
                    "draft judge failed for story %s - continuing (advisory only)",
                    story_id,
                )

            story.status = StoryStatus.DRAFT_READY
            story.synthesis_finished_at = _now()
            await session.commit()
        except Exception as exc:
            logger.exception("synthesis task failed for story %s", story_id)
            await session.rollback()
            story = await session.get(Story, uuid.UUID(str(story_id)))
            if story is not None:
                story.synthesis_finished_at = _now()
                story.status = StoryStatus.FAILED
                story.error = friendly_error(exc)
                await recompute_run_status(session, story.run_id)
                await session.commit()


def enqueue_synthesis_for_story(story_id: str) -> None:
    """Fire-and-forget; the caller has already set status `synthesizing`."""
    enqueue(run_synthesis_task(story_id), _synthesis_semaphore)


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
                story.research_finished_at = _now()
            else:
                story.synthesis_finished_at = _now()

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
        enqueue(run_research_task(str(story_id)))
