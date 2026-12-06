"""Yeni siparişin kurulduğu tek yer: panel (OrderService) ve mağaza (MyOrderService) bunu kullanır.

Fiyat her zaman sunucudaki üründen okunur; istemciden fiyat alınmaz. Stok burada düşülmez (karar 3: onayda).
"""

from collections.abc import Sequence
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import UnprocessableError
from app.models import Customer, Order, OrderItem, OrderStatus, OrderStatusHistory, PaymentMethod, Product
from app.repositories.order_repository import OrderRepository
from app.services import customer_stats

# Tutar sütunları Numeric(12, 2): bu değeri aşan tutar veritabanında taşma hatası verir.
MAX_AMOUNT = Decimal("9999999999.99")


def ensure_amounts_fit(line_totals: list[Decimal]) -> None:
    """Satır tutarları istekteki sırayla verilir; hata alanı istekteki satırı gösterir."""
    errors = [
        {"field": f"items.{index}.quantity", "message": "Satır tutarı izin verilen üst sınırı aşıyor."}
        for index, line_total in enumerate(line_totals)
        if line_total > MAX_AMOUNT
    ]
    if not errors and sum(line_totals, Decimal("0")) > MAX_AMOUNT:
        errors.append({"field": "items", "message": "Sipariş toplamı izin verilen üst sınırı aşıyor."})
    if errors:
        raise UnprocessableError(errors)


def build_order(
    db: Session,
    *,
    customer: Customer,
    lines: Sequence[tuple[Product, int]],
    payment_method: PaymentMethod,
    shipping_address: str | None,
    note: str | None,
    created_by_id: int | None,
    changed_by_id: int,
) -> Order:
    """Onay bekleyen siparişi kalemleri, toplamı, kodu ve ilk durum kaydıyla oturuma ekler ve
    müşterinin istatistiklerini günceller. Commit çağıranın işidir.

    lines istekteki sırayla (ürün, adet) çiftleridir. created_by_id panelden oluşturan kullanıcıdır; müşteri
    kendisi verdiyse None. changed_by_id ilk durum kaydının sahibidir.
    """
    ensure_amounts_fit([product.sale_price * quantity for product, quantity in lines])

    order = Order(
        order_code=OrderRepository(db).next_code(clock.now().year),
        customer=customer,
        status=OrderStatus.PENDING,
        payment_method=payment_method,
        shipping_address=shipping_address,
        note=note or None,
        created_by_id=created_by_id,
        total_amount=Decimal("0"),
    )
    for product, quantity in lines:
        line_total = product.sale_price * quantity
        order.items.append(
            OrderItem(product=product, quantity=quantity, unit_price=product.sale_price, line_total=line_total)
        )
        order.total_amount += line_total
    order.history.append(
        OrderStatusHistory(from_status=None, to_status=OrderStatus.PENDING, changed_by_id=changed_by_id)
    )
    db.add(order)
    customer_stats.refresh(db, customer.id)
    return order
