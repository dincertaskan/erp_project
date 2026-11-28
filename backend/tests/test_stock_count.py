import threading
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
    Order,
    OrderItem,
    OrderStatus,
    PaymentMethod,
    Product,
    RecordSource,
    StockCount,
    StockCountLine,
    StockMovement,
    StockMovementType,
    User,
    UserRole,
)
from app.services.operations_reports import StockReportService
from app.services.stock_count_service import StockCountService
from tests.conftest import THREAD_JOIN_TIMEOUT, ConcurrentSession, auth_headers, join_threads, unique, unique_email


def open_count(client, user, note=None):
    response = client.post("/stock/counts", headers=auth_headers(user), json={"note": note})
    assert response.status_code == 201, response.text
    return response.json()


def count_line(client, user, count_id, product, counted_qty):
    return client.put(
        f"/stock/counts/{count_id}/lines",
        headers=auth_headers(user),
        json={"product_id": product.id, "counted_qty": counted_qty},
    )


def complete(client, user, count_id):
    return client.post(f"/stock/counts/{count_id}/complete", headers=auth_headers(user))


def movements_of(db, product):
    return db.scalars(
        select(StockMovement).where(StockMovement.product_id == product.id).order_by(StockMovement.id)
    ).all()


# --- Oturum ---


def test_warehouse_opens_a_draft_count(client, warehouse):
    body = open_count(client, warehouse, "  Raf A  ")

    assert body["status"] == "draft"
    assert body["note"] == "Raf A"
    assert body["created_by"] == {"id": warehouse.id, "full_name": warehouse.full_name}
    assert (body["lines"], body["line_count"], body["completed_at"]) == ([], 0, None)


def test_lines_are_upserted_by_product_and_show_the_live_difference(client, db, admin, make_product):
    product = make_product(stock=10)
    count = open_count(client, admin)

    first = count_line(client, admin, count["id"], product, 7)
    second = count_line(client, admin, count["id"], product, 12)

    assert first.status_code == second.status_code == 200
    line = second.json()
    assert line["id"] == first.json()["id"]
    assert line["product"] == {"id": product.id, "sku": product.sku, "name": product.name}
    assert (line["counted_qty"], line["system_qty"], line["difference"], line["movement_id"]) == (12, 10, 2, None)
    assert (line["reserved_qty"], line["expected_qty"]) == (0, 10)
    detail = client.get(f"/stock/counts/{count['id']}", headers=auth_headers(admin)).json()
    assert [(item["product"]["id"], item["counted_qty"]) for item in detail["lines"]] == [(product.id, 12)]
    assert (detail["line_count"], detail["difference_count"]) == (1, 1)
    # Taslak stoğa dokunmaz.
    db.refresh(product)
    assert product.stock == 10
    assert movements_of(db, product) == []


def test_line_can_be_removed_from_a_draft(client, db, warehouse, make_product):
    product = make_product()
    count = open_count(client, warehouse)
    count_line(client, warehouse, count["id"], product, 3)

    response = client.delete(f"/stock/counts/{count['id']}/lines/{product.id}", headers=auth_headers(warehouse))

    assert response.status_code == 204
    assert db.scalar(select(StockCountLine).where(StockCountLine.count_id == count["id"])) is None
    again = client.delete(f"/stock/counts/{count['id']}/lines/{product.id}", headers=auth_headers(warehouse))
    assert again.status_code == 404


@pytest.mark.parametrize("counted_qty", [-1, 1_000_001])
def test_counted_quantity_must_be_in_range(client, warehouse, make_product, counted_qty):
    product = make_product()
    count = open_count(client, warehouse)

    assert count_line(client, warehouse, count["id"], product, counted_qty).status_code == 422


def test_inactive_and_unknown_products_are_rejected(client, warehouse, make_product):
    count = open_count(client, warehouse)
    inactive = make_product(is_active=False)

    response = count_line(client, warehouse, count["id"], inactive, 1)
    assert (response.status_code, response.json()["code"]) == (400, "PRODUCT_INACTIVE")
    missing = client.put(
        f"/stock/counts/{count['id']}/lines",
        headers=auth_headers(warehouse),
        json={"product_id": 999999, "counted_qty": 1},
    )
    assert missing.status_code == 404


