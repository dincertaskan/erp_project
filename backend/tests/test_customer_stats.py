"""Önceden hesaplanan müşteri istatistikleri (PBI-11): sipariş akışlarında, aktarımda ve göçte doğru kalmalı."""

import importlib.util
import threading
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import delete, text, update

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (
    Category,
    Customer,
    Order,
    OrderItem,
    OrderStatus,
    OrderStatusHistory,
    PaymentMethod,
    Product,
    StockMovement,
    User,
    UserRole,
)
from app.schemas.order import OrderAction
from app.services import customer_stats
from app.services.order_service import OrderService
from tests.conftest import BACKEND_DIR, auth_headers


def stats(db, customer: Customer) -> tuple:
    db.expire_all()
    fresh = db.get(Customer, customer.id)
    return fresh.order_count, fresh.revenue_order_count, fresh.total_spent, fresh.last_order_at


def admin_order(client, admin, customer, product, quantity=1):
    payload = {
        "customer_id": customer.id,
        "items": [{"product_id": product.id, "quantity": quantity}],
        "payment_method": "bank_transfer",
    }
    response = client.post("/orders", headers=auth_headers(admin), json=payload)
    assert response.status_code == 201
    return response.json()


def shop_order(client, user, product, quantity=1):
    payload = {
        "items": [{"product_id": product.id, "quantity": quantity, "expected_price": str(product.sale_price)}],
        "payment_method": "credit_card",
        "shipping_address": "Bağdat Cad. No: 5, İstanbul",
    }
    response = client.post("/me/orders", headers=auth_headers(user), json=payload)
    assert response.status_code == 201
    return response.json()


def act(client, user, order_id, action):
    body = {"tracking_number": "YK-1000001"} if action == "ship" else None
    response = client.post(f"/orders/{order_id}/{action}", headers=auth_headers(user), json=body)
    assert response.status_code == 200, response.json()
    return response.json()


def test_new_customer_starts_with_empty_stats(db, customer):
    assert stats(db, customer.customer) == (0, 0, Decimal("0"), None)


def test_admin_order_lifecycle_updates_stats(client, db, admin, warehouse, customer, make_product):
    card = customer.customer
    product = make_product(stock=100, sale_price="100.00")

    order = admin_order(client, admin, card, product, quantity=2)
    created_at = datetime.fromisoformat(order["created_at"])
    assert stats(db, card) == (1, 0, Decimal("0.00"), created_at)  # onay bekleyen ciroya girmez

    act(client, admin, order["id"], "approve")
    assert stats(db, card) == (1, 1, Decimal("200.00"), created_at)

    act(client, warehouse, order["id"], "ship")
    act(client, admin, order["id"], "complete")
    assert stats(db, card) == (1, 1, Decimal("200.00"), created_at)

    second = admin_order(client, admin, card, product)
    act(client, admin, second["id"], "approve")
    assert stats(db, card)[:3] == (2, 2, Decimal("300.00"))
    act(client, admin, second["id"], "cancel")  # hazırlanan sipariş iptal edilince ciro düşer
    assert stats(db, card) == (2, 1, Decimal("200.00"), datetime.fromisoformat(second["created_at"]))


def test_admin_cancel_of_pending_order_keeps_it_counted(client, db, admin, customer, make_product):
    card = customer.customer
    order = admin_order(client, admin, card, make_product(sale_price="40.00"))

    act(client, admin, order["id"], "cancel")

    assert stats(db, card)[:3] == (1, 0, Decimal("0.00"))


def test_shop_checkout_and_customer_cancel_update_stats(client, db, admin, customer, make_product):
    card = customer.customer
    product = make_product(stock=100, sale_price="75.50")

    pending = shop_order(client, customer, product)
    approved = shop_order(client, customer, product, quantity=2)
    act(client, admin, approved["id"], "approve")
    assert stats(db, card)[:3] == (2, 1, Decimal("151.00"))

    response = client.post(f"/me/orders/{pending['id']}/cancel", headers=auth_headers(customer))
    assert response.status_code == 200

    count, revenue_count, total, last = stats(db, card)
    assert (count, revenue_count, total) == (2, 1, Decimal("151.00"))
    assert last == datetime.fromisoformat(approved["created_at"])


def test_failed_transition_leaves_stats_untouched(client, db, admin, customer, make_product):
    card = customer.customer
    order = admin_order(client, admin, card, make_product(stock=0, sale_price="10.00"))

    response = client.post(f"/orders/{order['id']}/approve", headers=auth_headers(admin))

    assert response.status_code == 409  # stok yetmiyor; işlem geri alınır
    assert stats(db, card)[:3] == (1, 0, Decimal("0.00"))


def add_order(db, customer, product, status, total, *, days_ago=0):
    order = Order(
        order_code=f"ST-{customer.id}-{status.value}-{total}-{days_ago}",
        customer_id=customer.id,
        status=status,
        total_amount=Decimal(total),
        payment_method=PaymentMethod.CREDIT_CARD,
        created_at=datetime.now(UTC) - timedelta(days=days_ago),
    )
    order.items.append(OrderItem(product=product, quantity=1, unit_price=Decimal(total), line_total=Decimal(total)))
    db.add(order)
    db.flush()
    return order


def test_refresh_many_matches_single_refresh_and_resets_customers_without_orders(db, make_product):
    product = make_product()
    buyer = Customer(full_name="Alıcı", email="alici@example.com")
    stale = Customer(full_name="Eski", email="eski@example.com", order_count=3, total_spent=Decimal("5"))
    db.add_all([buyer, stale])
    db.flush()
    add_order(db, buyer, product, OrderStatus.COMPLETED, "100.00", days_ago=5)
    add_order(db, buyer, product, OrderStatus.SHIPPED, "20.00", days_ago=3)
    latest = add_order(db, buyer, product, OrderStatus.CANCELLED, "999.00", days_ago=1)

    customer_stats.refresh_many(db, [buyer.id, stale.id])

    assert stats(db, buyer) == (3, 2, Decimal("120.00"), latest.created_at)
    assert stats(db, stale) == (0, 0, Decimal("0.00"), None)
    customer_stats.refresh(db, buyer.id)
    assert stats(db, buyer) == (3, 2, Decimal("120.00"), latest.created_at)


