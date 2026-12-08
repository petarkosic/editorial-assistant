"""source excerpts, and one evaluation per (run, story, stage)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-07
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_CONSTRAINT = "uq_evaluations_run_story_stage"


def upgrade() -> None:
    op.add_column("brief_sources", sa.Column("excerpt", sa.Text(), nullable=True))

    # Keep the newest evaluation per (run, story, stage); scout rows have a NULL
    # story_id, hence IS NOT DISTINCT FROM.
    op.execute(
        """
        DELETE FROM evaluations e
        USING evaluations n
        WHERE e.run_id = n.run_id
          AND e.stage = n.stage
          AND e.story_id IS NOT DISTINCT FROM n.story_id
          AND (e.created_at < n.created_at
               OR (e.created_at = n.created_at AND e.id < n.id))
        """
    )

    # NULLS NOT DISTINCT needs PostgreSQL 15 or later.
    op.execute(
        f"ALTER TABLE evaluations ADD CONSTRAINT {_CONSTRAINT} "
        "UNIQUE NULLS NOT DISTINCT (run_id, story_id, stage)"
    )


def downgrade() -> None:
    op.drop_constraint(_CONSTRAINT, "evaluations", type_="unique")
    op.drop_column("brief_sources", "excerpt")