def test_unknown_count_is_404(client, warehouse, make_product):
    product = make_product()

    assert client.get("/stock/counts/999999", headers=auth_headers(warehouse)).status_code == 404
    assert count_line(client, warehouse, 999999, product, 1).status_code == 404
    assert complete(client, warehouse, 999999).status_code == 404


# --- Tamamlama ---


def test_completion_writes_count_adjustments_to_the_ledger(client, db, warehouse, make_product):
    surplus = make_product(stock=10)
    shortage = make_product(stock=10)
    exact = make_product(stock=4)
    count = open_count(client, warehouse)
    count_line(client, warehouse, count["id"], surplus, 13)
    count_line(client, warehouse, count["id"], shortage, 6)
    count_line(client, warehouse, count["id"], exact, 4)

    response = complete(client, warehouse, count["id"])

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "completed"
    assert body["completed_at"] is not None
    assert body["closed_by"]["id"] == warehouse.id
    assert (body["line_count"], body["difference_count"]) == (3, 2)
    description = f"Sayım düzeltmesi #{count['id']}"

    (surplus_move,) = movements_of(db, surplus)
    assert (surplus_move.movement_type, surplus_move.quantity) == (StockMovementType.COUNT_IN, 3)
    assert (surplus_move.previous_stock, surplus_move.new_stock) == (10, 13)
    assert (surplus_move.description, surplus_move.user_id) == (description, warehouse.id)

    (shortage_move,) = movements_of(db, shortage)
    assert (shortage_move.movement_type, shortage_move.quantity) == (StockMovementType.COUNT_OUT, 4)
    assert (shortage_move.previous_stock, shortage_move.new_stock, shortage_move.description) == (10, 6, description)

    # Fark sıfırsa hareket yazılmaz.
    assert movements_of(db, exact) == []

    for product in (surplus, shortage, exact):
        db.refresh(product)
    assert (surplus.stock, shortage.stock, exact.stock) == (13, 6, 4)

    lines = {line["product"]["id"]: line for line in body["lines"]}
    assert (lines[surplus.id]["system_qty"], lines[surplus.id]["difference"]) == (10, 3)
    assert lines[surplus.id]["movement_id"] == surplus_move.id
    assert (lines[shortage.id]["system_qty"], lines[shortage.id]["difference"]) == (10, -4)
    assert (lines[exact.id]["difference"], lines[exact.id]["movement_id"]) == (0, None)


def test_differences_are_stored_for_later_analysis(client, db, warehouse, make_product):
    product = make_product(stock=8)
    count = open_count(client, warehouse)
    count_line(client, warehouse, count["id"], product, 5)
    complete(client, warehouse, count["id"])

    line = db.scalar(select(StockCountLine).where(StockCountLine.product_id == product.id))
    assert (line.system_qty, line.reserved_qty, line.counted_qty, line.difference) == (8, 0, 5, -3)
    assert line.counted_at is not None
    assert db.get(StockCount, count["id"]).completed_at is not None


def test_difference_uses_the_stock_at_completion(client, db, warehouse, make_product):
    """Sayım girildikten sonra satılan ürünün farkı tamamlanma anındaki stoğa göre hesaplanır."""
    product = make_product(stock=10)
    count = open_count(client, warehouse)
    count_line(client, warehouse, count["id"], product, 9)
    client.post(
        "/stock/movements",
        headers=auth_headers(warehouse),
        json={"product_id": product.id, "movement_type": "out", "quantity": 4, "description": "Fire"},
    )

    body = complete(client, warehouse, count["id"]).json()

    assert (body["lines"][0]["system_qty"], body["lines"][0]["difference"]) == (6, 3)
    db.refresh(product)
    assert product.stock == 9


def test_counting_zero_empties_the_stock_without_going_negative(client, db, warehouse, make_product):
    product = make_product(stock=5)
    count = open_count(client, warehouse)
    count_line(client, warehouse, count["id"], product, 0)

    assert complete(client, warehouse, count["id"]).status_code == 200

    db.refresh(product)
    assert product.stock == 0
    (movement,) = movements_of(db, product)
    assert (movement.movement_type, movement.quantity, movement.new_stock) == (StockMovementType.COUNT_OUT, 5, 0)


