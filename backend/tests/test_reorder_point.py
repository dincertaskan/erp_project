"""Dinamik yeniden sipariş noktası (PBI-47)."""

from datetime import datetime, timedelta

import pytest

from app.core.clock import BUSINESS_TZ
from app.core.config import settings
from app.models import Order, OrderItem, OrderStatus, PaymentMethod
from app.services.reorder_point import ReorderPointService, lead_time_demand_quantile
from tests.conftest import auth_headers

NOW = datetime(2026, 11, 30, 15, tzinfo=BUSINESS_TZ)
TODAY = NOW.replace(hour=0)


def days_ago(days: int, hour: int = 12) -> datetime:
    return (TODAY - timedelta(days=days)).replace(hour=hour)


@pytest.fixture
def sell(db, customer):
    counter = {"n": 0}

    def order(product, quantity, created_at, status=OrderStatus.COMPLETED):
        counter["n"] += 1
        o = Order(
            order_code=f"ROP-{counter['n']}",
            customer_id=customer.customer.id,
            status=status,
            payment_method=PaymentMethod.CREDIT_CARD,
            total_amount=product.sale_price * quantity,
            created_at=created_at,
        )
        o.items.append(
            OrderItem(
                product=product,
                quantity=quantity,
                unit_price=product.sale_price,
                line_total=product.sale_price * quantity,
            )
        )
        db.add(o)
        db.flush()

    return order


def recompute(db, **kwargs):
    return ReorderPointService(db).recompute(now=NOW, **{"lead_time": 7, "level": 0.95, "history_days": 70, **kwargs})


# --- Kantil ---


def test_quantile_of_rolling_lead_time_sums():
    # 3 günlük pencereler: 1+0+0, 0+0+5, 0+5+0, 5+0+2 → [1, 5, 5, 7]
    daily = [1, 0, 0, 5, 0, 2]
    assert lead_time_demand_quantile(daily, 3, 0.5) == 5
    assert lead_time_demand_quantile(daily, 3, 0.75) == 5
    assert lead_time_demand_quantile(daily, 3, 0.95) == 7
    assert lead_time_demand_quantile(daily, 3, 0.01) == 1


def test_quantile_of_steady_demand_is_lead_time_demand():
    assert lead_time_demand_quantile([2] * 30, 7, 0.95) == 14


def test_quantile_rejects_short_history_and_bad_lead_time():
    with pytest.raises(ValueError):
        lead_time_demand_quantile([1, 2], 3, 0.9)
    with pytest.raises(ValueError):
        lead_time_demand_quantile([1, 2], 0, 0.9)


@pytest.mark.parametrize("level", [0, 1, -0.1, 1.5])
def test_quantile_rejects_level_outside_unit_interval(level):
    with pytest.raises(ValueError):
        lead_time_demand_quantile([1, 2, 3], 1, level)


# --- Hesaplama ---


def test_recompute_uses_revenue_orders_by_business_day(db, make_product, sell):
    product = make_product(min_stock=50)
    for day in range(1, 71):
        sell(product, 1, days_ago(day))
    # Ciro kuralı dışındaki siparişler ve bugünkü (yarım gün) satış sayılmaz.
    sell(product, 100, days_ago(3), OrderStatus.CANCELLED)
    sell(product, 100, days_ago(3), OrderStatus.PENDING)
    sell(product, 100, NOW)

    summary = recompute(db)

    db.refresh(product)
    assert product.reorder_point == 7
    assert summary.history_start == (TODAY - timedelta(days=70)).date()
    assert summary.history_end == (TODAY - timedelta(days=1)).date()


def test_recompute_takes_the_upper_quantile_of_spiky_demand(db, make_product, sell):
    product = make_product()
    for day in range(1, 71):
        sell(product, 1, days_ago(day))
    sell(product, 30, days_ago(10))  # tek seferlik yığın: onu içeren 7 pencere 7 + 30 = 37 eder

    recompute(db, level=0.5)
    db.refresh(product)
    assert product.reorder_point == 7

    recompute(db, level=0.95)
    db.refresh(product)
    assert product.reorder_point == 37


def test_product_not_sold_in_history_gets_zero_threshold(db, make_product, sell):
    product = make_product(min_stock=5)
    sell(product, 4, days_ago(200))

    summary = recompute(db)

    db.refresh(product)
    assert product.reorder_point == 0
    assert summary.zero_threshold >= 1


def test_history_starts_at_first_sale_and_short_history_keeps_min_stock(db, make_product, sell):
    new = make_product(min_stock=5)
    sell(new, 3, days_ago(10))  # 10 gün < 2 × 7 gün tedarik süresi
    never_sold = make_product(min_stock=5)
    recent = make_product(min_stock=5)
    for day in range(1, 21):  # 20 günlük geçmiş; ilk satıştan önceki 50 gün sıfır sayılmaz
        sell(recent, 2, days_ago(day))

    recompute(db)

    for product in (new, never_sold, recent):
        db.refresh(product)
    assert new.reorder_point is None
    assert never_sold.reorder_point is None
    assert recent.reorder_point == 14


