"""Dönem sonu güvenlik kontrolünde (docs/guvenlik-kontrolu.md) bulunan açıkların testleri."""

from datetime import date

from sqlalchemy import select

from app.models import AuditEvent, AuditLog, StockRecommendation, Supplier
from app.schemas.purchasing import MAX_ORDER_QTY
from tests.conftest import auth_headers, unique

# --- A04: öneri düzeltme miktarı sınırsızdı; çok büyük miktar 500 ile sonuçlanıyordu ---


def test_adjusted_recommendation_quantity_is_bounded(client, db, admin, make_product):
    product = make_product(stock=1, min_stock=10)
    product.supplier = Supplier(name=unique("Tedarikçi"), is_active=True)
    recommendation = StockRecommendation(
        product=product, forecast_week=date(2026, 12, 14), recommended_quantity=5, reason="test"
    )
    db.add(recommendation)
    db.flush()

    response = client.post(
        f"/stock/recommendations/{recommendation.id}/decide",
        headers=auth_headers(admin),
        json={"action": "adjust", "quantity": MAX_ORDER_QTY + 1},
    )

    assert response.status_code == 422
    db.refresh(recommendation)
    assert recommendation.status == "pending"


# --- A09: durum değiştiren işlemler denetim günlüğüne yazılır ---


def _logs(db, event):
    return db.scalars(select(AuditLog).where(AuditLog.event_type == event)).all()


def test_purchase_order_draft_edit_is_audited(client, db, admin, make_product):
    first, second = make_product(cost_price="10.00"), make_product(cost_price="20.00")
    supplier = Supplier(name=unique("Tedarikçi"), is_active=True)
    db.add(supplier)
    db.flush()
    headers = auth_headers(admin)
    order = client.post(
        "/purchase-orders",
        headers=headers,
        json={"supplier_id": supplier.id, "lines": [{"product_id": first.id, "quantity": 2}]},
    ).json()

    response = client.put(
        f"/purchase-orders/{order['id']}",
        headers=headers,
        json={
            "supplier_id": supplier.id,
            "lines": [{"product_id": first.id, "quantity": 3}, {"product_id": second.id, "quantity": 1}],
        },
    )

    assert response.status_code == 200
    (log,) = _logs(db, AuditEvent.PURCHASE_ORDER_UPDATED)
    assert (log.actor_id, log.entity_type, log.entity_id, log.entity_label) == (
        admin.id,
        "purchase_order",
        order["id"],
        order["code"],
    )
    assert log.old_value == {
        "supplier": supplier.name,
        "expected_date": None,
        "line_count": 1,
        "total_cost": "20.00",
    }
    assert log.new_value == {
        "supplier": supplier.name,
        "expected_date": None,
        "line_count": 2,
        "total_cost": "50.00",
    }


def test_stock_count_cancellation_is_audited(client, db, warehouse, make_product):
    headers = auth_headers(warehouse)
    count = client.post("/stock/counts", headers=headers, json={}).json()
    client.put(
        f"/stock/counts/{count['id']}/lines", headers=headers, json={"product_id": make_product().id, "counted_qty": 3}
    )

    response = client.post(f"/stock/counts/{count['id']}/cancel", headers=headers)

    assert response.status_code == 200
    (log,) = _logs(db, AuditEvent.STOCK_COUNT_CANCELLED)
    assert (log.actor_id, log.entity_type, log.entity_id) == (warehouse.id, "stock_count", count["id"])
    assert log.entity_label == f"Sayım #{count['id']}"
    assert log.new_value == {"line_count": 1}
