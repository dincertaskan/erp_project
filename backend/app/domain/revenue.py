"""Ciro kuralı (karar 6): ciroya yalnızca onaylanmış ve iptal edilmemiş siparişler girer.

Müşteri istatistikleri, satış raporu ve yönetici paneli bu tanımı kullanır.
"""

from sqlalchemy import ColumnElement

from app.models import Order, OrderStatus

REVENUE_STATUSES = (OrderStatus.PREPARING, OrderStatus.SHIPPED, OrderStatus.COMPLETED)


def is_revenue() -> ColumnElement[bool]:
    """Siparişin ciroya girdiğini sınayan SQL koşulu."""
    return Order.status.in_(REVENUE_STATUSES)
