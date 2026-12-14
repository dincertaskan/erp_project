from contextlib import nullcontext
from datetime import timedelta

import pytest
from sqlalchemy import select

from app import notifications as command
from app.core import clock
from app.core.config import settings
from app.models import (
    Notification,
    NotificationType,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderStatus,
    StockMovementType,
    Supplier,
    UserRole,
)
from app.services.notifications import notify_late_purchase_orders, notify_recommendation_pending
from app.services.stock_ledger import apply_movement
from tests.conftest import auth_headers


def notifications_of(db, user, type=None):
    query = select(Notification).where(Notification.user_id == user.id).order_by(Notification.id)
    if type is not None:
        query = query.where(Notification.type == type)
    return db.scalars(query).all()


def stock_out(client, user, product, quantity):
    response = client.post(
        "/stock/movements",
        headers=auth_headers(user),
        json={"product_id": product.id, "movement_type": "out", "quantity": quantity, "description": "Fire çıkışı"},
    )
    assert response.status_code == 201, response.text


def stock_in(client, user, product, quantity):
    response = client.post(
        "/stock/movements",
        headers=auth_headers(user),
        json={"product_id": product.id, "movement_type": "in", "quantity": quantity},
    )
    assert response.status_code == 201, response.text


# --- Kritik stok ---


def test_falling_below_the_threshold_notifies_every_active_staff_member(
    client, db, admin, warehouse, customer, make_user, make_product
):
    passive_admin = make_user(UserRole.ADMIN, is_active=False)
    product = make_product(stock=10, min_stock=5)

    stock_out(client, warehouse, product, 6)

    for user in (admin, warehouse):
        (notification,) = notifications_of(db, user)
        assert notification.type == NotificationType.CRITICAL_STOCK
        assert notification.title == f"Kritik stok: {product.name} ({product.sku})"
        assert notification.body == "Stok 4 adede düştü; kritik eşik 5."
        assert (notification.link, notification.entity_type, notification.entity_id) == (
            f"/products/{product.id}",
            "product",
            product.id,
        )
        assert notification.read_at is None
    assert notifications_of(db, customer) == notifications_of(db, passive_admin) == []


def test_running_out_says_so(client, db, admin, make_product):
    product = make_product(stock=6, min_stock=5)

    stock_out(client, admin, product, 6)

    assert notifications_of(db, admin)[0].body == "Stok tükendi."


def test_movements_inside_the_same_condition_do_not_repeat_it(client, db, admin, make_product):
    product = make_product(stock=10, min_stock=5)

    stock_out(client, admin, product, 6)
    stock_out(client, admin, product, 1)
    stock_out(client, admin, product, 1)

    assert len(notifications_of(db, admin)) == 1


def test_movements_above_the_threshold_or_already_below_do_not_notify(client, db, admin, make_product):
    healthy = make_product(stock=20, min_stock=5)
    already_low = make_product(stock=3, min_stock=5)
    no_threshold = make_product(stock=2, min_stock=0)

    stock_out(client, admin, healthy, 5)
    stock_out(client, admin, already_low, 1)
    stock_out(client, admin, no_threshold, 1)

    assert notifications_of(db, admin) == []


def test_recovery_resolves_and_a_new_drop_notifies_again(client, db, admin, make_product):
    product = make_product(stock=10, min_stock=5)

    stock_out(client, admin, product, 6)
    stock_in(client, admin, product, 3)
    first = notifications_of(db, admin)
    assert first[0].read_at is not None

    stock_out(client, admin, product, 4)

    unread = [n for n in notifications_of(db, admin) if n.read_at is None]
    assert len(notifications_of(db, admin)) == 2
    assert len(unread) == 1


def test_reading_does_not_bring_it_back_while_still_critical(client, db, admin, make_product):
    product = make_product(stock=10, min_stock=5)
    stock_out(client, admin, product, 6)
    (notification,) = notifications_of(db, admin)
    client.post(f"/notifications/{notification.id}/read", headers=auth_headers(admin))

    stock_out(client, admin, product, 1)

    assert len(notifications_of(db, admin)) == 1


def test_order_approval_can_trigger_the_notification(client, db, admin, customer, make_product):
    product = make_product(stock=6, min_stock=5)
    order = client.post(
        "/orders",
        headers=auth_headers(admin),
        json={
            "customer_id": customer.customer.id,
            "items": [{"product_id": product.id, "quantity": 2}],
            "payment_method": "bank_transfer",
        },
    ).json()

    assert client.post(f"/orders/{order['id']}/approve", headers=auth_headers(admin)).status_code == 200

    assert [n.type for n in notifications_of(db, admin)] == [NotificationType.CRITICAL_STOCK]


def test_failed_movement_leaves_no_notification(client, db, admin, make_product):
    product = make_product(stock=6, min_stock=5)

    response = client.post(
        "/stock/movements",
        headers=auth_headers(admin),
        json={"product_id": product.id, "movement_type": "out", "quantity": 99, "description": "Fazla çıkış"},
    )

    assert response.status_code == 409
    assert notifications_of(db, admin) == []


def test_dynamic_threshold_is_used(client, db, admin, make_product, monkeypatch):
    monkeypatch.setattr(settings, "DYNAMIC_REORDER_POINT", True)
    product = make_product(stock=20, min_stock=2)
    product.reorder_point = 15
    db.flush()

    stock_out(client, admin, product, 6)

    assert notifications_of(db, admin)[0].body == "Stok 14 adede düştü; kritik eşik 15."


def test_inactive_products_do_not_notify(db, admin, make_product):
    # Pasif ürüne elle çıkış yapılamaz; iptal iadesi gibi akışlar defteri doğrudan kullanır.
    product = make_product(stock=10, min_stock=5, is_active=False)

    apply_movement(db, product, movement_type=StockMovementType.OUT, quantity=6, user_id=admin.id)

    assert notifications_of(db, admin) == []


