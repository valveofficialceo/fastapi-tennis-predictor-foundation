"""add registry fields to training_runs

Revision ID: 0003_training_run_registry_fields
Revises: 0002_match_source_fields
Create Date: 2026-06-30 01:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0003_training_run_registry_fields"
down_revision: Union[str, Sequence[str], None] = "0002_match_source_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("training_runs", sa.Column("feature_version", sa.String(length=50), nullable=True))
    op.add_column("training_runs", sa.Column("train_window_start", sa.DateTime(timezone=True), nullable=True))
    op.add_column("training_runs", sa.Column("train_window_end", sa.DateTime(timezone=True), nullable=True))
    op.add_column("training_runs", sa.Column("validation_window_start", sa.DateTime(timezone=True), nullable=True))
    op.add_column("training_runs", sa.Column("validation_window_end", sa.DateTime(timezone=True), nullable=True))
    op.add_column("training_runs", sa.Column("lifecycle_status", sa.String(length=20), nullable=False, server_default="staging"))
    op.add_column("training_runs", sa.Column("artifact_path", sa.String(length=500), nullable=True))


def downgrade() -> None:
    op.drop_column("training_runs", "artifact_path")
    op.drop_column("training_runs", "lifecycle_status")
    op.drop_column("training_runs", "validation_window_end")
    op.drop_column("training_runs", "validation_window_start")
    op.drop_column("training_runs", "train_window_end")
    op.drop_column("training_runs", "train_window_start")
    op.drop_column("training_runs", "feature_version")