def test_completion_is_audited(client, db, admin, make_product):
    first, second = make_product(stock=2), make_product(stock=2)
    count = open_count(client, admin)
    count_line(client, admin, count["id"], first, 5)
    count_line(client, admin, count["id"], second, 2)

    complete(client, admin, count["id"])

    log = db.scalar(select(AuditLog).where(AuditLog.event_type == AuditEvent.STOCK_COUNT_COMPLETED))
    assert (log.actor_id, log.entity_type, log.entity_id) == (admin.id, "stock_count", count["id"])
    assert log.entity_label == f"Sayım #{count['id']}"
    assert log.new_value == {"line_count": 2, "difference_count": 1, "net_difference": 3}


def test_empty_count_cannot_be_completed(client, warehouse):
    count = open_count(client, warehouse)

    response = complete(client, warehouse, count["id"])

    assert (response.status_code, response.json()["code"]) == (400, "STOCK_COUNT_EMPTY")


def test_completed_count_cannot_be_changed(client, db, warehouse, make_product):
    product = make_product(stock=1)
    count = open_count(client, warehouse)
    count_line(client, warehouse, count["id"], product, 2)
    complete(client, warehouse, count["id"])
    count_id = count["id"]

    responses = [
        complete(client, warehouse, count_id),
        count_line(client, warehouse, count_id, product, 5),
        client.delete(f"/stock/counts/{count_id}/lines/{product.id}", headers=auth_headers(warehouse)),
        client.post(f"/stock/counts/{count_id}/cancel", headers=auth_headers(warehouse)),
    ]

    assert [(r.status_code, r.json()["code"]) for r in responses] == [(409, "STOCK_COUNT_CLOSED")] * 4
    db.refresh(product)
    assert product.stock == 2
    assert len(movements_of(db, product)) == 1


def test_cancelled_count_leaves_stock_alone(client, db, warehouse, make_product):
    product = make_product(stock=4)
    count = open_count(client, warehouse)
    count_line(client, warehouse, count["id"], product, 1)

    response = client.post(f"/stock/counts/{count['id']}/cancel", headers=auth_headers(warehouse))

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert response.json()["cancelled_at"] is not None
    assert complete(client, warehouse, count["id"]).json()["code"] == "STOCK_COUNT_CLOSED"
    db.refresh(product)
    assert product.stock == 4
    assert movements_of(db, product) == []


@pytest.mark.parametrize("strategy", ["optimistic", "none"])
def test_completion_works_with_every_stock_strategy(client, db, warehouse, make_product, monkeypatch, strategy):
    monkeypatch.setattr(settings, "STOCK_STRATEGY", strategy)
    product = make_product(stock=3)
    count = open_count(client, warehouse)
    count_line(client, warehouse, count["id"], product, 7)

    assert complete(client, warehouse, count["id"]).status_code == 200

    db.refresh(product)
    assert product.stock == 7


# --- Hazırlanan siparişler: stoğu onayda düşülmüş ama ürünü hâlâ rafta ---


def approved_order(client, admin, customer, product, quantity, *, ship=False):
    """Uygulamadan sipariş oluşturup onaylar (Hazırlanıyor); istenirse kargoya da verir."""
    order = client.post(
        "/orders",
        headers=auth_headers(admin),
        json={
            "customer_id": customer.customer.id,
            "items": [{"product_id": product.id, "quantity": quantity}],
            "payment_method": "bank_transfer",
        },
    ).json()
    assert client.post(f"/orders/{order['id']}/approve", headers=auth_headers(admin)).status_code == 200
    if ship:
        assert (
            client.post(
                f"/orders/{order['id']}/ship", headers=auth_headers(admin), json={"tracking_number": "YK-1000001"}
            ).status_code
            == 200
        )
    return order