# --- Onay bekleyen öneri (PBI-46 bağlayacak) ---


def test_recommendation_pending_summarizes_a_run_for_admins(db, admin, warehouse):
    created = notify_recommendation_pending(db, count=3, first_recommendation_id=41)
    again = notify_recommendation_pending(db, count=3, first_recommendation_id=41)
    nothing = notify_recommendation_pending(db, count=0, first_recommendation_id=None)

    assert (created, again, nothing) == (1, 0, 0)
    (notification,) = notifications_of(db, admin)
    assert notification.type == NotificationType.RECOMMENDATION_PENDING
    assert (notification.entity_type, notification.entity_id) == ("recommendation_run", 41)
    assert notification.title == "3 yeni stok önerisi onay bekliyor"
    assert notification.link == "/stock/recommendations"
    assert notifications_of(db, warehouse) == []


# --- Geciken satın alma ---


@pytest.fixture
def late_order(db, make_product):
    supplier = Supplier(name="Gecikmeli Tedarik")
    order = PurchaseOrder(
        code="SAT-TEST-LATE",
        supplier=supplier,
        status=PurchaseOrderStatus.ORDERED,
        expected_date=clock.now().date() - timedelta(days=3),
        lines=[PurchaseOrderLine(product=make_product(), quantity=5, unit_cost=1)],
    )
    db.add(order)
    db.flush()
    return order


def test_late_purchase_orders_are_notified_once_per_user(db, admin, warehouse, late_order):
    on_time = PurchaseOrder(
        code="SAT-TEST-ONTIME",
        supplier=late_order.supplier,
        status=PurchaseOrderStatus.ORDERED,
        expected_date=clock.now().date(),
    )
    received = PurchaseOrder(
        code="SAT-TEST-DONE",
        supplier=late_order.supplier,
        status=PurchaseOrderStatus.RECEIVED,
        expected_date=clock.now().date() - timedelta(days=9),
    )
    db.add_all([on_time, received])
    db.flush()

    assert notify_late_purchase_orders(db) == (1, 2)
    (notification,) = notifications_of(db, warehouse)
    assert notification.title == "Geciken satın alma: SAT-TEST-LATE"
    assert notification.body == "Gecikmeli Tedarik siparişinin beklenen teslim tarihi 3 gün geçti."
    assert notification.link == f"/purchase-orders/{late_order.id}"

    notification.read_at = clock.now()
    db.flush()
    assert notify_late_purchase_orders(db) == (1, 0)
    assert len(notifications_of(db, warehouse)) == 1


def test_command_reports_and_accepts_a_date(db, admin, late_order, monkeypatch, capsys):
    monkeypatch.setattr(command, "SessionLocal", lambda: nullcontext(db))
    earlier = (clock.now().date() - timedelta(days=5)).isoformat()

    monkeypatch.setattr("sys.argv", ["notifications", "--date", earlier])
    assert command.main() == 0
    assert "Geciken satın alma siparişi: 0, yeni bildirim: 0" in capsys.readouterr().out

    monkeypatch.setattr("sys.argv", ["notifications"])
    assert command.main() == 0
    assert "Geciken satın alma siparişi: 1, yeni bildirim: 1" in capsys.readouterr().out


# --- API ---


def test_list_unread_filter_and_count(client, db, admin, make_product):
    for stock in (10, 10, 10):
        stock_out(client, admin, make_product(stock=stock, min_stock=5), 6)
    first = notifications_of(db, admin)[0]
    client.post(f"/notifications/{first.id}/read", headers=auth_headers(admin))

    everything = client.get("/notifications", headers=auth_headers(admin)).json()
    unread = client.get("/notifications", params={"unread": True}, headers=auth_headers(admin)).json()
    count = client.get("/notifications/unread-count", headers=auth_headers(admin)).json()

    assert everything["total"] == 3
    assert everything["items"][0]["id"] > everything["items"][-1]["id"]
    assert unread["total"] == 2
    assert first.id not in [n["id"] for n in unread["items"]]
    assert count == {"count": 2}


def test_mark_read_is_personal_and_idempotent(client, db, admin, warehouse, make_product):
    stock_out(client, admin, make_product(stock=10, min_stock=5), 6)
    (mine,) = notifications_of(db, admin)
    (theirs,) = notifications_of(db, warehouse)

    first = client.post(f"/notifications/{mine.id}/read", headers=auth_headers(admin))
    second = client.post(f"/notifications/{mine.id}/read", headers=auth_headers(admin))
    foreign = client.post(f"/notifications/{theirs.id}/read", headers=auth_headers(admin))

    assert first.status_code == second.status_code == 200
    assert first.json()["read_at"] == second.json()["read_at"] is not None
    assert foreign.status_code == 404
    db.refresh(theirs)
    assert theirs.read_at is None


def test_mark_all_read(client, db, admin, warehouse, make_product):
    for _ in range(2):
        stock_out(client, admin, make_product(stock=10, min_stock=5), 6)

    response = client.post("/notifications/read-all", headers=auth_headers(admin))

    assert response.json() == {"count": 2}
    assert client.get("/notifications/unread-count", headers=auth_headers(admin)).json() == {"count": 0}
    assert client.get("/notifications/unread-count", headers=auth_headers(warehouse)).json() == {"count": 2}


def test_customers_cannot_use_notifications(client, customer):
    headers = auth_headers(customer)

    assert client.get("/notifications", headers=headers).status_code == 403
    assert client.get("/notifications/unread-count", headers=headers).status_code == 403
    assert client.post("/notifications/read-all", headers=headers).status_code == 403
