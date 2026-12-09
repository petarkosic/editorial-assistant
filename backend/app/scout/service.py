import asyncio
import logging
import uuid

from app.core.errors import friendly_error
from app.core.settings import settings
from app.core.statuses import RunStatus
from app.core.timing import now
from app.db.models import Run, Story
from app.db.session import SessionLocal
from app.jobs.runner import run_in_thread
from app.judge import repository as judge_repo
from app.judge.judge import Judge
from app.scout.agent import NewsScoutAgent
from app.scout.rss import build_rss_url

logger = logging.getLogger("app.scout.service")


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
            
            report = await run_in_thread(
                agent.generate_scout_report, rss_url, settings.scout_max_articles
            )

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
            run.scouted_at = now()

            if isinstance(stage_eval, BaseException):
                logger.error(
                    "scout judge failed for run %s - continuing (advisory only)",
                    run_id,
                    exc_info=stage_eval,
                )
            else:
                session.add(judge_repo.build_evaluation(run.id, None, "scout", stage_eval))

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
