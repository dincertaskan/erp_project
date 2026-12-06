"""Stoğa gelince haber ver (PBI-54): kaçırılan talebin kaydı ve stok girişinde bildirilmesi."""

import threading
from decimal import Decimal

import pytest
from sqlalchemy import delete, select

from app.core.config import settings
from app.core.security import hash_password
from app.models import Category, Customer, DemandRequest, Product, StockMovement, User, UserRole
from app.schemas.stock import StockMovementRequest
from app.services.stock_service import StockService
from tests.conftest import THREAD_JOIN_TIMEOUT, ConcurrentSession, auth_headers, join_threads, unique, unique_email
from tests.test_orders import act, create_order


def ask(client, user, product, quantity=None):
    body = {"quantity": quantity} if quantity is not None else None
    return client.post(f"/catalog/products/{product.id}/demand", headers=auth_headers(user), json=body)


def stock_in(client, user, product, quantity):
    response = client.post(
        "/stock/movements",
        headers=auth_headers(user),
        json={"product_id": product.id, "movement_type": "in", "quantity": quantity},
    )
    assert response.status_code == 201
    return response


def rows(db, product):
    return db.scalars(select(DemandRequest).where(DemandRequest.product_id == product.id)).all()


# --- Talep bırakma ---


def test_customer_leaves_a_request_for_an_out_of_stock_product(client, db, customer, make_product):
    product = make_product(stock=0)

    response = ask(client, customer, product, quantity=3)

    assert response.status_code == 200
    body = response.json()
    assert body["product_id"] == product.id
    assert body["quantity"] == 3
    assert body["notified_at"] is None
    detail = client.get(f"/catalog/products/{product.id}", headers=auth_headers(customer)).json()
    assert detail["demand_request"]["id"] == body["id"]
    [row] = rows(db, product)
    assert row.customer_id == customer.customer.id


def test_quantity_is_optional(client, customer, make_product):
    product = make_product(stock=0)

    response = client.post(f"/catalog/products/{product.id}/demand", headers=auth_headers(customer))

    assert response.status_code == 200
    assert response.json()["quantity"] == 1


def test_repeat_request_keeps_a_single_open_row(client, db, customer, make_product):
    product = make_product(stock=0)
    first = ask(client, customer, product, quantity=2).json()

    second = ask(client, customer, product, quantity=5).json()

    assert second["id"] == first["id"]
    assert second["quantity"] == 5
    assert len(rows(db, product)) == 1


def test_detail_has_no_request_by_default(client, customer, make_user, make_product):
    product = make_product(stock=0)
    ask(client, make_user(), product)  # başka müşterinin talebi

    detail = client.get(f"/catalog/products/{product.id}", headers=auth_headers(customer)).json()

    assert detail["demand_request"] is None


def test_in_stock_products_cannot_be_requested(client, db, customer, make_product):
    product = make_product(stock=3)

    response = ask(client, customer, product)

    assert response.status_code == 409
    assert response.json()["code"] == "PRODUCT_IN_STOCK"
    assert rows(db, product) == []


def test_products_not_on_sale_cannot_be_requested(client, customer, make_product, make_category):
    inactive = make_product(stock=0, is_active=False)
    hidden = make_product(stock=0, category=make_category(is_active=False))

    for product in (inactive, hidden):
        response = ask(client, customer, product)
        assert response.status_code == 404
        assert response.json()["code"] == "PRODUCT_UNAVAILABLE"


@pytest.mark.parametrize("quantity", [0, -1, 10_001])
def test_quantity_is_validated(client, customer, make_product, quantity):
    assert ask(client, customer, make_product(stock=0), quantity=quantity).status_code == 422


def test_customer_without_profile_is_rejected(client, db, customer, make_product):
    product = make_product(stock=0)
    db.delete(customer.customer)
    db.flush()
    db.expire(customer)

    assert ask(client, customer, product).status_code == 403
    assert client.get("/me/demand-requests", headers=auth_headers(customer)).status_code == 403


