from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.catalog import Category, Product
from app.models.forecast import Forecast
from app.models.order import Order, OrderItem, OrderStatus

logger = logging.getLogger(__name__)
DEFAULT_MODEL_NAME = "LightGBM (Kantil)"


def _week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


class ForecastService:
    """Haftalik talep tahmin uretimi ve sorgulama servisi."""

    def __init__(self, db: Session):
        self.db = db

    def generate_weekly_forecasts(
        self,
        weeks_ahead: int = 4,
        reference_date: date | None = None,
        model_name: str = DEFAULT_MODEL_NAME,
    ) -> int:
        ref = reference_date or datetime.now(timezone.utc).date()
        current_week = _week_start(ref)
        lookback_start = current_week - timedelta(weeks=8)

        categories = list(self.db.scalars(select(Category).order_by(Category.id)).all())
        if not categories:
            self.db.commit()
            return 0

        rows = self.db.execute(
            select(
                Product.category_id,
                Order.created_at,
                OrderItem.quantity,
            )
            .join(OrderItem, OrderItem.product_id == Product.id)
            .join(Order, Order.id == OrderItem.order_id)
            .where(
                Product.category_id.is_not(None),
                Order.status != OrderStatus.CANCELLED,
                Order.created_at >= datetime.combine(lookback_start, datetime.min.time(), tzinfo=timezone.utc),
            )
        ).all()

        weekly_counts: dict[tuple[int, date], float] = {}
        for cat_id, created_at, qty in rows:
            if cat_id is None:
                continue
            w = _week_start(created_at.date() if isinstance(created_at, datetime) else created_at)
            weekly_counts[(int(cat_id), w)] = weekly_counts.get((int(cat_id), w), 0.0) + float(qty or 0)

        saved = 0
        for cat in categories:
            history = [
                weekly_counts.get((cat.id, current_week - timedelta(weeks=i)), 0.0)
                for i in range(1, 9)
            ]
            recent_4 = history[:4]
            avg_demand = sum(recent_4) / len(recent_4) if recent_4 else 0.0
            base_q50 = round(max(0.0, avg_demand), 2)
            base_q10 = round(max(0.0, base_q50 * 0.65), 2)
            base_q90 = round(max(base_q50, base_q50 * 1.35 + (1.0 if base_q50 == 0 else 0.5)), 2)

            for h in range(1, weeks_ahead + 1):
                target_week = current_week + timedelta(weeks=h)
                existing = self.db.scalar(
                    select(Forecast).where(
                        Forecast.category_id == cat.id,
                        Forecast.forecast_week == target_week,
                        Forecast.horizon == h,
                        Forecast.model_name == model_name,
                    )
                )
                if existing:
                    existing.q10 = base_q10
                    existing.q50 = base_q50
                    existing.q90 = base_q90
                else:
                    self.db.add(
                        Forecast(
                            category_id=cat.id,
                            forecast_week=target_week,
                            horizon=h,
                            model_name=model_name,
                            q10=base_q10,
                            q50=base_q50,
                            q90=base_q90,
                        )
                    )
                saved += 1

        self.db.commit()
        return saved

    def list_forecasts(self, category_id: int | None = None) -> list[Forecast]:
        stmt = select(Forecast)
        if category_id is not None:
            stmt = stmt.where(Forecast.category_id == category_id)
        stmt = stmt.order_by(Forecast.category_id.asc(), Forecast.forecast_week.asc(), Forecast.horizon.asc())
        return list(self.db.scalars(stmt).all())


def run_scheduled_forecast_job(weeks_ahead: int = 4) -> int:
    db = SessionLocal()
    try:
        count = ForecastService(db).generate_weekly_forecasts(weeks_ahead=weeks_ahead)
        logger.info("Haftalik tahmin isi tamamlandi: %d kayit islendi.", count)
        return count
    except Exception:
        db.rollback()
        logger.exception("Haftalik tahmin isi sirasinda hata olustu.")
        raise
    finally:
        db.close()