def test_units_of_preparing_orders_are_expected_on_the_shelf(client, db, admin, customer, make_product):
    product = make_product(stock=10)
    approved_order(client, admin, customer, product, 3)
    db.refresh(product)
    assert product.stock == 7
    count = open_count(client, admin)

    # Rafta 10 adet var: 7 satılabilir + onaylanmış siparişin henüz kargolanmamış 3 adedi.
    live = count_line(client, admin, count["id"], product, 10).json()
    assert (live["system_qty"], live["reserved_qty"], live["expected_qty"], live["difference"]) == (7, 3, 10, 0)
    listed = client.get("/stock/counts", headers=auth_headers(admin), params={"status": "draft"}).json()
    assert next(item for item in listed["items"] if item["id"] == count["id"])["difference_count"] == 0

    body = complete(client, admin, count["id"]).json()

    assert (body["lines"][0]["reserved_qty"], body["lines"][0]["difference"]) == (3, 0)
    db.refresh(product)
    assert product.stock == 7
    assert [m.movement_type for m in movements_of(db, product)] == [StockMovementType.ORDER_OUT]
    line = db.scalar(select(StockCountLine).where(StockCountLine.count_id == count["id"]))
    assert (line.system_qty, line.reserved_qty, line.counted_qty, line.difference) == (7, 3, 10, 0)


def test_shortage_is_measured_against_stock_plus_reserved(client, db, admin, customer, make_product):
    product = make_product(stock=10)
    approved_order(client, admin, customer, product, 3)
    count = open_count(client, admin)
    count_line(client, admin, count["id"], product, 8)

    body = complete(client, admin, count["id"]).json()

    assert body["lines"][0]["difference"] == -2
    db.refresh(product)
    assert product.stock == 5
    movement = movements_of(db, product)[-1]
    assert (movement.movement_type, movement.quantity, movement.previous_stock, movement.new_stock) == (
        StockMovementType.COUNT_OUT,
        2,
        7,
        5,
    )


def test_count_below_reserved_is_rejected(client, db, admin, customer, make_product):
    product = make_product(stock=10)
    other = make_product(stock=4)
    approved_order(client, admin, customer, product, 6)
    count = open_count(client, admin)
    count_line(client, admin, count["id"], product, 5)
    count_line(client, admin, count["id"], other, 1)

    response = complete(client, admin, count["id"])

    assert response.status_code == 409
    body = response.json()
    assert body["code"] == "STOCK_COUNT_BELOW_RESERVED"
    assert "siparişler sayılandan fazla ürün gerektiriyor" in body["message"]
    assert body["details"] == [
        {"product_id": product.id, "sku": product.sku, "name": product.name, "counted": 5, "reserved": 6}
    ]
    # Hiçbir şey yazılmaz; sayım açık kalır.
    db.expire_all()
    assert db.get(StockCount, count["id"]).status == "draft"
    assert (db.get(Product, product.id).stock, db.get(Product, other.id).stock) == (4, 4)
    assert movements_of(db, other) == []


def test_shipped_orders_are_not_reserved(client, db, admin, customer, make_product):
    product = make_product(stock=10)
    approved_order(client, admin, customer, product, 3, ship=True)
    count = open_count(client, admin)

    line = count_line(client, admin, count["id"], product, 7).json()

    assert (line["system_qty"], line["reserved_qty"], line["difference"]) == (7, 0, 0)


def test_olist_preparing_orders_are_not_reserved(client, db, admin, customer, make_product):
    product = make_product(stock=10)
    order = Order(
        order_code=unique("OLIST"),
        customer_id=customer.customer.id,
        status=OrderStatus.PREPARING,
        payment_method=PaymentMethod.CREDIT_CARD,
        total_amount=Decimal("300"),
        source=RecordSource.OLIST,
        items=[OrderItem(product=product, quantity=3, unit_price=Decimal("100"), line_total=Decimal("300"))],
    )
    db.add(order)
    db.flush()
    count = open_count(client, admin)
    count_line(client, admin, count["id"], product, 10)

    body = complete(client, admin, count["id"]).json()

    assert (body["lines"][0]["reserved_qty"], body["lines"][0]["difference"]) == (0, 0)
    db.refresh(product)
    assert product.stock == 10


# --- Liste ve diğer ekranlar ---


