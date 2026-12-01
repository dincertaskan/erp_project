"""Kargodaki siparişin tahmini teslim aralığı (PBI-59): kargo tarihinden sonra 1-3 iş günü."""

from datetime import date, datetime, timedelta

from app.core.clock import BUSINESS_TZ, as_business_time
from app.models import Order, OrderStatus

DELIVERY_MIN_BUSINESS_DAYS = 1
DELIVERY_MAX_BUSINESS_DAYS = 3
# Cumartesi ve Pazar (date.weekday())
WEEKEND_DAYS = frozenset({5, 6})


def add_business_days(start: date, days: int) -> date:
    current = start
    while days > 0:
        current += timedelta(days=1)
        if current.weekday() not in WEEKEND_DAYS:
            days -= 1
    return current


def estimated_delivery(shipped_at: datetime) -> tuple[date, date]:
    shipped_on = as_business_time(shipped_at).astimezone(BUSINESS_TZ).date()
    return (
        add_business_days(shipped_on, DELIVERY_MIN_BUSINESS_DAYS),
        add_business_days(shipped_on, DELIVERY_MAX_BUSINESS_DAYS),
    )


def delivery_window(order: Order) -> dict[str, date] | None:
    """Yalnızca yoldaki (Kargolandı) sipariş için tahmini teslim aralığı."""
    if order.status != OrderStatus.SHIPPED or order.shipped_at is None:
        return None
    earliest, latest = estimated_delivery(order.shipped_at)
    return {"earliest": earliest, "latest": latest}
