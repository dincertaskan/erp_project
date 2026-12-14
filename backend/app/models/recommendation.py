from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.catalog import Category, Product
from app.models.user import User


class RecommendationStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    ADJUSTED = "adjusted"
    REJECTED = "rejected"


class StockRecommendation(Base):
    """Yönetici onayına sunulan stok sipariş önerisi (PBI-46)."""

    __tablename__ = "stock_recommendations"
    __table_args__ = (CheckConstraint("recommended_quantity >= 0", name="rec_qty_nonneg"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    forecast_week: Mapped[date] = mapped_column(Date)
    recommended_quantity: Mapped[int] = mapped_column(Integer)
    adjusted_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(
        String(20),
        default=RecommendationStatus.PENDING.value,
        server_default=RecommendationStatus.PENDING.value,
        index=True,
    )
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    product: Mapped[Product] = relationship()
    category: Mapped[Category | None] = relationship()
    decided_by: Mapped[User | None] = relationship()
