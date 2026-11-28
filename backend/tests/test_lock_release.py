"""Stok kilidi alan işlem hata verince kilit oturum kapanmayı beklemeden bırakılır.

Hata yanıtında oturumu get_db bağımlılığı kapatır; FastAPI bu kapanışı iş parçacığı havuzunda çalıştırır.
Aynı ürünü bekleyen istekler havuzun bütün iş parçacıklarını tutuyorsa kapanış sıra bulamaz, kilit de
bırakılmaz ve istekler zaman aşımına kadar birbirini bekler (Deney 1'de N=100, stok yetersizken görüldü).
"""

from decimal import Decimal

import pytest
from sqlalchemy import delete, text

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import Category, Customer, Order, OrderItem, OrderStatusHistory, Product, User, UserRole
from app.schemas.order import OrderAction
from app.services.order_service import OrderService
from app.services.stock_ledger import InsufficientStockError
from tests.conftest import unique, unique_email


@pytest.fixture
def committed_order_without_stock():
    """Stoğu yetmeyen bekleyen sipariş; veriler gerçekten commit edilir."""
    with SessionLocal() as session:
        admin = User(
            full_name="Kilit Yönetici",
            email=unique_email("lock-admin"),
            password_hash=hash_password("Test1234"),
            role=UserRole.ADMIN,
        )
        customer = Customer(full_name="Kilit Müşterisi", email=unique_email("lock-customer"))
        category = Category(name=unique("Kilit"))
        product = Product(sku=unique("LOCK"), name="Kilit ürünü", category=category, stock=1, sale_price=Decimal("10"))
        order = Order(
            order_code=unique("LOCK"), customer=customer, total_amount=Decimal("30"), payment_method="credit_card"
        )
        order.items.append(OrderItem(product=product, quantity=3, unit_price=Decimal("10"), line_total=Decimal("30")))
        session.add_all([admin, customer, category, product, order])
        session.commit()
        ids = {"admin": admin.id, "customer": customer.id, "category": category.id, "product": product.id}
        ids["order"] = order.id
    yield ids
    with SessionLocal() as session:
        session.execute(delete(OrderStatusHistory).where(OrderStatusHistory.order_id == ids["order"]))
        session.execute(delete(Order).where(Order.id == ids["order"]))
        session.execute(delete(Product).where(Product.id == ids["product"]))
        session.execute(delete(Category).where(Category.id == ids["category"]))
        session.execute(delete(Customer).where(Customer.id == ids["customer"]))
        session.execute(delete(User).where(User.id == ids["admin"]))
        session.commit()


def test_failed_approval_releases_product_lock_before_session_closes(committed_order_without_stock, monkeypatch):
    monkeypatch.setattr(settings, "STOCK_STRATEGY", "pessimistic")
    ids = committed_order_without_stock
    with SessionLocal() as session:
        actor = session.get(User, ids["admin"])
        session.commit()
        with pytest.raises(InsufficientStockError):
            OrderService(session).transition(actor, ids["order"], OrderAction.APPROVE)

        # Oturum henüz kapanmadı: ürün ve sipariş kilitleri yine de bırakılmış olmalı.
        assert not session.in_transaction()
        with SessionLocal() as other:
            other.execute(text("SET LOCAL lock_timeout = '1s'"))
            other.execute(text("SELECT id FROM products WHERE id = :id FOR UPDATE NOWAIT"), {"id": ids["product"]})
            other.execute(text("SELECT id FROM orders WHERE id = :id FOR UPDATE NOWAIT"), {"id": ids["order"]})
            other.rollback()
