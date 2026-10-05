"""runs, stories, research, drafts, evaluations

Revision ID: 0001
Revises:
Create Date: 2026-09-17
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_uuid = postgresql.UUID(as_uuid=True)
_ts = sa.DateTime(timezone=True)
_text_array = postgresql.ARRAY(sa.Text())
_empty_array = sa.text("'{}'::text[]")


def upgrade() -> None:
    op.create_table(
        "runs",
        sa.Column("id", _uuid, primary_key=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("source_kind", sa.String(), nullable=False),
        sa.Column("source_query", sa.String(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("analyzed_articles", sa.Integer(), nullable=True),
        sa.Column(
            "excluded_articles", _text_array, nullable=False, server_default=_empty_array
        ),
        sa.Column("scouted_at", _ts, nullable=True),
        sa.Column("created_at", _ts, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", _ts, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('scouting', 'selecting', 'in_progress', 'done', 'failed')",
            name="ck_runs_status",
        ),
    )

    op.create_table(
        "stories",
        sa.Column("id", _uuid, primary_key=True),
        sa.Column(
            "run_id",
            _uuid,
            sa.ForeignKey("runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("importance_score", sa.Integer(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("original_title", sa.Text(), nullable=False),
        sa.Column("original_link", sa.Text(), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("source", sa.String(), nullable=False, server_default="Unknown"),
        sa.Column("pub_date", _ts, nullable=True),
        sa.Column(
            "related_links", _text_array, nullable=False, server_default=_empty_array
        ),
        sa.Column("selected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", _ts, server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", _ts, server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'researching', 'research_ready', 'synthesizing', "
            "'draft_ready', 'approved', 'rejected', 'failed')",
            name="ck_stories_status",
        ),
    )
    op.create_index("ix_stories_run_id", "stories", ["run_id"])

    op.create_table(
        "research_briefs",
        sa.Column(
            "story_id",
            _uuid,
            sa.ForeignKey("stories.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("background", sa.Text(), nullable=False),
        sa.Column("key_facts", _text_array, nullable=False),
        sa.Column("open_questions", _text_array, nullable=False),
        sa.Column("fact_check_flags", _text_array, nullable=False),
        sa.Column("created_at", _ts, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "brief_sources",
        sa.Column("id", _uuid, primary_key=True),
        sa.Column(
            "story_id",
            _uuid,
            sa.ForeignKey("research_briefs.story_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("fetch_status", sa.String(), nullable=False),
        sa.Column("char_count", sa.Integer(), nullable=False),
        sa.UniqueConstraint("story_id", "position"),
    )
    op.create_index("ix_brief_sources_story_id", "brief_sources", ["story_id"])

    op.create_table(
        "research_tool_calls",
        sa.Column("id", _uuid, primary_key=True),
        sa.Column(
            "story_id",
            _uuid,
            sa.ForeignKey("stories.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("tool", sa.String(), nullable=False),
        sa.Column("query", sa.Text(), nullable=True),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("result_summary", sa.Text(), nullable=False),
        sa.Column("created_at", _ts, server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("story_id", "position"),
    )
    op.create_index(
        "ix_research_tool_calls_story_id", "research_tool_calls", ["story_id"]
    )

    op.create_table(
        "article_drafts",
        sa.Column(
            "story_id",
            _uuid,
            sa.ForeignKey("stories.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("headline", sa.Text(), nullable=False),
        sa.Column("lede", sa.Text(), nullable=False),
        sa.Column("body", _text_array, nullable=False),
        sa.Column("key_points", _text_array, nullable=False),
        sa.Column("sources_cited", _text_array, nullable=False),
        sa.Column("based_on_title", sa.Text(), nullable=False),
        sa.Column("generated_at", _ts, nullable=False),
        sa.Column("edited", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", _ts, server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "evaluations",
        sa.Column("id", _uuid, primary_key=True),
        sa.Column(
            "run_id",
            _uuid,
            sa.ForeignKey("runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "story_id",
            _uuid,
            sa.ForeignKey("stories.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("stage", sa.String(), nullable=False),
        sa.Column("overall_score", sa.Numeric(3, 2), nullable=False),
        sa.Column("strengths", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("weaknesses", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("suggestions", sa.Text(), nullable=False),
        sa.Column("created_at", _ts, server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_evaluations_run_id", "evaluations", ["run_id"])

    op.create_table(
        "evaluation_scores",
        sa.Column("id", _uuid, primary_key=True),
        sa.Column(
            "evaluation_id",
            _uuid,
            sa.ForeignKey("evaluations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("criterion", sa.String(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
    )
    op.create_index(
        "ix_evaluation_scores_evaluation_id", "evaluation_scores", ["evaluation_id"]
    )


def downgrade() -> None:
    op.drop_table("evaluation_scores")
    op.drop_table("evaluations")
    op.drop_table("article_drafts")
    op.drop_table("research_tool_calls")
    op.drop_table("brief_sources")
    op.drop_table("research_briefs")
    op.drop_table("stories")
    op.drop_table("runs")
