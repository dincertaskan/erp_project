from app.domain.revenue import REVENUE_STATUSES, is_revenue
from app.models import OrderStatus


def test_revenue_statuses_exclude_pending_and_cancelled():
    assert set(REVENUE_STATUSES) == {OrderStatus.PREPARING, OrderStatus.SHIPPED, OrderStatus.COMPLETED}


def test_is_revenue_filters_on_order_status():
    condition = is_revenue()
    assert condition.left.key == "status"
    assert set(condition.right.value) == set(REVENUE_STATUSES)
