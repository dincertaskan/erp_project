"""Müşteri kartındaki önceden hesaplanmış sipariş istatistikleri (PBI-11).

order_count tüm siparişleri, revenue_order_count ve total_spent yalnızca ciroya giren siparişleri (karar 6:
REVENUE_STATUSES) sayar; last_order_at son siparişin oluşturulma zamanıdır. Değerler her seferinde siparişlerden
yeniden toplanır, artırıp azaltılmaz; böylece tek bir kural vardır ve sapma birikmez.

Sipariş oluşturan ya da durumunu değiştiren kod refresh'i aynı işlemde çağırır. Müşteri satırı önce kilitlenir
(FOR NO KEY UPDATE): aynı müşteriye eşzamanlı iki sipariş girilirse ikincisi birincinin commit'ini bekler ve
toplamayı onun siparişini de görerek yapar. Bu kilit, sipariş eklerken yabancı anahtarın aldığı FOR KEY SHARE
kilidiyle çakışmaz.
"""

from collections.abc import Iterable
from decimal import Decimal

from sqlalchemy import Select, func, select, update
from sqlalchemy.orm import Session

from app.models import Customer, Order
from app.repositories.customer_repository import REVENUE_STATUSES


def _aggregate():
    is_revenue = Order.status.in_(REVENUE_STATUSES)
    return (
        func.count().label("order_count"),
        func.count().filter(is_revenue).label("revenue_order_count"),
        func.coalesce(func.sum(Order.total_amount).filter(is_revenue), 0).label("total_spent"),
        func.max(Order.created_at).label("last_order_at"),
    )


def refresh(db: Session, customer_id: int) -> None:
    """Tek müşterinin istatistiklerini yeniden hesaplar. Commit çağıranındır.

    Oturum autoflush kullanmaz (SessionLocal); bekleyen sipariş değişiklikleri toplamadan önce yazılır.
    """
    db.flush()
    customer = db.scalar(
        select(Customer)
        .where(Customer.id == customer_id)
        .with_for_update(key_share=True)
        .execution_options(populate_existing=True)
    )
    if customer is None:
        return
    row = db.execute(select(*_aggregate()).where(Order.customer_id == customer_id)).one()
    customer.order_count = row.order_count
    customer.revenue_order_count = row.revenue_order_count
    customer.total_spent = Decimal(row.total_spent)
    customer.last_order_at = row.last_order_at


def refresh_many(db: Session, customer_ids: Iterable[int] | Select) -> None:
    """Toplu yeniden hesaplama (Olist aktarımı, seed): tek UPDATE … FROM sorgusu.

    customer_ids bir id listesi ya da id seçen bir sorgu olabilir. Siparişi kalmayan müşteriler sıfırlanır.
    """
    ids = customer_ids if isinstance(customer_ids, Select) else list(customer_ids)
    db.flush()
    stats = (
        select(Order.customer_id.label("customer_id"), *_aggregate())
        .where(Order.customer_id.in_(ids))
        .group_by(Order.customer_id)
        .subquery()
    )
    # Önce sıfırlanır, sonra siparişi olanlar toplamla güncellenir (UPDATE … FROM yalnızca eşleşen satırlara yazar).
    db.execute(
        update(Customer)
        .where(Customer.id.in_(ids), Customer.order_count != 0)
        .values(order_count=0, revenue_order_count=0, total_spent=0, last_order_at=None)
        .execution_options(synchronize_session=False)
    )
    db.execute(
        update(Customer)
        .where(Customer.id == stats.c.customer_id)
        .values(
            order_count=stats.c.order_count,
            revenue_order_count=stats.c.revenue_order_count,
            total_spent=stats.c.total_spent,
            last_order_at=stats.c.last_order_at,
        )
        .execution_options(synchronize_session=False)
    )
    db.expire_all()
