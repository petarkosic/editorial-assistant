import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.statuses import RunStatus, StoryStatus, check_in
from app.db.base import Base
from app.scout.schemas import AnalysisResult


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


def _created_at() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Run(Base):
    __tablename__ = "runs"
    __table_args__ = (
        CheckConstraint(check_in("status", RunStatus), name="ck_runs_status"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    status: Mapped[str] = mapped_column(
        String, nullable=False, default=RunStatus.SCOUTING
    )
    source_kind: Mapped[str] = mapped_column(String, nullable=False)
    source_query: Mapped[str | None] = mapped_column(String, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Summary of the scout stage. The findings themselves are the run's stories.
    analyzed_articles: Mapped[int | None] = mapped_column(Integer, nullable=True)
    excluded_articles: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=list
    )
    scouted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = _created_at()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class Story(Base):
    __tablename__ = "stories"
    __table_args__ = (
        CheckConstraint(check_in("status", StoryStatus), name="ck_stories_status"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # The scouted finding.
    importance_score: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    original_title: Mapped[str] = mapped_column(Text, nullable=False)
    original_link: Mapped[str] = mapped_column(Text, nullable=False)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String, nullable=False, default="Unknown")
    pub_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    related_links: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=list
    )

    selected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(
        String, nullable=False, default=StoryStatus.PENDING
    )
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    # When each stage actually ran, so the UI can show how long it took (or is
    # taking). A finish time is set on success and on failure alike.
    research_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    research_finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    synthesis_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    synthesis_finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = _created_at()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    @classmethod
    def from_finding(cls, run_id: uuid.UUID, finding: AnalysisResult) -> "Story":
        pub_date = finding.pub_date
        if pub_date is not None and pub_date.tzinfo is None:
            pub_date = pub_date.replace(tzinfo=timezone.utc)

        return cls(
            run_id=run_id,
            importance_score=finding.importance_score,
            summary=finding.summary,
            original_title=finding.original_title,
            original_link=finding.original_link,
            reasoning=finding.reasoning,
            source=finding.source,
            pub_date=pub_date,
            related_links=list(finding.description),
            selected=False,
            status=StoryStatus.PENDING,
        )

    @property
    def finding(self) -> dict:
        """The finding in its API / `AnalysisResult` shape."""
        return {
            "importance_score": self.importance_score,
            "summary": self.summary,
            "original_title": self.original_title,
            "original_link": self.original_link,
            "reasoning": self.reasoning,
            "description": list(self.related_links),
            "source": self.source,
            "pub_date": self.pub_date.isoformat() if self.pub_date else None,
        }


class ResearchBriefRecord(Base):
    """One research brief per story (the story id is the primary key)."""

    __tablename__ = "research_briefs"

    story_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stories.id", ondelete="CASCADE"),
        primary_key=True,
    )
    background: Mapped[str] = mapped_column(Text, nullable=False)
    key_facts: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    open_questions: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=list
    )
    fact_check_flags: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=list
    )
    created_at: Mapped[datetime] = _created_at()


class BriefSourceRecord(Base):
    __tablename__ = "brief_sources"
    __table_args__ = (UniqueConstraint("story_id", "position"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    story_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("research_briefs.story_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    fetch_status: Mapped[str] = mapped_column(String, nullable=False)
    char_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # The fetched page text (capped by the fetcher). NULL for briefs saved before it was kept.
    excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)


class ResearchToolCallRecord(Base):
    """One step of a story's research: a search, a fetch, or the final brief."""

    __tablename__ = "research_tool_calls"
    __table_args__ = (UniqueConstraint("story_id", "position"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    story_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    tool: Mapped[str] = mapped_column(String, nullable=False)
    query: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = _created_at()


class ArticleDraftRecord(Base):
    """One draft per story (the story id is the primary key)."""

    __tablename__ = "article_drafts"

    story_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stories.id", ondelete="CASCADE"),
        primary_key=True,
    )
    headline: Mapped[str] = mapped_column(Text, nullable=False)
    lede: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    key_points: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    sources_cited: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=list
    )
    based_on_title: Mapped[str] = mapped_column(Text, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    edited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = _created_at()


class Evaluation(Base):
    __tablename__ = "evaluations"
    # One evaluation per stage; scout rows have story_id NULL, hence NULLS NOT DISTINCT.
    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "story_id",
            "stage",
            name="uq_evaluations_run_story_stage",
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    story_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stories.id", ondelete="CASCADE"),
        nullable=True,
    )
    stage: Mapped[str] = mapped_column(String, nullable=False)
    overall_score: Mapped[float] = mapped_column(Numeric(3, 2), nullable=False)
    strengths: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    weaknesses: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    suggestions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = _created_at()

    # selectin: loaded together with the evaluation, which async sessions need.
    scores: Mapped[list["EvaluationScoreRecord"]] = relationship(
        order_by="EvaluationScoreRecord.position",
        lazy="selectin",
        cascade="all, delete-orphan",
    )


class EvaluationScoreRecord(Base):
    """One criterion's score within an evaluation."""

    __tablename__ = "evaluation_scores"

    id: Mapped[uuid.UUID] = _uuid_pk()
    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    criterion: Mapped[str] = mapped_column(String, nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
