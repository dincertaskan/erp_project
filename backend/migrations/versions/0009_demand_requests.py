"""demand requests table

Kaçırılan talebin kaydı (PBI-54): stokta olmayan ürün için müşterinin "Stoğa gelince haber ver" talebi.
Müşteri ve ürün başına tek açık (bildirilmemiş) talep olabilir; stok girince notified_at yazılır.

Revision ID: 0009
Revises: 0008
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | Sequence[str] | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OPEN = sa.text("notified_at IS NULL")


def upgrade() -> None:
    op.create_table(
        "demand_requests",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), server_default="1", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("notified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_demand_requests_quantity_positive")),
        sa.ForeignKeyConstraint(
            ["customer_id"],
            ["customers.id"],
            name=op.f("fk_demand_requests_customer_id_customers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name=op.f("fk_demand_requests_product_id_products"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_demand_requests")),
    )
    op.create_index(
        "uq_demand_requests_open_customer_product",
        "demand_requests",
        ["customer_id", "product_id"],
        unique=True,
        postgresql_where=OPEN,
    )
    op.create_index("ix_demand_requests_open_product_id", "demand_requests", ["product_id"], postgresql_where=OPEN)
    op.create_index("ix_demand_requests_customer_id_created_at", "demand_requests", ["customer_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_demand_requests_customer_id_created_at", table_name="demand_requests")
    op.drop_index("ix_demand_requests_open_product_id", table_name="demand_requests")
    op.drop_index("uq_demand_requests_open_customer_product", table_name="demand_requests")
    op.drop_table("demand_requests")
