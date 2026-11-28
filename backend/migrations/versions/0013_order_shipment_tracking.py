"""order shipment tracking

Kargoya verilen siparişin takip numarası ve kargo firması (PBI-59). Mevcut ve Olist'ten aktarılan siparişlerde
boş kalır; kargo tarihi için orders.shipped_at kullanılır.

Revision ID: 0013
Revises: 0011
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | Sequence[str] | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("orders", sa.Column("tracking_number", sa.String(length=40), nullable=True))
    op.add_column("orders", sa.Column("carrier", sa.String(length=40), nullable=True))


def downgrade() -> None:
    op.drop_column("orders", "carrier")
    op.drop_column("orders", "tracking_number")
