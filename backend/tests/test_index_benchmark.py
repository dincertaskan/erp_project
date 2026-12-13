from decimal import Decimal

from sqlalchemy import select

from app.benchmarks.indexes import (
    ENDPOINTS,
    QUERIES,
    capture,
    endpoint_request,
    explain,
    explain_captured,
    load_indexes,
    parameters,
    write_sql,
)
from app.models import Customer, Order, OrderItem, OrderStatus, PaymentMethod


def test_index_list_comes_from_the_migration():
    names = {name for name, _, _ in load_indexes()}

    assert "ix_orders_created_at" in names
    assert len(names) == 9


def test_every_benchmark_query_runs(db, customer, make_product):
    conn = db.connection()
    params = parameters(conn)

    for name, sql in QUERIES.items():
        execution, planning, _, _ = explain(conn, sql, params)
        assert execution >= 0 and planning >= 0, name


def test_endpoint_queries_are_captured_from_services_and_explained(db, customer, make_product, tmp_path):
    card = db.scalar(select(Customer).where(Customer.user_id == customer.id))
    order = Order(
        order_code="T-BENCH-1",
        customer_id=card.id,
        status=OrderStatus.SHIPPED,
        total_amount=Decimal("100.00"),
        payment_method=PaymentMethod.CREDIT_CARD,
    )
    order.items.append(
        OrderItem(product=make_product(), quantity=1, unit_price=Decimal("100.00"), line_total=Decimal("100.00"))
    )
    db.add(order)
    db.flush()
    conn = db.connection()
    params = parameters(conn)

    captured = capture(db, params)

    assert {item.endpoint for item in captured} == set(ENDPOINTS)
    # Sipariş listesi: toplam sayı, sayfa ve durum sekmesi sayıları
    assert len([item for item in captured if item.endpoint == "siparis_listesi"]) == 3
    for item in captured:
        assert item.sql.lstrip().upper().startswith(("SELECT", "WITH"))
        execution, planning, _, _ = explain_captured(conn, item)
        assert execution >= 0 and planning >= 0, item.endpoint

    out = tmp_path / "sorgular.sql"
    write_sql(conn, captured, params, out)
    text = out.read_text(encoding="utf-8")
    assert "-- ===== siparis_listesi: GET /orders?page_size=20" in text
    assert "%(" not in text  # parametreler yerine konmuş
    assert endpoint_request("musteri_siparisleri", params) == f"GET /customers/{card.id}/orders?page_size=20"
    assert "+" not in endpoint_request("siparis_listesi_tarih", params)  # saat dilimi URL kodlu
