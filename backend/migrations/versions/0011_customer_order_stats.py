"""customer order stats columns

Müşteri listesi istatistiğe göre sıralanınca tüm siparişler toplanıyordu (PBI-11). İstatistikler müşteri kartında
önceden hesaplanır (app.services.customer_stats) ve sıralama indekslerle yapılır.

Mevcut veriler uygulamadaki kuralla doldurulur: ciroya yalnızca onaylanmış ve iptal edilmemiş siparişler
(preparing, shipped, completed) girer (karar 6, REVENUE_STATUSES).

Revision ID: 0011
Revises: 0010
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | Sequence[str] | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STAT_INDEXES = ("order_count", "total_spent", "last_order_at")

BACKFILL = """
UPDATE customers AS c
SET order_count = s.order_count,
    revenue_order_count = s.revenue_order_count,
    total_spent = s.total_spent,
    last_order_at = s.last_order_at
FROM (
    SELECT customer_id,
           count(*) AS order_count,
           count(*) FILTER (WHERE status IN ('preparing', 'shipped', 'completed')) AS revenue_order_count,
           coalesce(sum(total_amount) FILTER (WHERE status IN ('preparing', 'shipped', 'completed')), 0)
               AS total_spent,
           max(created_at) AS last_order_at
    FROM orders
    GROUP BY customer_id
) AS s
WHERE c.id = s.customer_id
"""


def upgrade() -> None:
    op.add_column("customers", sa.Column("order_count", sa.Integer(), server_default="0", nullable=False))
    op.add_column("customers", sa.Column("revenue_order_count", sa.Integer(), server_default="0", nullable=False))
    op.add_column(
        "customers", sa.Column("total_spent", sa.Numeric(precision=14, scale=2), server_default="0", nullable=False)
    )
    op.add_column("customers", sa.Column("last_order_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(BACKFILL)
    for column in STAT_INDEXES:
        op.create_index(f"ix_customers_{column}", "customers", [sa.text(f"{column} NULLS FIRST"), "id"])


def downgrade() -> None:
    for column in STAT_INDEXES:
        op.drop_index(f"ix_customers_{column}", table_name="customers")
    op.drop_column("customers", "last_order_at")
    op.drop_column("customers", "total_spent")
    op.drop_column("customers", "revenue_order_count")
    op.drop_column("customers", "order_count")
