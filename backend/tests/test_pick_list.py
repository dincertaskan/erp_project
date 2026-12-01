"""Toplu toplama listesi ve toplu kargo (PBI-56)."""

from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.models import AuditLog, Order, OrderItem, OrderStatus, OrderStatusHistory, PaymentMethod, RecordSource
from tests.conftest import auth_headers


def create_order(client, admin, customer, items):
    payload = {
        "customer_id": customer.customer.id,
        "items": [{"product_id": p.id, "quantity": q} for p, q in items],
        "payment_method": "bank_transfer",
    }
    response = client.post("/orders", headers=auth_headers(admin), json=payload)
    assert response.status_code == 201
    return response.json()


def preparing_order(client, admin, customer, items):
    order = create_order(client, admin, customer, items)
    assert client.post(f"/orders/{order['id']}/approve", headers=auth_headers(admin)).status_code == 200
    return order


@pytest.fixture
def products(make_product):
    return {
        "b": make_product(sku="PICK-B", name="Mouse", stock=100),
        "a": make_product(sku="PICK-A", name="Klavye", stock=100),
        "c": make_product(sku="PICK-C", name="Kablo", stock=100),
    }


def pick_list(client, user, ids):
    return client.post("/orders/pick-list", headers=auth_headers(user), json={"order_ids": ids})


def bulk_ship(client, user, ids):
    return client.post("/orders/bulk-ship", headers=auth_headers(user), json={"order_ids": ids})


# --- Toplama listesi ---


def test_pick_list_aggregates_items_per_product_sorted_by_sku(client, admin, warehouse, customer, products):
    first = preparing_order(client, admin, customer, [(products["b"], 2), (products["a"], 1)])
    second = preparing_order(client, admin, customer, [(products["b"], 3), (products["c"], 4)])

    response = pick_list(client, warehouse, [second["id"], first["id"], first["id"]])

    assert response.status_code == 200
    body = response.json()
    assert [o["order_code"] for o in body["orders"]] == [first["order_code"], second["order_code"]]
    assert body["orders"][0]["customer"]["full_name"] == customer.customer.full_name
    assert body["orders"][0]["item_count"] == 2
    assert [(line["sku"], line["name"], line["quantity"]) for line in body["lines"]] == [
        ("PICK-A", "Klavye", 1),
        ("PICK-B", "Mouse", 5),
        ("PICK-C", "Kablo", 4),
    ]
    mouse = body["lines"][1]
    assert [(o["order_code"], o["quantity"]) for o in mouse["orders"]] == [
        (first["order_code"], 2),
        (second["order_code"], 3),
    ]
    assert body["total_quantity"] == 10


def test_pick_list_rejects_orders_that_are_not_preparing(client, admin, customer, products):
    ready = preparing_order(client, admin, customer, [(products["a"], 1)])
    pending = create_order(client, admin, customer, [(products["b"], 1)])

    response = pick_list(client, admin, [ready["id"], pending["id"]])

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "ORDERS_NOT_PREPARING"
    assert body["details"] == {"order_codes": [pending["order_code"]]}
    assert pending["order_code"] in body["message"]


def test_pick_list_rejects_olist_orders(client, db, admin, customer, products):
    olist = Order(
        order_code="OL-PICK",
        customer_id=customer.customer.id,
        status=OrderStatus.PREPARING,
        total_amount=Decimal("100"),
        payment_method=PaymentMethod.CREDIT_CARD,
        source=RecordSource.OLIST,
    )
    olist.items.append(
        OrderItem(product=products["a"], quantity=1, unit_price=Decimal("100"), line_total=Decimal("100"))
    )
    db.add(olist)
    db.flush()

    assert pick_list(client, admin, [olist.id]).status_code == 422
    assert bulk_ship(client, admin, [olist.id]).status_code == 409


def test_unknown_order_is_404(client, admin):
    response = pick_list(client, admin, [999999])

    assert response.status_code == 404
    assert response.json()["details"] == {"order_ids": [999999]}


def test_warehouse_cannot_list_orders_it_cannot_see(client, admin, warehouse, customer, products):
    pending = create_order(client, admin, customer, [(products["a"], 1)])

    # Depo personeli onay bekleyen siparişi göremez; kodu da yanıtta görünmez.
    response = pick_list(client, warehouse, [pending["id"]])

    assert response.status_code == 404
    assert pending["order_code"] not in response.text


@pytest.mark.parametrize("ids", [[], list(range(1, 202))])
def test_order_ids_must_be_between_one_and_two_hundred(client, admin, ids):
    assert pick_list(client, admin, ids).status_code == 422
    assert bulk_ship(client, admin, ids).status_code == 422


# --- Toplu kargo ---


def test_bulk_ship_ships_all_orders_like_single_ship(client, db, admin, warehouse, customer, products):
    first = preparing_order(client, admin, customer, [(products["a"], 1)])
    second = preparing_order(client, admin, customer, [(products["b"], 2)])
    audits_before = db.scalar(select(func.count()).select_from(AuditLog))

    response = bulk_ship(client, warehouse, [first["id"], second["id"]])

    assert response.status_code == 200
    assert response.json()["shipped"] == [
        {"id": first["id"], "order_code": first["order_code"]},
        {"id": second["id"], "order_code": second["order_code"]},
    ]
    for order_id in (first["id"], second["id"]):
        detail = client.get(f"/orders/{order_id}", headers=auth_headers(admin)).json()
        assert detail["status"] == "shipped"
        assert detail["shipped_at"] is not None
        last = detail["history"][-1]
        assert (last["from_status"], last["to_status"]) == ("preparing", "shipped")
        assert last["changed_by"]["id"] == warehouse.id
    # Tekil kargo işlemi denetim kaydı yazmaz; toplu işlem de yazmaz.
    assert db.scalar(select(func.count()).select_from(AuditLog)) == audits_before


def test_bulk_ship_is_all_or_nothing(client, db, admin, warehouse, customer, products):
    ready = preparing_order(client, admin, customer, [(products["a"], 1)])
    shipped = preparing_order(client, admin, customer, [(products["b"], 1)])
    response = client.post(
        f"/orders/{shipped['id']}/ship", headers=auth_headers(warehouse), json={"tracking_number": "YK-1000001"}
    )
    assert response.status_code == 200
    history_before = db.scalar(select(func.count()).select_from(OrderStatusHistory))

    response = bulk_ship(client, warehouse, [ready["id"], shipped["id"]])

    assert response.status_code == 409
    assert response.json()["code"] == "ORDERS_NOT_PREPARING"
    assert response.json()["details"] == {"order_codes": [shipped["order_code"]]}
    db.expire_all()
    assert db.get(Order, ready["id"]).status == OrderStatus.PREPARING
    assert db.scalar(select(func.count()).select_from(OrderStatusHistory)) == history_before


def test_customer_cannot_use_bulk_endpoints(client, customer):
    assert pick_list(client, customer, [1]).status_code == 403
    assert bulk_ship(client, customer, [1]).status_code == 403
