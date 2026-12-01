"""order code counters

Sipariş kodundaki sıra numarası her yıl 000001'den başlar (PBI-10, H4). Tek bir veritabanı dizisi yerine yıl
başına bir sayaç satırı tutulur. Sayaçlar mevcut SIP-YYYY-NNNNNN kodlarından başlatılır: içinde bulunulan yılın
sırası kaldığı yerden sürer, sıfırlama bir sonraki yılın ilk siparişinden itibaren geçerli olur. Olist kodları
(OL-...) sayaçlara dahil değildir.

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
        "order_code_counters",
        sa.Column("year", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("last_value", sa.Integer(), nullable=False),
        sa.CheckConstraint("last_value > 0", name=op.f("ck_order_code_counters_last_value_positive")),
        sa.PrimaryKeyConstraint("year", name=op.f("pk_order_code_counters")),
    )
    op.execute(
        """
        INSERT INTO order_code_counters (year, last_value)
        SELECT CAST(substring(order_code FROM 5 FOR 4) AS integer),
               MAX(CAST(substring(order_code FROM 10) AS integer))
        FROM orders
        WHERE order_code ~ '^SIP-[0-9]{4}-[0-9]+$'
        GROUP BY 1
        """
    )
    op.execute("DROP SEQUENCE order_code_seq")


def downgrade() -> None:
    # Dizi tüm yılların en büyük numarasından devam eder; böylece eski davranışta da kod çakışmaz.
    op.execute("CREATE SEQUENCE order_code_seq")
    op.execute(
        "SELECT setval('order_code_seq', MAX(last_value)) FROM order_code_counters HAVING MAX(last_value) IS NOT NULL"
    )
    op.drop_table("order_code_counters")
