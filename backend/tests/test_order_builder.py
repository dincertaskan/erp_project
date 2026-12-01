from decimal import Decimal

import pytest

from app.core.errors import UnprocessableError
from app.models import OrderStatus, PaymentMethod
from app.services import order_builder, order_service, shop_service
from app.services.order_builder import build_order
from tests.conftest import auth_headers


def test_build_order_sets_lines_total_code_and_first_history(db, admin, customer, make_product):
    pen = make_product(sale_price="12.50")
    book = make_product(sale_price="100.00")

    order = build_order(
        db,
        customer=customer.customer,
        lines=[(pen, 3), (book, 1)],
        payment_method=PaymentMethod.CREDIT_CARD,
        shipping_address="Adres",
        note="",
        created_by_id=admin.id,
        changed_by_id=admin.id,
    )
    db.flush()

    assert order.order_code.startswith("SIP-")
    assert order.status == OrderStatus.PENDING
    assert [(i.product_id, i.quantity, i.unit_price, i.line_total) for i in order.items] == [
        (pen.id, 3, Decimal("12.50"), Decimal("37.50")),
        (book.id, 1, Decimal("100.00"), Decimal("100.00")),
    ]
    assert order.total_amount == Decimal("137.50")
    assert order.note is None
    assert [(h.from_status, h.to_status, h.changed_by_id) for h in order.history] == [
        (None, OrderStatus.PENDING, admin.id)
    ]


def test_build_order_rejects_amounts_beyond_numeric_column(db, customer, make_product):
    big = make_product(sale_price="6000000000.00")

    with pytest.raises(UnprocessableError) as error:
        build_order(
            db,
            customer=customer.customer,
            lines=[(big, 1), (big, 1)],
            payment_method=PaymentMethod.CREDIT_CARD,
            shipping_address=None,
            note=None,
            created_by_id=None,
            changed_by_id=customer.id,
        )
    assert error.value.details == [{"field": "items", "message": "Sipariş toplamı izin verilen üst sınırı aşıyor."}]


@pytest.fixture
def builder_calls(monkeypatch):
    calls = []

    def spy(db, **kwargs):
        calls.append(kwargs)
        return order_builder.build_order(db, **kwargs)

    monkeypatch.setattr(order_service, "build_order", spy)
    monkeypatch.setattr(shop_service, "build_order", spy)
    return calls


def test_panel_and_shop_orders_use_the_same_builder(client, admin, customer, make_product, builder_calls):
    product = make_product(stock=10)

    panel = client.post(
        "/orders",
        headers=auth_headers(admin),
        json={
            "customer_id": customer.customer.id,
            "items": [{"product_id": product.id, "quantity": 2}],
            "payment_method": "bank_transfer",
        },
    )
    shop = client.post(
        "/me/orders",
        headers=auth_headers(customer),
        json={
            "items": [{"product_id": product.id, "quantity": 1, "expected_price": str(product.sale_price)}],
            "payment_method": "credit_card",
            "shipping_address": "Adres",
        },
    )

    assert (panel.status_code, shop.status_code) == (201, 201)
    assert [(c["created_by_id"], c["changed_by_id"]) for c in builder_calls] == [
        (admin.id, admin.id),
        (None, customer.id),
    ]
