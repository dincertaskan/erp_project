"""Haftalık talep tahmini (PBI-45): temel model, haftalık seri, tekrar çalıştırma ve yönetici uçları."""

from contextlib import nullcontext
from datetime import date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from app import forecasts as forecasts_command
from app.core.clock import BUSINESS_TZ
from app.models import Forecast, Order, OrderItem, OrderStatus, PaymentMethod
from app.repositories.forecast_repository import ForecastRepository
from app.services.forecast_service import MODEL_NAME, ForecastService, baseline_quantiles
from tests.conftest import auth_headers, unique

MONDAY = date(2026, 11, 30)


def local(year, month, day, hour=12, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=BUSINESS_TZ)


@pytest.fixture
def add_order(db, customer):
    def factory(created_at: datetime, product, quantity: int, status: OrderStatus = OrderStatus.COMPLETED) -> Order:
        order = Order(
            order_code=unique("FC"),
            customer_id=customer.customer.id,
            status=status,
            payment_method=PaymentMethod.CREDIT_CARD,
            total_amount=Decimal("10") * quantity,
            created_at=created_at,
        )
        order.items.append(
            OrderItem(product=product, quantity=quantity, unit_price=Decimal("10"), line_total=Decimal("10") * quantity)
        )
        db.add(order)
        db.flush()
        return order

    return factory


def forecasts_of(db, category):
    return db.scalars(select(Forecast).where(Forecast.category_id == category.id).order_by(Forecast.horizon)).all()


# --- Temel model ---


def test_constant_demand_has_no_spread():
    assert baseline_quantiles([5] * 12) == (5, 5, 5)


def test_no_sales_forecasts_zero():
    assert baseline_quantiles([0] * 12) == (0, 0, 0)


def test_quantiles_come_from_moving_average_errors():
    # Hatalar: dört kez 0, sonra 4, 3, 2, 1 → %10 kantili 0, %90 kantili 3,3
    assert baseline_quantiles([0] * 8 + [4] * 4) == (4, 4, 7.3)


def test_lower_quantile_is_never_negative():
    q10, q50, q90 = baseline_quantiles([10, 0, 10, 0, 10, 0, 10, 0, 1, 0, 1, 0])
    assert q10 == 0
    assert q10 <= q50 <= q90


# --- Haftalık seri ---


def test_weekly_sales_use_istanbul_weeks_and_revenue_orders(db, add_order, make_product):
    product = make_product()
    add_order(local(2026, 11, 22, 23, 30), product, 1)  # Pazar gecesi: önceki hafta
    add_order(local(2026, 11, 23, 1), product, 2)  # Pazartesi 01:00 (UTC'de hâlâ Pazar)
    add_order(local(2026, 11, 25), product, 100, OrderStatus.PENDING)
    add_order(local(2026, 11, 25), product, 100, OrderStatus.CANCELLED)
    add_order(local(2026, 11, 30, 0, 30), product, 50)  # içinde bulunulan hafta: geçmişe girmez

    sales = ForecastRepository(db).weekly_sales(local(2026, 11, 9, 0), local(2026, 11, 30, 0))

    assert {week: qty for (category_id, week), qty in sales.items() if category_id == product.category_id} == {
        date(2026, 11, 16): 1,
        date(2026, 11, 23): 2,
    }


# --- Üretim ---


def test_generate_writes_each_active_category_from_this_week(db, add_order, make_category, make_product):
    product = make_product()
    for day in (2, 9, 16, 23):
        add_order(local(2026, 11, day), product, 4)
    quiet = make_category()
    passive = make_category(is_active=False)

    result = ForecastService(db).generate(weeks_ahead=3, today=date(2026, 12, 3))

    assert result.week == MONDAY
    assert result.weeks_ahead == 3
    assert result.rows == 3 * result.categories
    rows = forecasts_of(db, product.category)
    assert [(r.forecast_week, r.horizon) for r in rows] == [
        (date(2026, 11, 30), 1),
        (date(2026, 12, 7), 2),
        (date(2026, 12, 14), 3),
    ]
    assert all((r.q10, r.q50, r.q90, r.model_name) == (4, 4, 7.3, MODEL_NAME) for r in rows)
    assert [(r.q10, r.q50, r.q90) for r in forecasts_of(db, quiet)] == [(0, 0, 0)] * 3
    assert forecasts_of(db, passive) == []


