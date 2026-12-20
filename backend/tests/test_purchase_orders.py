import threading
from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import delete, select

from app.core import clock
from app.core.config import settings
from app.core.errors import ConflictError
from app.core.security import hash_password
from app.models import (
    AuditEvent,
    AuditLog,
    Category,
    Product,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderStatus,
    StockMovement,
    StockMovementType,
    Supplier,
    User,
    UserRole,
)
from app.schemas.purchasing import ReceiveRequest
from app.services.operations_reports import StockReportService
from app.services.purchase_order_service import PurchaseOrderService
from tests.conftest import THREAD_JOIN_TIMEOUT, ConcurrentSession, auth_headers, join_threads, unique, unique_email


@pytest.fixture
def make_supplier(db):
    counter = {"n": 0}

    def factory(*, is_active: bool = True) -> Supplier:
        counter["n"] += 1
        supplier = Supplier(name=unique(f"Tedarikçi {counter['n']}"), is_active=is_active)
        db.add(supplier)
        db.flush()
        return supplier

    return factory


def create_order(client, admin, supplier, lines, **fields):
    response = client.post(
        "/purchase-orders",
        headers=auth_headers(admin),
        json={"supplier_id": supplier.id, "lines": lines, **fields},
    )
    assert response.status_code == 201, response.text
    return response.json()


def line(product, quantity, unit_cost=None):
    body = {"product_id": product.id, "quantity": quantity}
    if unit_cost is not None:
        body["unit_cost"] = unit_cost
    return body


def act(client, user, order_id, action, json=None):
    return client.post(f"/purchase-orders/{order_id}/{action}", headers=auth_headers(user), json=json)


def sent_order(client, admin, supplier, lines):
    order = create_order(client, admin, supplier, lines)
    response = act(client, admin, order["id"], "send")
    assert response.status_code == 200, response.text
    return response.json()


def movements_of(db, product):
    return db.scalars(
        select(StockMovement).where(StockMovement.product_id == product.id).order_by(StockMovement.id)
    ).all()


# --- Taslak ---


def test_admin_creates_a_draft_with_yearly_code(client, admin, make_supplier, make_product, fixed_clock):
    supplier = make_supplier()
    mouse, cable = make_product(cost_price="42.50"), make_product()

    body = create_order(client, admin, supplier, [line(mouse, 10), line(cable, 3, "7.25")], note="  Acil  ")

    year = fixed_clock.year
    assert body["code"].startswith(f"SAT-{year}-")
    assert len(body["code"]) == len(f"SAT-{year}-000001")
    assert (body["status"], body["note"], body["order_date"], body["expected_date"]) == ("draft", "Acil", None, None)
    assert body["supplier"] == {"id": supplier.id, "name": supplier.name}
    assert [(ln["quantity"], ln["unit_cost"], ln["line_total"]) for ln in body["lines"]] == [
        (10, "42.50", "425.00"),
        (3, "7.25", "21.75"),
    ]
    assert (body["line_count"], body["total_cost"], body["is_late"]) == (2, "446.75", False)
    assert [(h["from_status"], h["to_status"]) for h in body["history"]] == [(None, "draft")]
    assert body["created_by"]["id"] == admin.id


def test_codes_follow_each_other(client, admin, make_supplier, make_product):
    supplier, product = make_supplier(), make_product()

    first = create_order(client, admin, supplier, [line(product, 1)])["code"]
    second = create_order(client, admin, supplier, [line(product, 1)])["code"]

    assert int(second[-6:]) == int(first[-6:]) + 1


def test_creation_is_audited(client, db, admin, make_supplier, make_product):
    supplier = make_supplier()
    body = create_order(client, admin, supplier, [line(make_product(), 2, "10.00")])

    log = db.scalar(select(AuditLog).where(AuditLog.event_type == AuditEvent.PURCHASE_ORDER_CREATED))
    assert (log.entity_type, log.entity_id, log.entity_label) == ("purchase_order", body["id"], body["code"])
    assert log.new_value == {"supplier": supplier.name, "line_count": 1, "total_cost": "20.00"}


@pytest.mark.parametrize(
    ("payload", "status"),
    [
        ({"lines": []}, 422),
        ({"lines": [{"product_id": 1, "quantity": 0}]}, 422),
        ({"lines": [{"product_id": 1, "quantity": 1}, {"product_id": 1, "quantity": 2}]}, 422),
    ],
)
def test_invalid_lines_are_rejected(client, admin, make_supplier, payload, status):
    supplier = make_supplier()

    response = client.post(
        "/purchase-orders", headers=auth_headers(admin), json={"supplier_id": supplier.id, **payload}
    )

    assert response.status_code == status