def test_list_puts_drafts_first_and_filters_by_status(client, warehouse, make_product):
    product = make_product(stock=5)
    done = open_count(client, warehouse)
    count_line(client, warehouse, done["id"], product, 6)
    complete(client, warehouse, done["id"])
    draft = open_count(client, warehouse)
    newer_draft = open_count(client, warehouse)
    complete_newer = open_count(client, warehouse)
    count_line(client, warehouse, complete_newer["id"], product, 6)
    complete(client, warehouse, complete_newer["id"])

    body = client.get("/stock/counts", headers=auth_headers(warehouse), params={"page_size": 100}).json()
    ids = [item["id"] for item in body["items"]]
    expected = [newer_draft["id"], draft["id"], complete_newer["id"], done["id"]]
    assert sorted(expected, key=ids.index) == expected
    done_item = next(item for item in body["items"] if item["id"] == done["id"])
    assert (done_item["status"], done_item["line_count"], done_item["difference_count"]) == ("completed", 1, 1)

    drafts = client.get("/stock/counts", headers=auth_headers(warehouse), params={"status": "draft"}).json()
    assert {item["status"] for item in drafts["items"]} == {"draft"}
    assert {draft["id"], newer_draft["id"]} <= {item["id"] for item in drafts["items"]}


def test_count_movements_appear_in_history_and_stock_report(client, db, admin, make_product):
    product = make_product(stock=10)
    count = open_count(client, admin)
    count_line(client, admin, count["id"], product, 4)
    complete(client, admin, count["id"])

    history = client.get(
        "/stock/movements", headers=auth_headers(admin), params={"product_id": product.id, "type": "count_out"}
    ).json()
    assert [(m["movement_type"], m["quantity"]) for m in history["items"]] == [("count_out", 6)]

    today = clock.now().date()
    report = StockReportService(db).build(today, today, product.category_id)
    (row,) = [r for r in report.rows if r.product_id == product.id]
    assert (row.stock_out, row.closing_stock) == (6, 4)


def test_customers_cannot_use_stock_counts(client, customer, warehouse, make_product):
    product = make_product()
    count = open_count(client, warehouse)

    responses = [
        client.get("/stock/counts", headers=auth_headers(customer)),
        client.post("/stock/counts", headers=auth_headers(customer), json={}),
        count_line(client, customer, count["id"], product, 1),
        complete(client, customer, count["id"]),
    ]

    assert [r.status_code for r in responses] == [403] * 4


# --- Eşzamanlılık: gerçek commit'lerle ---


@pytest.fixture
def committed_count():
    with ConcurrentSession() as session:
        user = User(
            full_name="Sayım Depo",
            email=unique_email("count"),
            password_hash=hash_password("Test1234"),
            role=UserRole.WAREHOUSE,
        )
        category = Category(name=unique("Sayım Testi"))
        product = Product(
            sku=unique("CNT"), name="Sayım Ürünü", category=category, stock=5, min_stock=0, sale_price=Decimal("1")
        )
        session.add_all([user, category, product])
        session.flush()
        count = StockCount(created_by_id=user.id, lines=[StockCountLine(product_id=product.id, counted_qty=8)])
        session.add(count)
        session.commit()
        ids = (user.id, product.id, category.id, count.id)
    yield ids
    with ConcurrentSession() as session:
        session.execute(delete(AuditLog).where(AuditLog.actor_id == ids[0]))
        session.execute(delete(StockCount).where(StockCount.id == ids[3]))
        session.execute(delete(StockMovement).where(StockMovement.product_id == ids[1]))
        session.execute(delete(Product).where(Product.id == ids[1]))
        session.execute(delete(Category).where(Category.id == ids[2]))
        session.execute(delete(User).where(User.id == ids[0]))
        session.commit()


def test_concurrent_completions_apply_the_difference_once(committed_count):
    user_id, product_id, _, count_id = committed_count
    barrier = threading.Barrier(2, timeout=THREAD_JOIN_TIMEOUT)
    results: list[str] = []

    def finish():
        with ConcurrentSession() as session:
            actor = session.get(User, user_id)
            barrier.wait()
            try:
                StockCountService(session).complete(actor, count_id)
                results.append("ok")
            except ConflictError as exc:
                results.append(exc.code)

    threads = [threading.Thread(target=finish) for _ in range(2)]
    for thread in threads:
        thread.start()
    join_threads(threads)

    assert sorted(results) == ["STOCK_COUNT_CLOSED", "ok"]
    with ConcurrentSession() as session:
        assert session.get(Product, product_id).stock == 8
        movements = session.scalars(select(StockMovement).where(StockMovement.product_id == product_id)).all()
        assert [(m.movement_type, m.previous_stock, m.new_stock) for m in movements] == [
            (StockMovementType.COUNT_IN, 5, 8)
        ]
