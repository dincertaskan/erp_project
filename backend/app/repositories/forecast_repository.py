from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import Date, cast, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.core import clock
from app.domain.revenue import is_revenue
from app.models import Category, Forecast, Order, OrderItem, Product


class ForecastRepository:
    def __init__(self, db: Session):
        self.db = db

    def active_category_ids(self) -> list[int]:
        return list(self.db.scalars(select(Category.id).where(Category.is_active).order_by(Category.id)))

    def weekly_sales(self, start: datetime, end: datetime) -> dict[tuple[int, date], int]:
        if self.db.get_bind().dialect.name == "postgresql":
            week = cast(func.date_trunc("week", func.timezone(clock.BUSINESS_TZ.key, Order.created_at)), Date)
            rows = self.db.execute(
                select(Product.category_id, week, func.sum(OrderItem.quantity))
                .join(OrderItem, OrderItem.product_id == Product.id)
                .join(Order, Order.id == OrderItem.order_id)
                .where(is_revenue(), Order.created_at >= start, Order.created_at < end)
                .group_by(Product.category_id, week)
            ).all()
            return {(category_id, week_start): int(quantity) for category_id, week_start, quantity in rows}

        rows = self.db.execute(
            select(Product.category_id, Order.created_at, OrderItem.quantity)
            .join(OrderItem, OrderItem.product_id == Product.id)
            .join(Order, Order.id == OrderItem.order_id)
            .where(is_revenue(), Order.created_at >= start, Order.created_at < end)
        ).all()
        totals: dict[tuple[int, date], int] = defaultdict(int)
        for category_id, created_at, quantity in rows:
            dt = created_at.replace(tzinfo=UTC) if created_at.tzinfo is None else created_at
            week_start = clock.start_of_week(dt).date()
            totals[(int(category_id), week_start)] += int(quantity)
        return dict(totals)

    def upsert(self, rows: Sequence[dict[str, Any]]) -> None:
        if not rows:
            return
        if self.db.get_bind().dialect.name == "postgresql":
            statement = insert(Forecast).values(list(rows))
            self.db.execute(
                statement.on_conflict_do_update(
                    constraint="uq_forecasts_category_week_horizon_model",
                    set_={
                        "q10": statement.excluded.q10,
                        "q50": statement.excluded.q50,
                        "q90": statement.excluded.q90,
                        "generated_at": func.now(),
                    },
                )
            )
            return

        now = clock.now()
        for row in rows:
            existing = self.db.scalar(
                select(Forecast).where(
                    Forecast.category_id == row["category_id"],
                    Forecast.forecast_week == row["forecast_week"],
                    Forecast.horizon == row["horizon"],
                    Forecast.model_name == row["model_name"],
                )
            )
            if existing is not None:
                existing.q10 = row["q10"]
                existing.q50 = row["q50"]
                existing.q90 = row["q90"]
                existing.generated_at = now
            else:
                self.db.add(Forecast(**row, generated_at=now))

    def list(
        self,
        *,
        category_id: int | None,
        week_from: date | None,
        week_to: date | None,
        offset: int,
        limit: int,
    ) -> tuple[list[Forecast], int]:
        query = select(Forecast)
        if category_id is not None:
            query = query.where(Forecast.category_id == category_id)
        if week_from is not None:
            query = query.where(Forecast.forecast_week >= week_from)
        if week_to is not None:
            query = query.where(Forecast.forecast_week <= week_to)
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        forecasts = self.db.scalars(
            query.options(joinedload(Forecast.category))
            .order_by(Forecast.forecast_week.desc(), Forecast.category_id, Forecast.horizon, Forecast.model_name)
            .offset(offset)
            .limit(limit)
        ).all()
        return list(forecasts), total
