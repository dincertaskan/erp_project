"""suppliers and purchase orders

Tedarikçi ve satın alma siparişi (PBI-48): tedarikçiler, ürünün varsayılan tedarikçisi ve tedarik süresi,
satın alma siparişleri, satırları ve durum geçmişi, yıl bazlı SAT-YYYY-NNNNNN sayacı. Teslim alınan miktarlar
stoğa yeni "purchase_in" hareket türüyle işlenir; hareket purchase_order_id ile siparişe bağlanır.

Revision ID: 0016
Revises: 0015
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0016"
down_revision: str | Sequence[str] | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MOVEMENT_TYPES = ("in", "out", "order_out", "cancel_return", "count_in", "count_out")

status_enum = postgresql.ENUM(
    "draft", "ordered", "partially_received", "received", "cancelled", name="purchase_order_status", create_type=False
)


def upgrade() -> None:
    op.execute("ALTER TYPE stock_movement_type ADD VALUE IF NOT EXISTS 'purchase_in'")
    status_enum.create(op.get_bind())
    op.create_table(
        "purchase_order_code_counters",
        sa.Column("year", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("last_value", sa.Integer(), nullable=False),
        sa.CheckConstraint("last_value > 0", name=op.f("ck_purchase_order_code_counters_last_value_positive")),
        sa.PrimaryKeyConstraint("year", name=op.f("pk_purchase_order_code_counters")),
    )
    op.create_table(
        "suppliers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("contact_name", sa.String(length=100), nullable=True),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_suppliers")),
    )
    op.create_index("uq_suppliers_name_lower", "suppliers", [sa.literal_column("lower(name)")], unique=True)
    op.create_table(
        "purchase_orders",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("supplier_id", sa.Integer(), nullable=False),
        sa.Column("status", status_enum, server_default="draft", nullable=False),
        sa.Column("order_date", sa.Date(), nullable=True),
        sa.Column("expected_date", sa.Date(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_purchase_orders_created_by_id_users"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["supplier_id"],
            ["suppliers.id"],
            name=op.f("fk_purchase_orders_supplier_id_suppliers"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_purchase_orders")),
        sa.UniqueConstraint("code", name=op.f("uq_purchase_orders_code")),
    )
    op.create_index("ix_purchase_orders_created_at", "purchase_orders", ["created_at"])
    op.create_index("ix_purchase_orders_status_expected_date", "purchase_orders", ["status", "expected_date"])
    op.create_index("ix_purchase_orders_supplier_id", "purchase_orders", ["supplier_id"])
    op.create_table(
        "purchase_order_lines",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("purchase_order_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("received_qty", sa.Integer(), server_default="0", nullable=False),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_purchase_order_lines_quantity_positive")),
        sa.CheckConstraint(
            "received_qty >= 0 AND received_qty <= quantity",
            name=op.f("ck_purchase_order_lines_received_qty_in_range"),
        ),
        sa.CheckConstraint("unit_cost >= 0", name=op.f("ck_purchase_order_lines_unit_cost_non_negative")),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name=op.f("fk_purchase_order_lines_product_id_products"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["purchase_order_id"],
            ["purchase_orders.id"],
            name=op.f("fk_purchase_order_lines_purchase_order_id_purchase_orders"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_purchase_order_lines")),
        sa.UniqueConstraint("purchase_order_id", "product_id", name="uq_purchase_order_lines_order_product"),
    )
    op.create_index("ix_purchase_order_lines_product_id", "purchase_order_lines", ["product_id"])
    op.create_table(
        "purchase_order_status_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("purchase_order_id", sa.Integer(), nullable=False),
        sa.Column("from_status", status_enum, nullable=True),
        sa.Column("to_status", status_enum, nullable=False),
        sa.Column("changed_by_id", sa.Integer(), nullable=True),
        sa.Column("changed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["changed_by_id"],
            ["users.id"],
            name=op.f("fk_purchase_order_status_history_changed_by_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["purchase_order_id"],
            ["purchase_orders.id"],
            name=op.f("fk_purchase_order_status_history_purchase_order_id_purchase_orders"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_purchase_order_status_history")),
    )
    op.create_index(
        "ix_purchase_order_status_history_purchase_order_id", "purchase_order_status_history", ["purchase_order_id"]
    )
    op.add_column("products", sa.Column("supplier_id", sa.Integer(), nullable=True))
    op.add_column("products", sa.Column("lead_time_days", sa.Integer(), nullable=True))
    op.create_check_constraint(op.f("ck_products_lead_time_days_non_negative"), "products", "lead_time_days >= 0")
    op.create_index("ix_products_supplier_id", "products", ["supplier_id"])
    op.create_foreign_key(
        op.f("fk_products_supplier_id_suppliers"), "products", "suppliers", ["supplier_id"], ["id"], ondelete="SET NULL"
    )
    op.add_column("stock_movements", sa.Column("purchase_order_id", sa.Integer(), nullable=True))
    op.create_index("ix_stock_movements_purchase_order_id", "stock_movements", ["purchase_order_id"])
    op.create_foreign_key(
        op.f("fk_stock_movements_purchase_order_id_purchase_orders"),
        "stock_movements",
        "purchase_orders",
        ["purchase_order_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_stock_movements_purchase_order_id_purchase_orders"), "stock_movements", type_="foreignkey"
    )
    op.drop_index("ix_stock_movements_purchase_order_id", table_name="stock_movements")
    op.drop_column("stock_movements", "purchase_order_id")
    op.drop_constraint(op.f("fk_products_supplier_id_suppliers"), "products", type_="foreignkey")
    op.drop_index("ix_products_supplier_id", table_name="products")
    op.drop_constraint(op.f("ck_products_lead_time_days_non_negative"), "products", type_="check")
    op.drop_column("products", "lead_time_days")
    op.drop_column("products", "supplier_id")
    op.drop_index("ix_purchase_order_status_history_purchase_order_id", table_name="purchase_order_status_history")
    op.drop_table("purchase_order_status_history")
    op.drop_index("ix_purchase_order_lines_product_id", table_name="purchase_order_lines")
    op.drop_table("purchase_order_lines")
    op.drop_index("ix_purchase_orders_supplier_id", table_name="purchase_orders")
    op.drop_index("ix_purchase_orders_status_expected_date", table_name="purchase_orders")
    op.drop_index("ix_purchase_orders_created_at", table_name="purchase_orders")
    op.drop_table("purchase_orders")
    op.drop_index("uq_suppliers_name_lower", table_name="suppliers")
    op.drop_table("suppliers")
    op.drop_table("purchase_order_code_counters")
    status_enum.drop(op.get_bind())
    # PostgreSQL enum'dan değer silinemez: satın alma girişleri elle girişe çevrilir ve tür yeniden oluşturulur.
    op.execute("ALTER TYPE stock_movement_type RENAME TO stock_movement_type_old")
    sa.Enum(*MOVEMENT_TYPES, name="stock_movement_type").create(op.get_bind())
    op.execute(
        "ALTER TABLE stock_movements ALTER COLUMN movement_type TYPE stock_movement_type USING ("
        "CASE movement_type::text WHEN 'purchase_in' THEN 'in' ELSE movement_type::text END)::stock_movement_type"
    )
    op.execute("DROP TYPE stock_movement_type_old")