def test_draft_needs_an_active_supplier_and_products(client, admin, make_supplier, make_product, fixed_clock):
    active, passive = make_supplier(), make_supplier(is_active=False)
    product, inactive_product = make_product(), make_product(is_active=False)

    def post(supplier_id, lines, **fields):
        return client.post(
            "/purchase-orders",
            headers=auth_headers(admin),
            json={"supplier_id": supplier_id, "lines": lines, **fields},
        ).json()

    assert post(999999, [line(product, 1)])["code"] == "SUPPLIER_NOT_FOUND"
    assert post(passive.id, [line(product, 1)])["code"] == "SUPPLIER_INACTIVE"
    assert post(active.id, [{"product_id": 999999, "quantity": 1}])["code"] == "NOT_FOUND"
    assert post(active.id, [line(inactive_product, 1)])["code"] == "PRODUCT_INACTIVE"
    yesterday = (fixed_clock.date() - timedelta(days=1)).isoformat()
    assert post(active.id, [line(product, 1)], expected_date=yesterday)["code"] == "INVALID_EXPECTED_DATE"


def test_draft_can_be_edited_in_place(client, admin, make_supplier, make_product, fixed_clock):
    supplier, other_supplier = make_supplier(), make_supplier()
    kept, dropped, added = make_product(), make_product(), make_product()
    order = create_order(client, admin, supplier, [line(kept, 1), line(dropped, 2)])
    kept_line_id = order["lines"][0]["id"]
    expected = (fixed_clock.date() + timedelta(days=3)).isoformat()

    response = client.put(
        f"/purchase-orders/{order['id']}",
        headers=auth_headers(admin),
        json={
            "supplier_id": other_supplier.id,
            "expected_date": expected,
            "note": "Güncel",
            "lines": [line(kept, 5, "9.99"), line(added, 1)],
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["supplier"]["id"], body["expected_date"], body["note"]) == (other_supplier.id, expected, "Güncel")
    assert [(ln["id"] == kept_line_id, ln["product"]["id"], ln["quantity"]) for ln in body["lines"]] == [
        (True, kept.id, 5),
        (False, added.id, 1),
    ]


# --- Taslak: ürün listesinden (öneri ekranı ve kritik stok) ---


def test_drafts_are_grouped_by_default_supplier(client, db, admin, make_supplier, make_product):
    first, second, passive = make_supplier(), make_supplier(), make_supplier(is_active=False)
    a, b, c = make_product(cost_price="5.00"), make_product(), make_product()
    orphan, with_passive = make_product(), make_product()
    a.supplier_id = b.supplier_id = first.id
    c.supplier_id = second.id
    with_passive.supplier_id = passive.id
    db.flush()

    response = client.post(
        "/purchase-orders/drafts",
        headers=auth_headers(admin),
        json={
            "items": [
                {"product_id": a.id, "quantity": 4},
                {"product_id": c.id, "quantity": 1},
                {"product_id": b.id, "quantity": 2},
                {"product_id": a.id, "quantity": 1},
                {"product_id": orphan.id, "quantity": 3},
                {"product_id": with_passive.id, "quantity": 3},
            ],
            "note": "Öneriden",
        },
    )

    assert response.status_code == 201, response.text
    body = response.json()
    orders = {o["supplier"]["id"]: o for o in body["orders"]}
    assert set(orders) == {first.id, second.id}
    assert [(ln["product"]["id"], ln["quantity"]) for ln in orders[first.id]["lines"]] == [(a.id, 5), (b.id, 2)]
    assert orders[first.id]["lines"][0]["unit_cost"] == "5.00"
    assert all(o["status"] == "draft" and o["note"] == "Öneriden" for o in body["orders"])
    assert [p["id"] for p in body["skipped"]] == [orphan.id, with_passive.id]


def test_drafts_without_any_supplier_are_rejected(client, admin, make_product):
    product = make_product()

    response = client.post(
        "/purchase-orders/drafts",
        headers=auth_headers(admin),
        json={"items": [{"product_id": product.id, "quantity": 1}]},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "NO_DEFAULT_SUPPLIER"
    assert response.json()["details"][0]["id"] == product.id


def test_drafts_reject_unknown_products(client, admin):
    response = client.post(
        "/purchase-orders/drafts", headers=auth_headers(admin), json={"items": [{"product_id": 999999, "quantity": 1}]}
    )

    assert response.status_code == 404


# --- Gönderme ---


def test_sending_sets_order_date_and_expected_date_from_lead_time(
    client, db, admin, make_supplier, make_product, fixed_clock
):
    supplier = make_supplier()
    quick, slow = make_product(), make_product()
    quick.lead_time_days, slow.lead_time_days = 2, 9
    db.flush()

    body = sent_order(client, admin, supplier, [line(quick, 1), line(slow, 1)])

    today = fixed_clock.date()
    assert body["status"] == "ordered"
    assert body["order_date"] == today.isoformat()
    assert body["expected_date"] == (today + timedelta(days=9)).isoformat()
    assert body["sent_at"] is not None
    assert [h["to_status"] for h in body["history"]] == ["draft", "ordered"]
    log = db.scalar(select(AuditLog).where(AuditLog.event_type == AuditEvent.PURCHASE_ORDER_SENT))
    assert log.new_value["expected_date"] == body["expected_date"]


def test_products_without_lead_time_use_the_default(client, admin, make_supplier, make_product, fixed_clock):
    body = sent_order(client, admin, make_supplier(), [line(make_product(), 1)])

    expected = fixed_clock.date() + timedelta(days=settings.REORDER_LEAD_TIME_DAYS)
    assert body["expected_date"] == expected.isoformat()


def test_explicit_expected_date_is_kept(client, admin, make_supplier, make_product, fixed_clock):
    expected = (fixed_clock.date() + timedelta(days=30)).isoformat()
    order = create_order(client, admin, make_supplier(), [line(make_product(), 1)], expected_date=expected)

    assert act(client, admin, order["id"], "send").json()["expected_date"] == expected


def test_only_drafts_can_be_sent_or_edited(client, admin, make_supplier, make_product):
    supplier, product = make_supplier(), make_product()
    order = sent_order(client, admin, supplier, [line(product, 1)])

    again = act(client, admin, order["id"], "send")
    edit = client.put(
        f"/purchase-orders/{order['id']}",
        headers=auth_headers(admin),
        json={"supplier_id": supplier.id, "lines": [line(product, 2)]},
    )

    assert again.status_code == edit.status_code == 409
    assert again.json()["code"] == edit.json()["code"] == "PURCHASE_ORDER_NOT_DRAFT"


def test_draft_of_a_deactivated_supplier_cannot_be_sent(client, db, admin, make_supplier, make_product):
    supplier = make_supplier()
    order = create_order(client, admin, supplier, [line(make_product(), 1)])
    supplier.is_active = False
    db.flush()

    assert act(client, admin, order["id"], "send").json()["code"] == "SUPPLIER_INACTIVE"


# --- Teslim alma ---


def test_receiving_writes_purchase_movements_to_the_ledger(client, db, admin, warehouse, make_supplier, make_product):
    supplier = make_supplier()
    mouse, cable = make_product(stock=2), make_product(stock=0)
    order = sent_order(client, admin, supplier, [line(mouse, 10), line(cable, 4)])

    response = act(client, warehouse, order["id"], "receive")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "received"
    assert body["received_at"] is not None
    assert [(ln["received_qty"], ln["remaining_qty"]) for ln in body["lines"]] == [(10, 0), (4, 0)]
    assert body["history"][-1]["to_status"] == "received"
    assert body["history"][-1]["changed_by"]["id"] == warehouse.id
    db.refresh(mouse)
    db.refresh(cable)
    assert (mouse.stock, cable.stock) == (12, 4)
    movement = movements_of(db, mouse)[-1]
    assert (movement.movement_type, movement.quantity, movement.previous_stock, movement.new_stock) == (
        StockMovementType.PURCHASE_IN,
        10,
        2,
        12,
    )
    assert movement.purchase_order_id == order["id"]
    assert movement.user_id == warehouse.id
    assert movement.description == f"Satın alma siparişi {order['code']}"
    log = db.scalar(select(AuditLog).where(AuditLog.event_type == AuditEvent.PURCHASE_ORDER_RECEIVED))
    assert log.new_value == {
        "status": "received",
        "lines": [{"sku": mouse.sku, "quantity": 10}, {"sku": cable.sku, "quantity": 4}],
        "quantity": 14,
    }


def test_order_cannot_be_received_twice(client, db, admin, make_supplier, make_product):
    product = make_product(stock=0)
    order = sent_order(client, admin, make_supplier(), [line(product, 5)])

    assert act(client, admin, order["id"], "receive").status_code == 200
    again = act(client, admin, order["id"], "receive")

    assert again.status_code == 409
    assert again.json()["code"] == "PURCHASE_ORDER_ALREADY_RECEIVED"
    db.refresh(product)
    assert product.stock == 5
    assert len(movements_of(db, product)) == 1


def test_partial_receipts_add_up(client, db, admin, warehouse, make_supplier, make_product):
    mouse, cable = make_product(stock=0), make_product(stock=0)
    order = sent_order(client, admin, make_supplier(), [line(mouse, 10), line(cable, 4)])
    mouse_line, cable_line = (ln["id"] for ln in order["lines"])

    first = act(client, warehouse, order["id"], "receive", {"lines": [{"line_id": mouse_line, "quantity": 6}]})
    assert first.status_code == 200, first.text
    assert first.json()["status"] == "partially_received"
    assert first.json()["received_at"] is None
    assert [ln["remaining_qty"] for ln in first.json()["lines"]] == [4, 4]

    too_much = act(client, warehouse, order["id"], "receive", {"lines": [{"line_id": mouse_line, "quantity": 5}]})
    assert too_much.status_code == 409
    assert too_much.json()["code"] == "RECEIPT_EXCEEDS_REMAINING"
    assert too_much.json()["details"] == [{"line_id": mouse_line, "requested": 5, "remaining": 4}]

    rest = act(client, warehouse, order["id"], "receive")
    assert rest.json()["status"] == "received"
    db.refresh(mouse)
    db.refresh(cable)
    assert (mouse.stock, cable.stock) == (10, 4)
    assert [m.quantity for m in movements_of(db, mouse)] == [6, 4]
    statuses = [h["to_status"] for h in rest.json()["history"]]
    assert statuses == ["draft", "ordered", "partially_received", "received"]
    assert cable_line in [ln["id"] for ln in rest.json()["lines"]]


def test_receipt_lines_must_belong_to_the_order(client, admin, make_supplier, make_product):
    order = sent_order(client, admin, make_supplier(), [line(make_product(), 2)])

    unknown = act(client, admin, order["id"], "receive", {"lines": [{"line_id": 999999, "quantity": 1}]})
    empty = act(client, admin, order["id"], "receive", {"lines": []})

    assert unknown.json()["code"] == "PURCHASE_ORDER_LINE_NOT_FOUND"
    assert empty.json()["code"] == "RECEIPT_EMPTY"


def test_drafts_and_cancelled_orders_cannot_be_received(client, admin, make_supplier, make_product):
    supplier, product = make_supplier(), make_product()
    draft = create_order(client, admin, supplier, [line(product, 1)])
    cancelled = create_order(client, admin, supplier, [line(product, 1)])
    act(client, admin, cancelled["id"], "cancel")

    for order in (draft, cancelled):
        response = act(client, admin, order["id"], "receive")
        assert response.status_code == 409
        assert response.json()["code"] == "PURCHASE_ORDER_NOT_RECEIVABLE"


def test_inactive_products_can_still_be_received(client, db, admin, make_supplier, make_product):
    product = make_product(stock=1)
    order = sent_order(client, admin, make_supplier(), [line(product, 2)])
    product.is_active = False
    db.flush()

    assert act(client, admin, order["id"], "receive").status_code == 200
    db.refresh(product)
    assert product.stock == 3


@pytest.mark.parametrize("strategy", ["optimistic", "none"])
def test_receiving_works_with_every_stock_strategy(
    client, db, admin, make_supplier, make_product, monkeypatch, strategy
):
    monkeypatch.setattr(settings, "STOCK_STRATEGY", strategy)
    product = make_product(stock=3)
    order = sent_order(client, admin, make_supplier(), [line(product, 4)])

    assert act(client, admin, order["id"], "receive").status_code == 200
    db.refresh(product)
    assert product.stock == 7


def test_purchase_receipts_count_as_incoming_in_reports_and_history(client, db, admin, make_supplier, make_product):
    product = make_product(stock=0)
    order = sent_order(client, admin, make_supplier(), [line(product, 6)])
    act(client, admin, order["id"], "receive")

    history = client.get(
        "/stock/movements", params={"type": "purchase_in", "product_id": product.id}, headers=auth_headers(admin)
    ).json()
    assert [m["movement_type"] for m in history["items"]] == ["purchase_in"]
    # Hareket zamanı veritabanında yazılır; rapor günü de ondan alınır, gece yarısı testi değiştirmez.
    moved_on = datetime.fromisoformat(history["items"][0]["created_at"]).astimezone(clock.BUSINESS_TZ).date()
    report = StockReportService(db).build(moved_on, moved_on, product.category_id)
    (row,) = [r for r in report.rows if r.product_id == product.id]
    assert (row.stock_in, row.stock_out, row.closing_stock) == (6, 0, 6)


# --- İptal ---


def test_cancel_keeps_received_units_and_closes_the_order(client, db, admin, make_supplier, make_product):
    product = make_product(stock=0)
    order = sent_order(client, admin, make_supplier(), [line(product, 10)])
    act(client, admin, order["id"], "receive", {"lines": [{"line_id": order["lines"][0]["id"], "quantity": 3}]})

    response = act(client, admin, order["id"], "cancel")

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert response.json()["cancelled_at"] is not None
    db.refresh(product)
    assert product.stock == 3
    log = db.scalar(select(AuditLog).where(AuditLog.event_type == AuditEvent.PURCHASE_ORDER_CANCELLED))
    assert (log.old_value, log.new_value) == ({"status": "partially_received"}, {"status": "cancelled"})
    assert act(client, admin, order["id"], "cancel").json()["code"] == "PURCHASE_ORDER_CLOSED"


def test_received_order_cannot_be_cancelled(client, admin, make_supplier, make_product):
    order = sent_order(client, admin, make_supplier(), [line(make_product(), 1)])
    act(client, admin, order["id"], "receive")

    assert act(client, admin, order["id"], "cancel").json()["code"] == "PURCHASE_ORDER_CLOSED"


# --- Liste ---


def test_list_filters_by_status_supplier_code_and_lateness(
    client, db, admin, warehouse, make_supplier, make_product, fixed_clock
):
    first, second = make_supplier(), make_supplier()
    product = make_product()
    draft = create_order(client, admin, first, [line(product, 2, "1.50")])
    late = sent_order(client, admin, second, [line(product, 1)])
    db.get(PurchaseOrder, late["id"]).expected_date = fixed_clock.date() - timedelta(days=1)
    db.flush()

    def get(**params):
        return client.get("/purchase-orders", params=params, headers=auth_headers(warehouse)).json()

    by_supplier = get(supplier_id=first.id)
    assert [o["id"] for o in by_supplier["items"]] == [draft["id"]]
    assert (by_supplier["items"][0]["line_count"], by_supplier["items"][0]["total_cost"]) == (1, "3.00")
    assert [o["id"] for o in get(status="ordered", supplier_id=second.id)["items"]] == [late["id"]]
    assert [o["id"] for o in get(search=draft["code"])["items"]] == [draft["id"]]
    late_items = get(late="true")["items"]
    assert late["id"] in [o["id"] for o in late_items]
    assert all(o["is_late"] for o in late_items)
    assert client.get(f"/purchase-orders/{late['id']}", headers=auth_headers(warehouse)).json()["is_late"] is True


def test_list_filters_by_product_for_open_orders(client, admin, warehouse, make_supplier, make_product):
    supplier = make_supplier()
    product, other = make_product(), make_product()
    ordered = sent_order(client, admin, supplier, [line(product, 5), line(other, 1)])
    partial = sent_order(client, admin, supplier, [line(product, 4)])
    act(client, admin, partial["id"], "receive", {"lines": [{"line_id": partial["lines"][0]["id"], "quantity": 1}]})
    create_order(client, admin, supplier, [line(product, 2)])
    received = sent_order(client, admin, supplier, [line(product, 1)])
    act(client, admin, received["id"], "receive")
    only_other = sent_order(client, admin, supplier, [line(other, 3)])

    response = client.get(
        "/purchase-orders",
        params={"product_id": product.id, "status": ["ordered", "partially_received"]},
        headers=auth_headers(warehouse),
    )

    assert response.status_code == 200
    body = response.json()
    assert [o["id"] for o in body["items"]] == [partial["id"], ordered["id"]]
    assert body["total"] == 2
    other_ids = [
        o["id"]
        for o in client.get(
            "/purchase-orders", params={"product_id": other.id}, headers=auth_headers(warehouse)
        ).json()["items"]
    ]
    assert other_ids == [only_other["id"], ordered["id"]]


def test_unknown_order_is_404(client, admin):
    assert client.get("/purchase-orders/999999", headers=auth_headers(admin)).status_code == 404
    assert act(client, admin, 999999, "send").status_code == 404


# --- Yetkiler ---


def test_warehouse_can_view_and_receive_only(client, admin, warehouse, make_supplier, make_product):
    supplier, product = make_supplier(), make_product()
    order = sent_order(client, admin, supplier, [line(product, 1)])
    headers = auth_headers(warehouse)

    assert client.get("/purchase-orders", headers=headers).status_code == 200
    assert client.get(f"/purchase-orders/{order['id']}", headers=headers).status_code == 200
    assert client.post("/purchase-orders", headers=headers, json={}).status_code == 403
    assert client.post("/purchase-orders/drafts", headers=headers, json={}).status_code == 403
    assert act(client, warehouse, order["id"], "send").status_code == 403
    assert act(client, warehouse, order["id"], "cancel").status_code == 403
    assert act(client, warehouse, order["id"], "receive").status_code == 200


def test_customers_cannot_use_purchase_orders(client, customer):
    headers = auth_headers(customer)

    assert client.get("/purchase-orders", headers=headers).status_code == 403
    assert client.post("/purchase-orders/1/receive", headers=headers).status_code == 403


# --- Eşzamanlılık: gerçek commit'lerle ---


@pytest.fixture
def committed_order():
    with ConcurrentSession() as session:
        user = User(
            full_name="Satın Alma Depo",
            email=unique_email("purchase"),
            password_hash=hash_password("Test1234"),
            role=UserRole.WAREHOUSE,
        )
        category = Category(name=unique("Satın Alma Testi"))
        supplier = Supplier(name=unique("Eşzamanlı Tedarikçi"))
        product = Product(
            sku=unique("PO"), name="Satın Alma Ürünü", category=category, stock=5, min_stock=0, sale_price=Decimal("1")
        )
        session.add_all([user, category, supplier, product])
        session.flush()
        order = PurchaseOrder(
            code=unique("SAT-TEST"),
            supplier_id=supplier.id,
            status=PurchaseOrderStatus.ORDERED,
            lines=[PurchaseOrderLine(product_id=product.id, quantity=8, unit_cost=Decimal("1"))],
        )
        session.add(order)
        session.commit()
        ids = (user.id, product.id, category.id, supplier.id, order.id)
    yield ids
    with ConcurrentSession() as session:
        session.execute(delete(AuditLog).where(AuditLog.actor_id == ids[0]))
        session.execute(delete(StockMovement).where(StockMovement.product_id == ids[1]))
        session.execute(delete(PurchaseOrder).where(PurchaseOrder.id == ids[4]))
        session.execute(delete(Product).where(Product.id == ids[1]))
        session.execute(delete(Supplier).where(Supplier.id == ids[3]))
        session.execute(delete(Category).where(Category.id == ids[2]))
        session.execute(delete(User).where(User.id == ids[0]))
        session.commit()


@pytest.mark.parametrize("strategy", ["pessimistic", "optimistic"])
def test_concurrent_receipts_add_stock_once(committed_order, monkeypatch, strategy):
    monkeypatch.setattr(settings, "STOCK_STRATEGY", strategy)
    user_id, product_id, _, _, order_id = committed_order
    barrier = threading.Barrier(2, timeout=THREAD_JOIN_TIMEOUT)
    results: list[str] = []

    def receive():
        with ConcurrentSession() as session:
            actor = session.get(User, user_id)
            barrier.wait()
            try:
                PurchaseOrderService(session).receive(actor, order_id, ReceiveRequest())
                results.append("ok")
            except ConflictError as exc:
                results.append(exc.code)

    threads = [threading.Thread(target=receive) for _ in range(2)]
    for thread in threads:
        thread.start()
    join_threads(threads)

    assert sorted(results) == ["PURCHASE_ORDER_ALREADY_RECEIVED", "ok"]
    with ConcurrentSession() as session:
        assert session.get(Product, product_id).stock == 13
        movements = session.scalars(select(StockMovement).where(StockMovement.product_id == product_id)).all()
        assert [(m.movement_type, m.previous_stock, m.new_stock) for m in movements] == [
            (StockMovementType.PURCHASE_IN, 5, 13)
        ]
        assert session.get(PurchaseOrder, order_id).status == PurchaseOrderStatus.RECEIVED
