import logging
import uuid

from app.core.errors import UserFacingError, friendly_error
from app.core.statuses import StoryStatus
from app.core.timing import now
from app.db.models import Story
from app.db.session import SessionLocal
from app.jobs.runner import SYNTHESIS_SEMAPHORE, enqueue, run_in_thread
from app.judge import repository as judge_repo
from app.judge.judge import Judge
from app.research import repository as research_repo
from app.runs.service import recompute_run_status
from app.scout.schemas import AnalysisResult
from app.synthesis import repository as synthesis_repo
from app.synthesis.agent import SynthesisAgent

logger = logging.getLogger("app.synthesis.service")


async def run_synthesis_task(story_id: str, session_factory=SessionLocal) -> None:
    """Background synthesis stage: research brief -> draft -> judge ->
    `draft_ready`. Concurrency is bounded by `enqueue()`, as for research."""

    async with session_factory() as session:
        story = await session.get(Story, uuid.UUID(str(story_id)))
        if story is None:
            logger.warning("run_synthesis_task: story %s not found", story_id)

            return

        try:
            story.synthesis_started_at = now()
            story.synthesis_finished_at = None
            await session.commit()

            brief = await research_repo.get_research_brief(session, story.id)
            if brief is None:
                raise UserFacingError("There is no research brief to write from.")

            finding = AnalysisResult.model_validate(story.finding)

            draft = await run_in_thread(SynthesisAgent().synthesize, brief, finding)

            await synthesis_repo.save_article_draft(session, story.id, draft)

            # A re-synthesis replaces the draft, so its old score must not linger.
            previous = await judge_repo.get_story_evaluation(session, story.id, "draft")
            if previous is not None:
                await session.delete(previous)
                # Flush now so the delete lands before the new evaluation is added.
                await session.flush()

            try:
                stage_eval = await run_in_thread(Judge().evaluate_draft, draft, brief)
                session.add(
                    judge_repo.build_evaluation(story.run_id, story.id, "draft", stage_eval)
                )
            except Exception:
                logger.exception(
                    "draft judge failed for story %s - continuing (advisory only)",
                    story_id,
                )

            story.status = StoryStatus.DRAFT_READY
            story.synthesis_finished_at = now()
            await session.commit()
        except Exception as exc:
            logger.exception("synthesis task failed for story %s", story_id)
            await session.rollback()
            story = await session.get(Story, uuid.UUID(str(story_id)))
            if story is not None:
                story.synthesis_finished_at = now()
                story.status = StoryStatus.FAILED
                story.error = friendly_error(exc)
                await recompute_run_status(session, story.run_id)
                await session.commit()


def enqueue_synthesis_for_story(story_id: str) -> None:
    """Fire-and-forget; the caller has already set status `synthesizing`."""
    enqueue(
        run_synthesis_task(story_id),
        SYNTHESIS_SEMAPHORE,
        key=f"synthesis:{story_id}",
    )
