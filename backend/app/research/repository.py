import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BriefSourceRecord, ResearchBriefRecord, ResearchToolCallRecord
from app.research.schemas import ResearchBrief, SourceDocument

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
            excerpt=source.excerpt,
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
            SourceDocument(
                url=s.url,
                fetch_status=s.fetch_status,
                char_count=s.char_count,
                excerpt=s.excerpt or "",
            )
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
