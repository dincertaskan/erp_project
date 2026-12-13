from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class _RuleColumns:
    """Birliktelik kuralının ölçüleri (PBI-55); "A alındıysa B de alınır" yönlü kuralıdır.

    support = A ile B'nin birlikte geçtiği sipariş / tüm siparişler, confidence = birlikte / A'lı siparişler,
    lift = confidence / (B'li siparişler / tüm siparişler). Tablolar python -m app.associations ile
    her seferinde baştan yazılır.
    """

    pair_count: Mapped[int] = mapped_column(Integer)
    support: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    lift: Mapped[float] = mapped_column(Float)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ProductAssociation(_RuleColumns, Base):
    """Ürün düzeyi kural: product_id'yi alanlar related_product_id'yi de aldı."""

    __tablename__ = "product_associations"
    __table_args__ = (
        CheckConstraint("product_id <> related_product_id", name="not_self"),
        CheckConstraint("pair_count > 0", name="pair_count_positive"),
        Index("ix_product_associations_related_product_id", "related_product_id"),
    )

    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    related_product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)


class CategoryAssociation(_RuleColumns, Base):
    """Kategori düzeyi kural: ürün düzeyi kural yetmediğinde birlikte alınan kategorilerden öneri için."""

    __tablename__ = "category_associations"
    __table_args__ = (
        CheckConstraint("category_id <> related_category_id", name="not_self"),
        CheckConstraint("pair_count > 0", name="pair_count_positive"),
        Index("ix_category_associations_related_category_id", "related_category_id"),
    )

    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True)
    related_category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True)
