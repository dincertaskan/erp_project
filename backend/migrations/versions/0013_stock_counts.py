"""stock counts

Stok sayımı ve fark kaydı (PBI-58): sayım oturumları, ürün başına sayılan miktar ve tamamlanınca yazılan
sistem stoğu, Hazırlanıyor durumundaki siparişlerde bekleyen miktar ve fark. Farklar stoğa iki yeni hareket
türüyle işlenir: count_in (fazla), count_out (eksik).

Revision ID: 0013
Revises: 0012
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MOVEMENT_TYPES = ("in", "out", "order_out", "cancel_return")

status_enum = postgresql.ENUM("draft", "completed", "cancelled", name="stock_count_status", create_type=False)


def upgrade() -> None:
    op.execute("ALTER TYPE stock_movement_type ADD VALUE IF NOT EXISTS 'count_in'")
    op.execute("ALTER TYPE stock_movement_type ADD VALUE IF NOT EXISTS 'count_out'")
    status_enum.create(op.get_bind())
    op.create_table(
        "stock_counts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("status", status_enum, nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=False),
        sa.Column("closed_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_stock_counts_created_by_id_users"), ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["closed_by_id"], ["users.id"], name=op.f("fk_stock_counts_closed_by_id_users"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_counts")),
    )
    op.create_index("ix_stock_counts_created_at", "stock_counts", ["created_at"])
    op.create_table(
        "stock_count_lines",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("count_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("counted_qty", sa.Integer(), nullable=False),
        sa.Column("system_qty", sa.Integer(), nullable=True),
        sa.Column("reserved_qty", sa.Integer(), nullable=True),
        sa.Column("difference", sa.Integer(), nullable=True),
        sa.Column("movement_id", sa.Integer(), nullable=True),
        sa.Column("counted_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("counted_qty >= 0", name=op.f("ck_stock_count_lines_counted_qty_non_negative")),
        sa.ForeignKeyConstraint(
            ["count_id"],
            ["stock_counts.id"],
            name=op.f("fk_stock_count_lines_count_id_stock_counts"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"], ["products.id"], name=op.f("fk_stock_count_lines_product_id_products"), ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["movement_id"],
            ["stock_movements.id"],
            name=op.f("fk_stock_count_lines_movement_id_stock_movements"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_count_lines")),
        sa.UniqueConstraint("count_id", "product_id", name=op.f("uq_stock_count_lines_count_id")),
    )
    op.create_index("ix_stock_count_lines_product_id", "stock_count_lines", ["product_id"])


def downgrade() -> None:
    op.drop_index("ix_stock_count_lines_product_id", table_name="stock_count_lines")
    op.drop_table("stock_count_lines")
    op.drop_index("ix_stock_counts_created_at", table_name="stock_counts")
    op.drop_table("stock_counts")
    status_enum.drop(op.get_bind())
    # PostgreSQL enum'dan değer silinemez: sayım hareketleri giriş/çıkışa çevrilir ve tür yeniden oluşturulur.
    op.execute("ALTER TYPE stock_movement_type RENAME TO stock_movement_type_old")
    sa.Enum(*MOVEMENT_TYPES, name="stock_movement_type").create(op.get_bind())
    op.execute(
        "ALTER TABLE stock_movements ALTER COLUMN movement_type TYPE stock_movement_type USING ("
        "CASE movement_type::text WHEN 'count_in' THEN 'in' WHEN 'count_out' THEN 'out' "
        "ELSE movement_type::text END)::stock_movement_type"
    )
    op.execute("DROP TYPE stock_movement_type_old")
