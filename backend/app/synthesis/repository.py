import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ArticleDraftRecord
from app.synthesis.schemas import ArticleDraft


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
