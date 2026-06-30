"""add probability fields to model_predictions

Revision ID: 0004_model_prediction_probability_fields
Revises: 0003_training_run_registry_fields
Create Date: 2026-06-30 01:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0004_model_prediction_probability_fields"
down_revision: Union[str, Sequence[str], None] = "0003_training_run_registry_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("model_predictions", sa.Column("feature_version", sa.String(length=50), nullable=True))
    op.add_column("model_predictions", sa.Column("p_player1", sa.Numeric(precision=8, scale=7), nullable=True))
    op.add_column("model_predictions", sa.Column("p_player2", sa.Numeric(precision=8, scale=7), nullable=True))


def downgrade() -> None:
    op.drop_column("model_predictions", "p_player2")
    op.drop_column("model_predictions", "p_player1")
    op.drop_column("model_predictions", "feature_version")
