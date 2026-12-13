"""forecasts

Kategori bazlı haftalık talep tahminleri (PBI-45). Tahminler python -m app.forecasts komutuyla üretilir.

Revision ID: 0017
Revises: 0016
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0017"
down_revision: str | Sequence[str] | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "forecasts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("forecast_week", sa.Date(), nullable=False),
        sa.Column("horizon", sa.Integer(), nullable=False),
        sa.Column("model_name", sa.String(length=50), nullable=False),
        sa.Column("q10", sa.Float(), nullable=False),
        sa.Column("q50", sa.Float(), nullable=False),
        sa.Column("q90", sa.Float(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("horizon >= 1", name=op.f("ck_forecasts_horizon_positive")),
        sa.CheckConstraint("q10 >= 0 AND q50 >= q10 AND q90 >= q50", name=op.f("ck_forecasts_quantiles_ordered")),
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
    # Benzersizlik kısıtının dizini category_id ile başlar; kategori filtresi onu kullanır.
    op.create_index("ix_forecasts_forecast_week", "forecasts", ["forecast_week"])


def downgrade() -> None:
    op.drop_index("ix_forecasts_forecast_week", table_name="forecasts")
    op.drop_table("forecasts")
