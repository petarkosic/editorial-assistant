"""stage timings on stories

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-08
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_ts = sa.DateTime(timezone=True)
_COLUMNS = (
    "research_started_at",
    "research_finished_at",
    "synthesis_started_at",
    "synthesis_finished_at",
)


def upgrade() -> None:
    for name in _COLUMNS:
        op.add_column("stories", sa.Column(name, _ts, nullable=True))


def downgrade() -> None:
    for name in reversed(_COLUMNS):
        op.drop_column("stories", name)
