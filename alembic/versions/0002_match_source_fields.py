"""add source fields to matches

Revision ID: 0002_match_source_fields
Revises: 0001_initial_schema
Create Date: 2026-06-30 00:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0002_match_source_fields"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("matches", sa.Column("source_name", sa.String(length=100), nullable=True))
    op.add_column("matches", sa.Column("source_event_id", sa.String(length=255), nullable=True))
    op.add_column("matches", sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True))

    op.create_unique_constraint(
        "uq_matches_source_event",
        "matches",
        ["source_name", "source_event_id"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_matches_source_event", "matches", type_="unique")
    op.drop_column("matches", "scheduled_at")
    op.drop_column("matches", "source_event_id")
    op.drop_column("matches", "source_name")