def test_migration_backfill_uses_the_same_revenue_rule(db, make_product):
    path = BACKEND_DIR / "migrations" / "versions" / "0011_customer_order_stats.py"
    spec = importlib.util.spec_from_file_location("migration_0011", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)

    product = make_product()
    buyer = Customer(full_name="Alıcı", email="alici@example.com")
    db.add(buyer)
    db.flush()
    for days_ago, (status, total) in enumerate(
        [
            (OrderStatus.PENDING, "70.00"),
            (OrderStatus.PREPARING, "50.00"),
            (OrderStatus.SHIPPED, "25.00"),
            (OrderStatus.COMPLETED, "100.00"),
            (OrderStatus.CANCELLED, "999.00"),
        ]
    ):
        add_order(db, buyer, product, status, total, days_ago=days_ago)
    customer_stats.refresh(db, buyer.id)
    db.flush()
    expected = stats(db, buyer)

    db.execute(
        update(Customer)
        .where(Customer.id == buyer.id)
        .values(order_count=0, revenue_order_count=0, total_spent=0, last_order_at=None)
    )
    db.execute(text(migration.BACKFILL))

    assert expected[:3] == (5, 3, Decimal("175.00"))
    assert stats(db, buyer) == expected


def test_list_sort_reads_columns_in_both_directions(client, db, admin):
    cards = [
        Customer(full_name=name, email=f"{name.lower()}@example.com", order_count=count, total_spent=Decimal(total))
        for name, count, total in [("Az", 1, "10"), ("Orta", 2, "50"), ("Cok", 3, "50"), ("Hic", 0, "0")]
    ]
    db.add_all(cards)
    db.flush()

    def names(sort):
        body = client.get("/customers", headers=auth_headers(admin), params={"sort": sort}).json()
        return [c["full_name"] for c in body["items"] if c["full_name"] in {"Az", "Orta", "Cok", "Hic"}]

    # Eşitlikte id sıralama yönünü izler.
    assert names("-total_spent") == ["Cok", "Orta", "Az", "Hic"]
    assert names("total_spent") == ["Hic", "Az", "Orta", "Cok"]
    assert names("-order_count") == ["Cok", "Orta", "Az", "Hic"]
    assert names("-last_order_at") == ["Hic", "Cok", "Orta", "Az"]  # hepsi boş: id azalan


@pytest.fixture
def committed_pending_orders():
    """Aynı müşterinin farklı ürünlerden iki bekleyen siparişi; veriler gerçekten commit edilir."""
    with SessionLocal() as session:
        admin = User(
            full_name="İstatistik Yönetici",
            email="stats-race@example.com",
            password_hash=hash_password("Test1234"),
            role=UserRole.ADMIN,
        )
        customer = Customer(full_name="İstatistik Müşterisi", email="stats-race-customer@example.com")
        category = Category(name="İstatistik Yarışı")
        products = [
            Product(sku=f"STAT-{n}", name=f"Ürün {n}", category=category, stock=10, sale_price=Decimal("10"))
            for n in (1, 2)
        ]
        session.add_all([admin, customer, category, *products])
        session.flush()
        orders = []
        for n, product in enumerate(products, start=1):
            order = Order(
                order_code=f"STAT-RACE-{n}", customer=customer, total_amount=Decimal("30"), payment_method="credit_card"
            )
            order.items.append(
                OrderItem(product=product, quantity=3, unit_price=Decimal("10"), line_total=Decimal("30"))
            )
            orders.append(order)
        session.add_all(orders)
        session.flush()
        customer_stats.refresh(session, customer.id)
        session.commit()
        ids = {"admin": admin.id, "customer": customer.id, "orders": [o.id for o in orders]}
        cleanup = {"products": [p.id for p in products], "category": category.id}
    yield ids
    with SessionLocal() as session:
        session.execute(delete(StockMovement).where(StockMovement.product_id.in_(cleanup["products"])))
        session.execute(delete(OrderStatusHistory).where(OrderStatusHistory.order_id.in_(ids["orders"])))
        session.execute(delete(Order).where(Order.id.in_(ids["orders"])))
        session.execute(delete(Product).where(Product.id.in_(cleanup["products"])))
        session.execute(delete(Category).where(Category.id == cleanup["category"]))
        session.execute(delete(Customer).where(Customer.id == ids["customer"]))
        session.execute(delete(User).where(User.id == ids["admin"]))
        session.commit()


def test_concurrent_approvals_of_one_customer_do_not_lose_an_update(committed_pending_orders):
    barrier = threading.Barrier(2)
    errors: list[Exception] = []

    def approve(order_id: int):
        with SessionLocal() as session:
            actor = session.get(User, committed_pending_orders["admin"])
            barrier.wait()
            try:
                OrderService(session).transition(actor, order_id, OrderAction.APPROVE)
            except Exception as exc:  # noqa: BLE001 - iş parçacığındaki hata testte raporlanır
                errors.append(exc)

    threads = [threading.Thread(target=approve, args=(order_id,)) for order_id in committed_pending_orders["orders"]]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=15)

    assert errors == []
    with SessionLocal() as session:
        customer = session.get(Customer, committed_pending_orders["customer"])
        assert (customer.order_count, customer.revenue_order_count, customer.total_spent) == (2, 2, Decimal("60.00"))