def test_customer_withdraws_the_request(client, db, customer, make_product):
    product = make_product(stock=0)
    ask(client, customer, product)

    response = client.delete(f"/catalog/products/{product.id}/demand", headers=auth_headers(customer))

    assert response.status_code == 204
    assert rows(db, product) == []
    detail = client.get(f"/catalog/products/{product.id}", headers=auth_headers(customer)).json()
    assert detail["demand_request"] is None
    # Tekrarlanan geri çekme de başarılıdır.
    assert client.delete(f"/catalog/products/{product.id}/demand", headers=auth_headers(customer)).status_code == 204


def test_withdraw_only_touches_own_request(client, db, customer, make_user, make_product):
    product = make_product(stock=0)
    other = make_user()
    ask(client, other, product)

    client.delete(f"/catalog/products/{product.id}/demand", headers=auth_headers(customer))

    assert [r.customer_id for r in rows(db, product)] == [other.customer.id]


# --- Stok girişinde bildirim ---


def test_stock_in_notifies_open_requests(client, db, customer, make_user, warehouse, make_product):
    product = make_product(stock=0)
    other_product = make_product(stock=0)
    ask(client, customer, product, quantity=2)
    ask(client, make_user(), product)
    ask(client, customer, other_product)

    stock_in(client, warehouse, product, 10)

    assert all(r.notified_at is not None for r in rows(db, product))
    assert rows(db, other_product)[0].notified_at is None
    detail = client.get(f"/catalog/products/{product.id}", headers=auth_headers(customer)).json()
    assert detail["demand_request"] is None


def test_my_requests_list_notified_first_and_hide_after_seen(client, db, customer, warehouse, make_product):
    waiting = make_product(stock=0, name="Bekleyen")
    arrived = make_product(stock=0, name="Gelen")
    ask(client, customer, waiting)
    ask(client, customer, arrived, quantity=4)
    stock_in(client, warehouse, arrived, 7)

    items = client.get("/me/demand-requests", headers=auth_headers(customer)).json()

    assert [(i["product"]["name"], i["notified_at"] is not None) for i in items] == [
        ("Gelen", True),
        ("Bekleyen", False),
    ]
    assert items[0]["quantity"] == 4
    assert items[0]["product"]["availability"] == "in_stock"
    assert "cost_price" not in items[0]["product"]

    seen = client.post("/me/demand-requests/seen", headers=auth_headers(customer))

    assert seen.status_code == 204
    items = client.get("/me/demand-requests", headers=auth_headers(customer)).json()
    assert [i["product"]["name"] for i in items] == ["Bekleyen"]


def test_my_requests_are_private(client, customer, make_user, make_product):
    ask(client, make_user(), make_product(stock=0))

    assert client.get("/me/demand-requests", headers=auth_headers(customer)).json() == []


def test_new_request_can_be_left_after_notification(client, db, customer, warehouse, make_product):
    product = make_product(stock=0)
    first = ask(client, customer, product).json()
    stock_in(client, warehouse, product, 1)
    client.post(
        "/stock/movements",
        headers=auth_headers(warehouse),
        json={
            "product_id": product.id,
            "movement_type": "out",
            "quantity": 1,
            "description": "Satış",
        },
    )

    second = ask(client, customer, product).json()

    assert second["id"] != first["id"]
    assert len(rows(db, product)) == 2


def test_stock_out_does_not_notify(client, db, customer, warehouse, make_product):
    product = make_product(stock=5)
    db.add(DemandRequest(customer_id=customer.customer.id, product_id=product.id, quantity=1))
    db.flush()

    response = client.post(
        "/stock/movements",
        headers=auth_headers(warehouse),
        json={"product_id": product.id, "movement_type": "out", "quantity": 1, "description": "Fire"},
    )

    assert response.status_code == 201
    assert rows(db, product)[0].notified_at is None


def test_returned_stock_from_a_cancelled_order_notifies(client, db, admin, customer, make_product):
    """Stoğu artıran her işlem sayılır: hazırlanan siparişin iptali stoğu geri verir."""
    product = make_product(stock=2)
    order = create_order(client, admin, customer, [(product, 2)]).json()
    assert act(client, admin, order["id"], "approve").status_code == 200
    ask(client, customer, product)

    assert act(client, admin, order["id"], "cancel").status_code == 200

    assert rows(db, product)[0].notified_at is not None


