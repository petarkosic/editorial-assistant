import uuid

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import (
    ArticleDraftRecord,
    BriefSourceRecord,
    Evaluation,
    EvaluationScoreRecord,
    ResearchBriefRecord,
    ResearchToolCallRecord,
    Run,
    Story,
)
from backend.statuses import RunStatus, StoryStatus
from common.models import ArticleDraft, ResearchBrief, SourceDocument
from evaluation.judge import StageEvaluation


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


def scout_report_dict(run: Run, stories: list[Story]) -> dict | None:
    """The scout report in the shape the API serves, rebuilt from the run and its
    stories. None until scouting has finished."""
    if run.scouted_at is None:
        return None

    return {
        "generated_at": run.scouted_at.isoformat(),
        "analyzed_articles": run.analyzed_articles or 0,
        "important_findings": [s.finding for s in stories],
        "excluded_articles": list(run.excluded_articles),
    }


# --- research brief ---------------------------------------------------------


async def save_research_brief(
    session: AsyncSession, story_id: uuid.UUID, brief: ResearchBrief
) -> None:
    """Replace the story's brief (and its sources) with `brief`."""
    existing = await session.get(ResearchBriefRecord, story_id)
    if existing is not None:
        await session.delete(existing)
        await session.flush()

    session.add(
        ResearchBriefRecord(
            story_id=story_id,
            background=brief.background,
            key_facts=list(brief.key_facts),
            open_questions=list(brief.open_questions),
            fact_check_flags=list(brief.fact_check_flags),
        )
    )
    await session.flush()

    session.add_all(
        BriefSourceRecord(
            story_id=story_id,
            position=position,
            url=source.url,
            fetch_status=source.fetch_status,
            char_count=source.char_count,
        )
        for position, source in enumerate(brief.sources)
    )


async def get_research_brief(
    session: AsyncSession, story_id: uuid.UUID
) -> ResearchBrief | None:
    row = await session.get(ResearchBriefRecord, story_id)
    if row is None:
        return None

    sources = (
        await session.execute(
            select(BriefSourceRecord)
            .where(BriefSourceRecord.story_id == story_id)
            .order_by(BriefSourceRecord.position)
        )
    ).scalars()

    return ResearchBrief(
        background=row.background,
        key_facts=list(row.key_facts),
        open_questions=list(row.open_questions),
        fact_check_flags=list(row.fact_check_flags),
        sources=[
            SourceDocument(url=s.url, fetch_status=s.fetch_status, char_count=s.char_count)
            for s in sources
        ],
    )


# --- research tool calls (the research trace) --------------------------------


async def clear_tool_calls(session: AsyncSession, story_id: uuid.UUID) -> None:
    await session.execute(
        delete(ResearchToolCallRecord).where(ResearchToolCallRecord.story_id == story_id)
    )


def add_tool_call(
    session: AsyncSession, story_id: uuid.UUID, position: int, entry: dict
) -> None:
    args = entry.get("args") or {}
    query, url = args.get("query"), args.get("url")

    session.add(
        ResearchToolCallRecord(
            story_id=story_id,
            position=position,
            tool=entry["tool"],
            query=query if isinstance(query, str) else None,
            url=url if isinstance(url, str) else None,
            result_summary=entry.get("result_summary", ""),
        )
    )


async def get_tool_calls(session: AsyncSession, story_id: uuid.UUID) -> list[dict]:
    rows = (
        await session.execute(
            select(ResearchToolCallRecord)
            .where(ResearchToolCallRecord.story_id == story_id)
            .order_by(ResearchToolCallRecord.position)
        )
    ).scalars()

    def args_of(row: ResearchToolCallRecord) -> dict:
        if row.query is not None:
            return {"query": row.query}
        if row.url is not None:
            return {"url": row.url}

        return {}

    return [
        {"tool": r.tool, "args": args_of(r), "result_summary": r.result_summary}
        for r in rows
    ]


# --- article draft -----------------------------------------------------------


async def save_article_draft(
    session: AsyncSession, story_id: uuid.UUID, draft: ArticleDraft
) -> None:
    record = await session.get(ArticleDraftRecord, story_id)
    if record is None:
        record = ArticleDraftRecord(story_id=story_id)
        session.add(record)

    record.headline = draft.headline
    record.lede = draft.lede
    record.body = list(draft.body)
    record.key_points = list(draft.key_points)
    record.sources_cited = list(draft.sources_cited)
    record.based_on_title = draft.based_on_title
    record.generated_at = draft.generated_at
    record.edited = draft.edited


async def get_article_draft(
    session: AsyncSession, story_id: uuid.UUID
) -> ArticleDraft | None:
    row = await session.get(ArticleDraftRecord, story_id)
    if row is None:
        return None

    return ArticleDraft(
        headline=row.headline,
        lede=row.lede,
        body=list(row.body),
        key_points=list(row.key_points),
        sources_cited=list(row.sources_cited),
        based_on_title=row.based_on_title,
        generated_at=row.generated_at,
        edited=row.edited,
    )


# --- evaluations ------------------------------------------------------------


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
