from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import CheckConstraint
from sqlalchemy.exc import IntegrityError

from app.models import Category, Product, StockRecommendation


@pytest.fixture
def category(db):
    category = Category(name="Test Kategori")
    db.add(category)
    db.flush()
    return category


def make_product(category, **overrides):
    data = {"sku": "TST-0001", "name": "Test Ürün", "category": category, "sale_price": Decimal("10.00")}
    return Product(**(data | overrides))


def test_stock_cannot_be_negative(db, category):
    db.add(make_product(category, stock=-1))

    with pytest.raises(IntegrityError, match="ck_products_stock_non_negative"):
        db.flush()


def test_sale_price_cannot_be_negative(db, category):
    db.add(make_product(category, sale_price=Decimal("-1.00")))

    with pytest.raises(IntegrityError, match="ck_products_sale_price_non_negative"):
        db.flush()


def test_sku_is_unique(db, category):
    db.add(make_product(category))
    db.flush()
    db.add(make_product(category, name="Başka Ürün"))

    with pytest.raises(IntegrityError, match="uq_products_sku"):
        db.flush()


def test_recommendation_model_matches_migration():
    table = StockRecommendation.__table__

    checks = {c.name: str(c.sqltext) for c in table.constraints if isinstance(c, CheckConstraint)}
    assert checks == {"ck_stock_recommendations_rec_qty_nonneg": "recommended_quantity >= 0"}
    assert table.c.status.server_default.arg == "pending"


def test_recommendation_quantity_cannot_be_negative(db, category):
    product = make_product(category)
    db.add(product)
    db.flush()
    db.add(
        StockRecommendation(
            product_id=product.id, forecast_week=date(2026, 12, 14), recommended_quantity=-1, reason="Test"
        )
    )

    with pytest.raises(IntegrityError, match="ck_stock_recommendations_rec_qty_nonneg"):
        db.flush()
