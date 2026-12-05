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
    """Kategori bazlı haftalık talep tahmini (PBI-45).

    forecast_week tahmin edilen haftanın Pazartesi'sidir (İstanbul saati). horizon, tahminin üretildiği haftadan
    kaçıncı hafta olduğunu verir: 1 = üretildiği hafta, 2 = sonraki hafta. Böylece aynı hafta için farklı
    zamanlarda üretilmiş tahminler yan yana saklanır. Aynı kategori, hafta, ufuk ve model için tek kayıt vardır;
    tahmin yeniden üretilirse kaydın üzerine yazılır (generated_at güncellenir). q10, q50 ve q90 haftalık satış
    adedinin %10, %50 ve %90 kantilleridir.
    """

    __tablename__ = "forecasts"
    __table_args__ = (
        CheckConstraint("horizon >= 1", name="horizon_positive"),
        CheckConstraint("q10 >= 0 AND q50 >= q10 AND q90 >= q50", name="quantiles_ordered"),
        UniqueConstraint(
            "category_id", "forecast_week", "horizon", "model_name", name="uq_forecasts_category_week_horizon_model"
        ),
        Index("ix_forecasts_forecast_week", "forecast_week"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"))
    forecast_week: Mapped[date] = mapped_column(Date)
    horizon: Mapped[int] = mapped_column(Integer)
    model_name: Mapped[str] = mapped_column(String(50))
    q10: Mapped[float] = mapped_column(Float)
    q50: Mapped[float] = mapped_column(Float)
    q90: Mapped[float] = mapped_column(Float)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    category: Mapped[Category] = relationship()
