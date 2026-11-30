"""product reorder point

Dinamik yeniden sipariş noktası (PBI-47): ürünün satış geçmişinden hesaplanan kritik stok eşiği.
Boş değer "hesaplanmadı" demektir; o üründe elle girilen min_stock kullanılır.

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
    op.add_column("products", sa.Column("reorder_point", sa.Integer(), nullable=True))
    op.create_check_constraint(op.f("ck_products_reorder_point_non_negative"), "products", "reorder_point >= 0")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_products_reorder_point_non_negative"), "products", type_="check")
    op.drop_column("products", "reorder_point")
