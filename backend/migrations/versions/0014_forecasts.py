"""forecasts table

Haftalik talep tahminleri tablosu (PBI-45).

Revision ID: 0014
Revises: 0013
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | Sequence[str] | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "forecasts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("forecast_week", sa.Date(), nullable=False),
        sa.Column("horizon", sa.Integer(), nullable=False),
        sa.Column("model_name", sa.String(length=100), nullable=False),
        sa.Column("q10", sa.Float(), nullable=False),
        sa.Column("q50", sa.Float(), nullable=False),
        sa.Column("q90", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("horizon >= 1", name=op.f("ck_forecasts_horizon_positive")),
        sa.CheckConstraint("q10 >= 0 AND q50 >= q10 AND q90 >= q50", name=op.f("ck_forecasts_quantiles_order")),
        sa.ForeignKeyConstraint(
            ["category_id"], ["categories.id"], name=op.f("fk_forecasts_category_id_categories"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_forecasts")),
        sa.UniqueConstraint(
            "category_id",
            "forecast_week",
            "horizon",
            "model_name",
            name=op.f("uq_forecasts_category_week_horizon_model"),
        ),
    )
    op.create_index("ix_forecasts_category_id_week", "forecasts", ["category_id", "forecast_week"])


def downgrade() -> None:
    op.drop_index("ix_forecasts_category_id_week", table_name="forecasts")
    op.drop_table("forecasts")