def test_running_twice_overwrites_instead_of_duplicating(db, add_order, make_product):
    product = make_product()
    service = ForecastService(db)
    service.generate(weeks_ahead=2, today=MONDAY)
    first = forecasts_of(db, product.category)
    assert [r.q50 for r in first] == [0, 0]

    add_order(local(2026, 11, 24), product, 8)
    service.generate(weeks_ahead=2, today=MONDAY)

    db.expire_all()
    second = forecasts_of(db, product.category)
    assert [r.id for r in second] == [r.id for r in first]
    assert [r.q50 for r in second] == [2, 2]


def test_forecasts_are_deleted_with_their_category(db, make_category):
    category = make_category()
    ForecastService(db).generate(weeks_ahead=1, today=MONDAY)
    assert len(forecasts_of(db, category)) == 1

    db.delete(category)
    db.flush()
    db.expire_all()

    assert forecasts_of(db, category) == []


# --- API ---


def test_admin_lists_forecasts_with_filters_and_paging(client, db, admin, make_category):
    category = make_category("Tahmin Kategorisi")
    service = ForecastService(db)
    service.generate(weeks_ahead=2, today=MONDAY)
    service.generate(weeks_ahead=2, today=date(2026, 12, 7))

    response = client.get(
        "/forecasts", params={"category_id": category.id, "page_size": 2}, headers=auth_headers(admin)
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 4
    assert [(i["forecast_week"], i["horizon"]) for i in body["items"]] == [("2026-12-14", 2), ("2026-12-07", 1)]
    assert body["items"][0]["category_name"] == "Tahmin Kategorisi"

    response = client.get(
        "/forecasts",
        params={"category_id": category.id, "from": "2026-12-07", "to": "2026-12-07"},
        headers=auth_headers(admin),
    )
    assert [(i["forecast_week"], i["horizon"]) for i in response.json()["items"]] == [
        ("2026-12-07", 1),
        ("2026-12-07", 2),
    ]


def test_admin_runs_forecasts(client, db, admin, make_category):
    category = make_category()

    response = client.post("/forecasts/run", params={"weeks_ahead": 2}, headers=auth_headers(admin))

    assert response.status_code == 200
    body = response.json()
    assert body["model_name"] == MODEL_NAME
    assert body["weeks_ahead"] == 2
    assert len(forecasts_of(db, category)) == 2


@pytest.mark.parametrize("weeks_ahead", [0, 13])
def test_run_rejects_out_of_range_weeks(client, admin, weeks_ahead):
    response = client.post("/forecasts/run", params={"weeks_ahead": weeks_ahead}, headers=auth_headers(admin))
    assert response.status_code == 422


def test_forecasts_are_admin_only(client, warehouse, customer):
    for user in (warehouse, customer):
        assert client.get("/forecasts", headers=auth_headers(user)).status_code == 403
        assert client.post("/forecasts/run", headers=auth_headers(user)).status_code == 403
    assert client.get("/forecasts").status_code == 401


# --- Komut ---


def test_command_generates_forecasts(db, make_category, monkeypatch, capsys):
    category = make_category()
    monkeypatch.setattr(forecasts_command, "SessionLocal", lambda: nullcontext(db))
    monkeypatch.setattr("sys.argv", ["app.forecasts", "--weeks-ahead", "2", "--as-of", "2026-12-02"])

    assert forecasts_command.main() == 0

    assert [r.forecast_week for r in forecasts_of(db, category)] == [date(2026, 11, 30), date(2026, 12, 7)]
    assert "2026-11-30" in capsys.readouterr().out


def test_command_rejects_out_of_range_weeks(monkeypatch):
    monkeypatch.setattr("sys.argv", ["app.forecasts", "--weeks-ahead", "0"])
    with pytest.raises(SystemExit):
        forecasts_command.main()