# --- Personel görünümü ---


def test_product_detail_shows_pending_demand_to_staff(client, admin, warehouse, make_user, make_product):
    product = make_product(stock=0)
    ask(client, make_user(), product, quantity=3)
    ask(client, make_user(), product, quantity=2)

    for viewer in (admin, warehouse):
        stats = client.get(f"/products/{product.id}", headers=auth_headers(viewer)).json()["stats"]
        assert stats["open_demand_requests"] == 2
        assert stats["open_demand_quantity"] == 5

    stock_in(client, warehouse, product, 5)

    stats = client.get(f"/products/{product.id}", headers=auth_headers(admin)).json()["stats"]
    assert (stats["open_demand_requests"], stats["open_demand_quantity"]) == (0, 0)


def test_staff_cannot_leave_requests(client, admin, warehouse, make_product):
    product = make_product(stock=0)
    for user in (admin, warehouse):
        assert ask(client, user, product).status_code == 403


# --- Eşzamanlılık: stok stratejileri talep bildirimiyle birlikte çalışır ---


@pytest.fixture
def committed_demand():
    """Gerçek commit'lerle: stoksuz ürün, depo personeli ve açık talebi olan müşteri."""
    with ConcurrentSession() as session:
        staff = User(
            full_name="Talep Depo",
            email=unique_email("demand-staff"),
            password_hash=hash_password("Test1234"),
            role=UserRole.WAREHOUSE,
        )
        buyer = User(
            full_name="Talep Müşteri",
            email=unique_email("demand-buyer"),
            password_hash=hash_password("Test1234"),
            role=UserRole.CUSTOMER,
        )
        category = Category(name=unique("Talep Eşzamanlılık"))
        product = Product(
            sku=unique("DEM"), name="Talep Ürünü", category=category, stock=0, min_stock=0, sale_price=Decimal("1")
        )
        session.add_all([staff, buyer, category, product])
        session.flush()
        customer = Customer(user_id=buyer.id, full_name=buyer.full_name, email=buyer.email)
        session.add(customer)
        session.flush()
        session.add(DemandRequest(customer_id=customer.id, product_id=product.id, quantity=2))
        session.commit()
        ids = (staff.id, product.id, category.id, buyer.id, customer.id)
    yield ids
    with ConcurrentSession() as session:
        session.execute(delete(DemandRequest).where(DemandRequest.product_id == ids[1]))
        session.execute(delete(StockMovement).where(StockMovement.product_id == ids[1]))
        session.execute(delete(Product).where(Product.id == ids[1]))
        session.execute(delete(Category).where(Category.id == ids[2]))
        session.execute(delete(Customer).where(Customer.id == ids[4]))
        session.execute(delete(User).where(User.id.in_([ids[0], ids[3]])))
        session.commit()


@pytest.mark.parametrize("strategy", ["pessimistic", "optimistic"])
def test_concurrent_stock_ins_both_land_and_notify(committed_demand, monkeypatch, strategy):
    monkeypatch.setattr(settings, "STOCK_STRATEGY", strategy)
    staff_id, product_id = committed_demand[:2]
    barrier = threading.Barrier(2, timeout=THREAD_JOIN_TIMEOUT)
    results: list[str] = []

    def add_four():
        with ConcurrentSession() as session:
            actor = session.get(User, staff_id)
            barrier.wait()
            StockService(session).record(
                actor, StockMovementRequest(product_id=product_id, movement_type="in", quantity=4)
            )
            results.append("ok")

    threads = [threading.Thread(target=add_four) for _ in range(2)]
    for thread in threads:
        thread.start()
    join_threads(threads)

    assert results == ["ok", "ok"]
    with ConcurrentSession() as session:
        assert session.get(Product, product_id).stock == 8
        [request] = session.scalars(select(DemandRequest).where(DemandRequest.product_id == product_id)).all()
        assert request.notified_at is not None