def test_recompute_does_not_bump_product_version(db, make_product, sell):
    # İyimser kilit sürüm numarasına bakar; eşik stoğu değiştirmediği için eşzamanlı stok işlemlerini bozmamalı.
    product = make_product()
    version = product.version
    for day in range(1, 30):
        sell(product, 1, days_ago(day))

    recompute(db)

    db.refresh(product)
    assert product.reorder_point == 7
    assert product.version == version


# --- Kritik stok tanımı ---


@pytest.fixture
def products(db, make_product):
    # min_stock 10 iken: dinamik eşik ürünü kritik olmaktan çıkarır, başka ürünü kritik yapar, hesaplanmamış
    # ürün min_stock'a göre kalır.
    relieved = make_product(sku="ROP-RELIEVED", stock=3, min_stock=10)
    relieved.reorder_point = 2
    alarmed = make_product(sku="ROP-ALARMED", stock=12, min_stock=10)
    alarmed.reorder_point = 20
    unknown = make_product(sku="ROP-UNKNOWN", stock=4, min_stock=10)
    db.flush()
    return relieved, alarmed, unknown


def critical_skus(client, user) -> list[str]:
    body = client.get("/stock/critical", headers=auth_headers(user)).json()
    return [p["sku"] for p in body["items"] if p["sku"].startswith("ROP-")]


def test_static_threshold_ignores_reorder_point(client, warehouse, products, monkeypatch):
    monkeypatch.setattr(settings, "DYNAMIC_REORDER_POINT", False)

    assert sorted(critical_skus(client, warehouse)) == ["ROP-RELIEVED", "ROP-UNKNOWN"]


def test_dynamic_threshold_drives_every_critical_screen(client, admin, products, monkeypatch):
    monkeypatch.setattr(settings, "DYNAMIC_REORDER_POINT", True)
    relieved, alarmed, unknown = products
    headers = auth_headers(admin)

    body = client.get("/stock/critical", headers=headers).json()
    items = {p["sku"]: p for p in body["items"] if p["sku"].startswith("ROP-")}
    # ALARMED: 12/20 = 0,6, UNKNOWN: 4/10 = 0,4 → en kritik önce
    assert list(items) == ["ROP-UNKNOWN", "ROP-ALARMED"]
    assert items["ROP-ALARMED"]["shortage"] == 8
    assert items["ROP-ALARMED"]["critical_threshold"] == 20
    assert items["ROP-UNKNOWN"]["critical_threshold"] == 10

    detail = client.get(f"/products/{relieved.id}", headers=headers).json()
    assert (detail["reorder_point"], detail["critical_threshold"], detail["stock_status"]) == (2, 2, "sufficient")

    filtered = client.get(
        "/products", headers=headers, params={"stock_status": "critical", "search": "ROP-", "page_size": 50}
    ).json()
    assert sorted(p["sku"] for p in filtered["items"]) == ["ROP-ALARMED", "ROP-UNKNOWN"]


def test_threshold_in_stock_movement_result(client, warehouse, products, monkeypatch):
    monkeypatch.setattr(settings, "DYNAMIC_REORDER_POINT", True)
    _, alarmed, _ = products

    response = client.post(
        "/stock/movements",
        headers=auth_headers(warehouse),
        json={"product_id": alarmed.id, "movement_type": "in", "quantity": 8, "description": "Tedarik"},
    )

    assert response.status_code == 201
    assert response.json()["product"]["stock_status"] == "sufficient"  # 20 >= 20


# --- Komut satırı ---


def test_command_line_recomputes_and_reports(db, make_product, sell, monkeypatch, capsys):
    from contextlib import nullcontext

    from app import reorder_points

    product = make_product()
    for day in range(1, 30):
        sell(product, 1, days_ago(day))
    monkeypatch.setattr(reorder_points, "SessionLocal", lambda: nullcontext(db))
    monkeypatch.setattr("sys.argv", ["reorder_points", "--lead-time", "3", "--service-level", "0.9"])

    assert reorder_points.main() == 0

    db.refresh(product)
    assert product.reorder_point == 3
    assert "Eşiği hesaplanan ürün" in capsys.readouterr().out


@pytest.mark.parametrize("args", [["--service-level", "1.5"], ["--lead-time", "0"]])
def test_command_line_rejects_bad_arguments(monkeypatch, args):
    from app import reorder_points

    monkeypatch.setattr("sys.argv", ["reorder_points", *args])
    with pytest.raises(SystemExit):
        reorder_points.main()
