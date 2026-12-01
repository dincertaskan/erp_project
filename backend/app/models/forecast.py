from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.catalog import Category


class Forecast(Base):
    """Kategori bazli haftalik talep tahmini kaydi (PBI-45)."""

    __tablename__ = "forecasts"
    __table_args__ = (
        CheckConstraint("horizon >= 1", name="ck_forecasts_horizon_positive"),
        CheckConstraint("q10 >= 0 AND q50 >= q10 AND q90 >= q50", name="ck_forecasts_quantiles_order"),
        UniqueConstraint(
            "category_id",
            "forecast_week",
            "horizon",
            "model_name",
            name="uq_forecasts_category_week_horizon_model",
        ),
        Index("ix_forecasts_category_id_week", "category_id", "forecast_week"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"))
    forecast_week: Mapped[date] = mapped_column(Date)
    horizon: Mapped[int] = mapped_column(Integer)
    model_name: Mapped[str] = mapped_column(
        String(100),
        default="LightGBM (Kantil)",
        server_default="LightGBM (Kantil)",
    )
    q10: Mapped[float] = mapped_column(Float)
    q50: Mapped[float] = mapped_column(Float)
    q90: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    category: Mapped[Category] = relationship()
