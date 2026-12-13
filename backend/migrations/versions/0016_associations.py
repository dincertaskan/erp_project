"""association rules

Birlikte alınan ürünler (PBI-55): siparişlerden çıkarılan ürün ve kategori düzeyi birliktelik kuralları
(support, confidence, lift). Tablolar python -m app.associations ile tek işlemde baştan yazılır.

Revision ID: 0016
Revises: 0015
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | Sequence[str] | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _create(table: str, item: str, referred: str) -> None:
    op.create_table(
        table,
        sa.Column(f"{item}_id", sa.Integer(), nullable=False),
        sa.Column(f"related_{item}_id", sa.Integer(), nullable=False),
        sa.Column("pair_count", sa.Integer(), nullable=False),
        sa.Column("support", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("lift", sa.Float(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"{item}_id <> related_{item}_id", name=op.f(f"ck_{table}_not_self")),
        sa.CheckConstraint("pair_count > 0", name=op.f(f"ck_{table}_pair_count_positive")),
        sa.ForeignKeyConstraint(
            [f"{item}_id"], [f"{referred}.id"], name=op.f(f"fk_{table}_{item}_id_{referred}"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            [f"related_{item}_id"],
            [f"{referred}.id"],
            name=op.f(f"fk_{table}_related_{item}_id_{referred}"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(f"{item}_id", f"related_{item}_id", name=op.f(f"pk_{table}")),
    )
    op.create_index(f"ix_{table}_related_{item}_id", table, [f"related_{item}_id"])


def upgrade() -> None:
    _create("product_associations", "product", "products")
    _create("category_associations", "category", "categories")


def downgrade() -> None:
    op.drop_index("ix_category_associations_related_category_id", table_name="category_associations")
    op.drop_table("category_associations")
    op.drop_index("ix_product_associations_related_product_id", table_name="product_associations")
    op.drop_table("product_associations")
