from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core import clock
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.stock_repository import StockRepository
from app.schemas.dashboard import DashboardSummary, Granularity, Period, TopProduct, TrendPoint

# Satış sipariş tarihine (created_at) yazılır; ciro kuralı app.domain.revenue'dadır (karar 6).
TREND_DAYS = 30
TREND_MONTHS = 12


class DashboardService:
    """Yönetici paneli özetleri (FR-17). Gün sınırları İstanbul saatine göredir."""

    def __init__(self, db: Session, now: datetime | None = None):
        self.db = db
        self.now = (now or clock.now()).astimezone(clock.BUSINESS_TZ)
        self.dashboard = DashboardRepository(db)

    def summary(self) -> DashboardSummary:
        today = clock.start_of_day(self.now)
        month_start = clock.start_of_month(self.now)
        today_sales, today_count = self.dashboard.sales(today, today + timedelta(days=1))
        yesterday_sales, _ = self.dashboard.sales(today - timedelta(days=1), today)
        month_sales, _ = self.dashboard.sales(month_start, self.now)
        prev_month_sales, _ = self.dashboard.sales(clock.add_months(month_start, -1), clock.add_months(self.now, -1))
        return DashboardSummary(
            today_sales=today_sales,
            today_order_count=today_count,
            yesterday_sales=yesterday_sales,
            month_sales=month_sales,
            prev_month_sales=prev_month_sales,
            pending_orders=self.dashboard.pending_app_orders(),
            critical_stock_count=StockRepository(self.db).critical_count(),
        )

    def sales_trend(self, granularity: Granularity) -> list[TrendPoint]:
        """Son 30 gün (günlük) ya da son 12 ay (aylık); satış olmayan dönemler 0 olarak döner."""
        if granularity == Granularity.DAY:
            start = clock.start_of_day(self.now) - timedelta(days=TREND_DAYS - 1)
            buckets = [(start + timedelta(days=i)).date() for i in range(TREND_DAYS)]
        else:
            start = clock.add_months(clock.start_of_month(self.now), -(TREND_MONTHS - 1))
            buckets = [clock.add_months(start, i).date() for i in range(TREND_MONTHS)]

        totals = self.dashboard.sales_by_bucket(granularity.value, start)
        return [
            TrendPoint(date=day, amount=totals.get(day, (Decimal("0"), 0))[0], order_count=totals.get(day, (0, 0))[1])
            for day in buckets
        ]

    def period_start(self, period: Period) -> datetime:
        if period == Period.TODAY:
            return clock.start_of_day(self.now)
        if period == Period.WEEK:
            return clock.start_of_week(self.now)
        return clock.start_of_month(self.now)

    def top_products(self, period: Period, limit: int) -> list[TopProduct]:
        rows = self.dashboard.top_products(self.period_start(period), limit)
        return [TopProduct(product_id=row[0], sku=row[1], name=row[2], quantity=row[3], revenue=row[4]) for row in rows]
