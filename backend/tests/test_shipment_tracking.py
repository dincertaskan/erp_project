"""Kargo takip numarası ve tahmini teslim aralığı (PBI-59)."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models import AuditEvent, AuditLog, Order, OrderStatus, PaymentMethod, RecordSource
from app.services.delivery import add_business_days, estimated_delivery
from tests.conftest import auth_headers

SHIPMENT = {"tracking_number": "YK-123456789", "carrier": "Yurtiçi Kargo"}


def create_order(client, admin, customer, product):
    payload = {
        "customer_id": customer.customer.id,
        "items": [{"product_id": product.id, "quantity": 1}],
        "payment_method": "bank_transfer",
    }
    response = client.post("/orders", headers=auth_headers(admin), json=payload)
    assert response.status_code == 201
    return response.json()


def preparing_order(client, admin, customer, product):
    order = create_order(client, admin, customer, product)
    assert client.post(f"/orders/{order['id']}/approve", headers=auth_headers(admin)).status_code == 200
    return order


def ship(client, user, order_id, body=None):
    return client.post(f"/orders/{order_id}/ship", headers=auth_headers(user), json=body)


@pytest.fixture
def product(make_product):
    return make_product(sku="TRK-1", stock=100)


# --- Tahmini teslim ---


@pytest.mark.parametrize(
    ("start", "days", "expected"),
    [
        (date(2026, 11, 23), 1, date(2026, 11, 24)),  # Pazartesi -> Salı
        (date(2026, 11, 25), 3, date(2026, 11, 30)),  # Çarşamba -> Pazartesi (hafta sonu atlanır)
        (date(2026, 11, 27), 1, date(2026, 11, 30)),  # Cuma -> Pazartesi
        (date(2026, 11, 28), 1, date(2026, 11, 30)),  # Cumartesi -> Pazartesi
        (date(2026, 11, 29), 3, date(2026, 12, 2)),  # Pazar -> Çarşamba
        (date(2026, 11, 23), 0, date(2026, 11, 23)),
    ],
)
def test_add_business_days_skips_weekends(start, days, expected):
    assert add_business_days(start, days) == expected


def test_estimated_delivery_on_weekday():
    # Salı kargolanan sipariş Çarşamba ile Cuma arasında teslim edilir.
    assert estimated_delivery(datetime(2026, 11, 24, 10, 0, tzinfo=UTC)) == (date(2026, 11, 25), date(2026, 11, 27))


def test_estimated_delivery_over_weekend():
    # Perşembe kargolanan sipariş Cuma ile Salı arasında teslim edilir.
    assert estimated_delivery(datetime(2026, 11, 26, 10, 0, tzinfo=UTC)) == (date(2026, 11, 27), date(2026, 12, 1))


def test_estimated_delivery_uses_business_timezone():
    # UTC Cuma 22:30, İstanbul'da Cumartesi 01:30'dur: aralık Pazartesi ile Çarşamba.
    assert estimated_delivery(datetime(2026, 11, 27, 22, 30, tzinfo=UTC)) == (date(2026, 11, 30), date(2026, 12, 2))


def test_estimated_delivery_treats_naive_time_as_business_time():
    assert estimated_delivery(datetime(2026, 11, 27, 23, 30)) == (date(2026, 11, 30), date(2026, 12, 2))


# --- Tekil kargo ---


def test_ship_requires_tracking_number(client, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)

    missing_body = ship(client, warehouse, order["id"])
    missing_number = ship(client, warehouse, order["id"], {"carrier": "Aras Kargo"})

    assert missing_body.status_code == 422
    assert missing_number.status_code == 422
    assert client.get(f"/orders/{order['id']}", headers=auth_headers(admin)).json()["status"] == "preparing"


@pytest.mark.parametrize("number", ["", "   ", "AB12", "A" * 41, "AB 12345", "AB_12345", "ŞÇ123456", "12345/678"])
def test_invalid_tracking_numbers_are_rejected(client, admin, warehouse, customer, product, number):
    order = preparing_order(client, admin, customer, product)

    response = ship(client, warehouse, order["id"], {"tracking_number": number})

    assert response.status_code == 422
    assert response.json()["details"][0]["field"] == "tracking_number"


def test_tracking_number_and_carrier_are_stored_and_trimmed(client, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)

    response = ship(client, warehouse, order["id"], {"tracking_number": "  AR-2026-0001  ", "carrier": "  "})

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["status"], body["tracking_number"], body["carrier"]) == ("shipped", "AR-2026-0001", None)
    assert body["estimated_delivery"] == {
        "earliest": str(estimated_delivery(datetime.fromisoformat(body["shipped_at"]))[0]),
        "latest": str(estimated_delivery(datetime.fromisoformat(body["shipped_at"]))[1]),
    }


def test_carrier_is_limited_to_forty_characters(client, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)

    response = ship(client, warehouse, order["id"], {"tracking_number": "12345", "carrier": "K" * 41})

    assert response.status_code == 422


def test_admin_and_customer_see_tracking_and_estimate(client, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)
    ship(client, warehouse, order["id"], SHIPMENT)

    staff_view = client.get(f"/orders/{order['id']}", headers=auth_headers(admin)).json()
    mine = client.get(f"/me/orders/{order['id']}", headers=auth_headers(customer)).json()

    for body in (staff_view, mine):
        assert body["tracking_number"] == "YK-123456789"
        assert body["carrier"] == "Yurtiçi Kargo"
        assert body["estimated_delivery"]["earliest"] < body["estimated_delivery"]["latest"]
    assert mine["estimated_delivery"] == staff_view["estimated_delivery"]


def test_estimate_is_only_shown_while_order_is_in_transit(client, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)
    assert client.get(f"/me/orders/{order['id']}", headers=auth_headers(customer)).json()["estimated_delivery"] is None
    ship(client, warehouse, order["id"], SHIPMENT)

    completed = client.post(f"/orders/{order['id']}/complete", headers=auth_headers(admin)).json()

    assert completed["estimated_delivery"] is None
    assert completed["tracking_number"] == "YK-123456789"


def test_customer_cannot_see_another_customers_shipment(client, admin, warehouse, customer, make_user, product):
    order = preparing_order(client, admin, customer, product)
    ship(client, warehouse, order["id"], SHIPMENT)
    other = make_user()

    response = client.get(f"/me/orders/{order['id']}", headers=auth_headers(other))

    assert response.status_code == 404
    assert "YK-123456789" not in response.text


def test_olist_shipped_order_without_tracking(client, db, admin, customer):
    order = Order(
        order_code="OL-TRK",
        customer_id=customer.customer.id,
        status=OrderStatus.SHIPPED,
        total_amount=Decimal("10"),
        payment_method=PaymentMethod.CREDIT_CARD,
        source=RecordSource.OLIST,
        shipped_at=datetime(2026, 11, 24, 9, 0, tzinfo=UTC),
    )
    db.add(order)
    db.flush()

    body = client.get(f"/orders/{order.id}", headers=auth_headers(admin)).json()

    assert (body["tracking_number"], body["carrier"]) == (None, None)
    assert body["estimated_delivery"] == {"earliest": "2026-11-25", "latest": "2026-11-27"}
    # Olist siparişleri salt okunurdur; takip numarası da eklenemez.
    assert update(client, admin, order.id, SHIPMENT).status_code == 409


# --- Takip numarası düzeltme ---


def update(client, user, order_id, body):
    return client.put(f"/orders/{order_id}/shipment", headers=auth_headers(user), json=body)


def test_staff_can_correct_tracking_number_with_audit(client, db, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)
    ship(client, warehouse, order["id"], SHIPMENT)

    response = update(client, warehouse, order["id"], {"tracking_number": "MNG-998877", "carrier": "MNG Kargo"})

    assert response.status_code == 200, response.text
    assert (response.json()["tracking_number"], response.json()["carrier"]) == ("MNG-998877", "MNG Kargo")
    log = db.scalar(select(AuditLog).where(AuditLog.entity_id == order["id"], AuditLog.entity_type == "order"))
    assert log.event_type == AuditEvent.ORDER_SHIPMENT_UPDATED
    assert log.actor_id == warehouse.id
    assert log.entity_label == order["order_code"]
    assert log.old_value == {"tracking_number": "YK-123456789", "carrier": "Yurtiçi Kargo"}
    assert log.new_value == {"tracking_number": "MNG-998877", "carrier": "MNG Kargo"}


def test_unchanged_shipment_writes_no_audit(client, db, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)
    ship(client, warehouse, order["id"], SHIPMENT)

    assert update(client, admin, order["id"], SHIPMENT).status_code == 200

    assert db.scalar(select(AuditLog).where(AuditLog.entity_id == order["id"], AuditLog.entity_type == "order")) is None


def test_tracking_can_only_be_corrected_while_shipped(client, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)

    response = update(client, admin, order["id"], SHIPMENT)

    assert response.status_code == 409
    assert response.json()["code"] == "SHIPMENT_NOT_EDITABLE"


def test_tracking_update_validates_format(client, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)
    ship(client, warehouse, order["id"], SHIPMENT)

    assert update(client, admin, order["id"], {"tracking_number": "bad number"}).status_code == 422


def test_tracking_update_unknown_order_and_roles(client, admin, customer):
    assert update(client, admin, 999999, SHIPMENT).status_code == 404
    assert update(client, customer, 1, SHIPMENT).status_code == 403


# --- Toplu kargo ---


def bulk_ship(client, user, body):
    return client.post("/orders/bulk-ship", headers=auth_headers(user), json=body)


def test_bulk_ship_stores_per_order_tracking_numbers(client, admin, warehouse, customer, product):
    first = preparing_order(client, admin, customer, product)
    second = preparing_order(client, admin, customer, product)

    response = bulk_ship(
        client,
        warehouse,
        {
            "order_ids": [first["id"], second["id"]],
            "shipments": [{"order_id": first["id"], "tracking_number": "PTT-100200", "carrier": "PTT Kargo"}],
        },
    )

    assert response.status_code == 200, response.text
    tracked = client.get(f"/orders/{first['id']}", headers=auth_headers(admin)).json()
    untracked = client.get(f"/orders/{second['id']}", headers=auth_headers(admin)).json()
    assert (tracked["tracking_number"], tracked["carrier"]) == ("PTT-100200", "PTT Kargo")
    # Takip numarası girilmeyen sipariş de kargolanır; numara sonradan eklenebilir.
    assert (untracked["status"], untracked["tracking_number"]) == ("shipped", None)
    assert update(client, warehouse, second["id"], SHIPMENT).json()["tracking_number"] == "YK-123456789"


def test_bulk_shipments_must_belong_to_selected_orders(client, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)

    response = bulk_ship(
        client,
        warehouse,
        {"order_ids": [order["id"]], "shipments": [{"order_id": order["id"] + 1000, "tracking_number": "12345"}]},
    )

    assert response.status_code == 422


def test_bulk_shipments_cannot_repeat_an_order(client, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)
    shipment = {"order_id": order["id"], "tracking_number": "12345"}

    response = bulk_ship(client, warehouse, {"order_ids": [order["id"]], "shipments": [shipment, shipment]})

    assert response.status_code == 422


def test_bulk_shipments_validate_tracking_format(client, admin, warehouse, customer, product):
    order = preparing_order(client, admin, customer, product)

    response = bulk_ship(
        client,
        warehouse,
        {"order_ids": [order["id"]], "shipments": [{"order_id": order["id"], "tracking_number": "x"}]},
    )

    assert response.status_code == 422
