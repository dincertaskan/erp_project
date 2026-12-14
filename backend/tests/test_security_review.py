"""Dönem sonu güvenlik kontrolünde (docs/guvenlik-kontrolu.md) bulunan açıkların testleri."""

from datetime import date

from app.models import StockRecommendation, Supplier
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
