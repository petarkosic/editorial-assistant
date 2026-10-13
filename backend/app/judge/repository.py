import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Evaluation, EvaluationScoreRecord
from app.judge.schemas import StageEvaluation


def build_evaluation(
    run_id: uuid.UUID, story_id: uuid.UUID | None, stage: str, stage_eval: StageEvaluation
) -> Evaluation:
    return Evaluation(
        run_id=run_id,
        story_id=story_id,
        stage=stage,
        overall_score=stage_eval.overall_score,
        strengths=list(stage_eval.strengths),
        weaknesses=list(stage_eval.weaknesses),
        suggestions=stage_eval.suggestions,
        scores=[
            EvaluationScoreRecord(
                position=position,
                criterion=score.criterion,
                score=score.score,
                reasoning=score.reasoning,
            )
            for position, score in enumerate(stage_eval.scores)
        ],
    )


async def get_scout_evaluation(session: AsyncSession, run_id) -> Evaluation | None:
    return (
        (
            await session.execute(
                select(Evaluation)
                .where(Evaluation.run_id == run_id, Evaluation.stage == "scout")
                .order_by(Evaluation.created_at.desc())
            )
        )
        .scalars()
        .first()
    )


async def get_story_evaluation(session: AsyncSession, story_id, stage: str) -> Evaluation | None:
    return (
        (
            await session.execute(
                select(Evaluation)
                .where(Evaluation.story_id == story_id, Evaluation.stage == stage)
                .order_by(Evaluation.created_at.desc())
            )
        )
        .scalars()
        .first()
    )


async def get_research_evaluation(session: AsyncSession, story_id) -> Evaluation | None:
    return await get_story_evaluation(session, story_id, "research")
