import csv
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.core import clock
from app.models import (
    Category,
    Customer,
    Order,
    OrderStatus,
    PaymentMethod,
    Product,
    RecordSource,
    StockMovement,
    StockMovementType,
    UserRole,
)
from app.olist.importer import (
    OLIST_TZ,
    OlistError,
    OlistImporter,
    Summary,
    _timestamp,
    initial_stocks,
    settle_future_events,
)
from app.schemas.dashboard import Granularity
from app.services import customer_stats
from app.services.dashboard_service import DashboardService

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=clock.BUSINESS_TZ)


@pytest.fixture(autouse=True)
def stock_owner(make_user):
    # Başlangıç stoğu hareketleri bir yönetici adına yazılır.
    return make_user(UserRole.ADMIN)


def write(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


@pytest.fixture
def olist_dir(tmp_path):
    write(
        tmp_path / "olist_orders_dataset.csv",
        [
            "order_id",
            "customer_id",
            "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
        [
            [
                "o1",
                "c1",
                "delivered",
                "2017-01-05 10:00:00",
                "2017-01-05 11:00:00",
                "2017-01-06 09:00:00",
                "2017-01-09 15:00:00",
                "",
            ],
            ["o2", "c2", "canceled", "2017-02-01 08:00:00", "", "", "", ""],
            ["o3", "c3", "shipped", "2017-03-01 23:30:00", "2017-03-02 08:00:00", "2017-03-03 08:00:00", "", ""],
            ["o4", "c1", "unavailable", "2017-03-10 10:00:00", "", "", "", ""],  # kalemsiz
        ],
    )
    write(
        tmp_path / "olist_order_items_dataset.csv",
        ["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date", "price", "freight_value"],
        [
            ["o1", "1", "p-aaaaaaaaaaaaaaaa", "s", "", "10.00", "5"],
            ["o1", "2", "p-aaaaaaaaaaaaaaaa", "s", "", "10.00", "5"],
            ["o1", "3", "p-bbbbbbbbbbbbbbbb", "s", "", "99.90", "5"],
            ["o2", "1", "p-bbbbbbbbbbbbbbbb", "s", "", "89.90", "5"],
            ["o3", "1", "p-aaaaaaaaaaaaaaaa", "s", "", "12.00", "5"],
        ],
    )
    write(
        tmp_path / "olist_products_dataset.csv",
        ["product_id", "product_category_name"],
        [["p-aaaaaaaaaaaaaaaa", "papelaria"], ["p-bbbbbbbbbbbbbbbb", "categoria_nova"]],
    )
    write(
        tmp_path / "olist_customers_dataset.csv",
        ["customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"],
        [
            ["c1", "u1", "01000", "sao paulo", "SP"],
            ["c2", "u2", "20000", "rio de janeiro", "RJ"],
            ["c3", "u1", "01000", "sao paulo", "SP"],  # aynı kişi, farklı sipariş müşteri kimliği
        ],
    )
    write(
        tmp_path / "product_category_name_translation.csv",
        ["product_category_name", "product_category_name_english"],
        [["papelaria", "stationery"], ["categoria_nova", "new_category"]],
    )
    write(
        tmp_path / "olist_order_payments_dataset.csv",
        ["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"],
        [["o1", "1", "boleto", "1", "119.90"], ["o3", "1", "credit_card", "1", "12.00"]],
    )
    return tmp_path


def load(db, path, **kwargs) -> Summary:
    return OlistImporter(db, path, log=lambda _: None).load(**kwargs)


def olist_orders(db):
    return {o.external_id: o for o in db.scalars(select(Order).where(Order.source == RecordSource.OLIST))}


def test_import_maps_orders_products_customers_and_categories(db, olist_dir):
    summary = load(db, olist_dir)

    assert (summary.orders, summary.order_items, summary.products, summary.customers) == (3, 4, 2, 2)
    assert summary.skipped_orders == 1
    orders = olist_orders(db)
    first = orders["o1"]
    assert first.order_code == "OL-o1"
    assert first.status == OrderStatus.COMPLETED
    assert first.total_amount == Decimal("119.90")
    assert first.payment_method == PaymentMethod.BANK_TRANSFER
    assert first.created_at.isoformat().startswith("2017-01-05T12:00:00")  # São Paulo 10:00 = UTC 12:00
    assert first.completed_at is not None
    assert first.created_by_id is None
    items = {i.product.external_id: i for i in first.items}
    assert (items["p-aaaaaaaaaaaaaaaa"].quantity, items["p-aaaaaaaaaaaaaaaa"].line_total) == (2, Decimal("20.00"))
    assert orders["o2"].status == OrderStatus.CANCELLED
    assert orders["o2"].cancelled_at == orders["o2"].created_at
    assert orders["o1"].cancelled_at is None
    assert orders["o3"].cancelled_at is None
    assert orders["o3"].status == OrderStatus.SHIPPED
    assert orders["o3"].completed_at is None

    # Aynı customer_unique_id tek müşteri olur.
    assert orders["o1"].customer_id == orders["o3"].customer_id
    customer = db.get(Customer, orders["o1"].customer_id)
    assert customer.email.endswith("@example.com")
    assert customer.city == "Sao Paulo / SP"
    assert customer.user_id is None

    paper = db.scalar(select(Product).where(Product.external_id == "p-aaaaaaaaaaaaaaaa"))
    assert paper.sku == "OL-P-AAAAAAAAAA"
    assert paper.category.name == "Kırtasiye"
    assert paper.sale_price == Decimal("10.00")  # 10, 10, 12 → medyan 10
    assert paper.cost_price == Decimal("6.00")
    assert paper.min_stock >= 2
    unknown = db.scalar(select(Product).where(Product.external_id == "p-bbbbbbbbbbbbbbbb"))
    assert unknown.category.name == "New Category"

    # Karar 14: Olist siparişleri için stok hareketi üretilmez; yalnızca başlangıç stoğu girişleri vardır.
    movements = db.scalars(select(StockMovement)).all()
    assert len(movements) == 2
    assert all(m.movement_type == StockMovementType.IN and m.order_id is None for m in movements)
    assert {m.description for m in movements} == {"Başlangıç stoğu"}


def test_existing_category_is_reused(db, olist_dir, make_category):
    stationery = make_category("Kırtasiye")

    summary = load(db, olist_dir)

    paper = db.scalar(select(Product).where(Product.external_id == "p-aaaaaaaaaaaaaaaa"))
    assert paper.category_id == stationery.id
    assert summary.categories == 1


def test_sample_loads_the_oldest_orders(db, olist_dir):
    summary = load(db, olist_dir, sample=1)

    assert summary.orders == 1
    assert list(olist_orders(db)) == ["o1"]


def test_scale_copies_orders_into_the_past(db, olist_dir):
    load(db, olist_dir, scale=2)

    orders = olist_orders(db)
    assert set(orders) == {"o1", "o2", "o3", "o1-S1", "o2-S1", "o3-S1"}
    assert orders["o1-S1"].created_at < orders["o1"].created_at
    assert orders["o1-S1"].order_code == "OL-o1-S1"


def test_initial_stock_goes_through_stock_ledger(db, olist_dir, stock_owner):
    summary = load(db, olist_dir)

    assert summary.initial_stock_movements == 2
    for product in db.scalars(select(Product).where(Product.source == RecordSource.OLIST)):
        movement = db.scalar(select(StockMovement).where(StockMovement.product_id == product.id))
        assert (movement.previous_stock, movement.new_stock, movement.quantity) == (0, product.stock, product.stock)
        assert movement.user_id == stock_owner.id
        assert product.stock >= product.min_stock  # kritik değil
        assert product.version == 2  # stok defteri sürümü artırır


def test_initial_stock_rule_uses_last_eight_weeks_of_sales():
    latest = datetime(2018, 8, 31, 12, 0, tzinfo=OLIST_TZ)
    stamp = lambda days: (latest - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")  # noqa: E731
    orders = [
        {"order_id": "old", "order_status": "delivered", "order_purchase_timestamp": stamp(60)},
        {"order_id": "new", "order_status": "delivered", "order_purchase_timestamp": stamp(10)},
        {"order_id": "cancelled", "order_status": "canceled", "order_purchase_timestamp": stamp(5)},
    ]
    lines = {
        "old": {"slow": [Decimal("1")] * 40},
        "new": {"fast": [Decimal("1")] * 10},
        "cancelled": {"fast": [Decimal("1")] * 50},
    }

    stocks = initial_stocks(orders, lines, latest)

    # 10 adet / 8 hafta × 4 hafta = 5; son 8 haftada satışı olmayan ürün en az 2 ile başlar.
    assert stocks == {"fast": 5, "slow": 2}


def test_shift_to_today_moves_latest_order_to_now_and_keeps_gaps(db, olist_dir):
    original = {
        "o1": _timestamp("2017-01-05 10:00:00"),
        "o2": _timestamp("2017-02-01 08:00:00"),
        "o3": _timestamp("2017-03-01 23:30:00"),
    }

    summary = load(db, olist_dir, shift_to_today=True, now=NOW)

    orders = olist_orders(db)
    assert orders["o3"].created_at == NOW
    assert summary.shift == orders["o3"].created_at - original["o3"]
    for key, created_at in original.items():
        assert orders[key].created_at - created_at == summary.shift
    assert orders["o1"].completed_at - orders["o1"].created_at == timedelta(days=4, hours=5)
    assert orders["o1"].status == OrderStatus.COMPLETED
    # o3'ün onay ve kargo zamanları aktarım anından sonraya düşer: henüz gerçekleşmemiş sayılır.
    assert orders["o3"].status == OrderStatus.PENDING
    assert (orders["o3"].approved_at, orders["o3"].shipped_at) == (None, None)
    assert orders["o2"].status == OrderStatus.CANCELLED
    assert orders["o2"].cancelled_at == original["o2"].astimezone(UTC) + summary.shift
    assert orders["o2"].cancelled_at <= NOW
    assert orders["o3"].cancelled_at is None


def test_shift_to_today_fills_dashboard_and_keeps_critical_count_low(db, olist_dir):
    load(db, olist_dir, shift_to_today=True, now=NOW)

    dashboard = DashboardService(db, now=NOW)
    trend = dashboard.sales_trend(Granularity.MONTH)
    o1 = olist_orders(db)["o1"]
    month = o1.created_at.astimezone(clock.BUSINESS_TZ).date().replace(day=1)
    assert {point.date: point.amount for point in trend}[month] == Decimal("119.90")
    assert dashboard.summary().critical_stock_count == 0


def test_shift_applies_to_scaled_copies(db, olist_dir):
    load(db, olist_dir, shift_to_today=True, scale=2, now=NOW)

    orders = olist_orders(db)
    assert orders["o3"].created_at == NOW
    assert orders["o1-S1"].created_at < orders["o1"].created_at < NOW
    assert orders["o2"].cancelled_at == orders["o2"].created_at
    assert orders["o2-S1"].cancelled_at == orders["o2-S1"].created_at


def test_future_events_roll_status_back():
    later = NOW + timedelta(hours=1)
    times = {"approved_at": NOW - timedelta(days=2), "shipped_at": NOW - timedelta(days=1), "completed_at": later}

    assert settle_future_events(OrderStatus.COMPLETED, times, NOW) == OrderStatus.SHIPPED
    assert times["completed_at"] is None
    times = {"approved_at": later, "shipped_at": later, "completed_at": None}
    assert settle_future_events(OrderStatus.SHIPPED, times, NOW) == OrderStatus.PENDING
    times = {"approved_at": later, "shipped_at": None, "completed_at": None}
    assert settle_future_events(OrderStatus.CANCELLED, times, NOW) == OrderStatus.CANCELLED


def test_import_requires_an_admin_for_initial_stock(db, olist_dir, stock_owner):
    stock_owner.is_active = False
    db.flush()

    with pytest.raises(OlistError, match="yönetici"):
        load(db, olist_dir)
    assert db.scalar(select(func.count()).select_from(Product)) == 0


def test_reset_removes_olist_records_and_empty_categories(db, olist_dir):
    importer = OlistImporter(db, olist_dir, log=lambda _: None)
    importer.load()
    assert importer.already_loaded()

    summary = Summary()
    importer.reset(summary)

    assert not importer.already_loaded()
    assert summary.deleted["orders"] == 3
    assert summary.deleted["stock_movements"] == 2
    assert db.scalar(select(func.count()).where(Product.source == RecordSource.OLIST)) == 0
    assert db.scalar(select(Category).where(Category.name == "Kırtasiye")) is None
    importer.load()
    assert len(olist_orders(db)) == 3
    orders = olist_orders(db)
    assert orders["o2"].status == OrderStatus.CANCELLED
    assert orders["o2"].cancelled_at == orders["o2"].created_at


def test_missing_files_are_reported(db, tmp_path):
    with pytest.raises(OlistError, match="olist_orders_dataset.csv"):
        OlistImporter(db, tmp_path).check_files()


def test_cancelled_order_uses_latest_known_date(db, olist_dir):
    path = olist_dir / "olist_orders_dataset.csv"

    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames
        rows = list(reader)

    for row in rows:
        if row["order_id"] == "o2":
            row["order_approved_at"] = "2017-02-01 10:00:00"
            row["order_delivered_carrier_date"] = "2017-02-02 09:00:00"

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    load(db, olist_dir)

    order = olist_orders(db)["o2"]
    assert order.status == OrderStatus.CANCELLED
    assert order.cancelled_at == _timestamp("2017-02-02 09:00:00")


def test_cancelled_order_ignores_future_event_dates(db, olist_dir):
    path = olist_dir / "olist_orders_dataset.csv"

    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames
        rows = list(reader)

    for row in rows:
        if row["order_id"] == "o2":
            row["order_approved_at"] = "2017-04-01 10:00:00"

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    load(db, olist_dir, shift_to_today=True, now=NOW)

    order = olist_orders(db)["o2"]
    assert order.status == OrderStatus.CANCELLED
    assert order.approved_at is None
    assert order.cancelled_at == order.created_at
    assert order.cancelled_at <= NOW


def customer_stat_columns(db) -> dict:
    db.expire_all()
    return {
        c.external_id: (c.order_count, c.revenue_order_count, c.total_spent, c.last_order_at)
        for c in db.scalars(select(Customer).where(Customer.source == RecordSource.OLIST))
    }


def test_import_fills_customer_stats_with_the_app_rule(db, olist_dir):
    importer = OlistImporter(db, olist_dir, log=lambda _: None)
    importer.load()
    imported = customer_stat_columns(db)
    orders = olist_orders(db)

    # u1: o1 (tamamlandı) ve o3 (kargolandı) ciroya girer; u2: yalnızca iptal edilen o2.
    assert imported["u1"][:3] == (2, 2, orders["o1"].total_amount + orders["o3"].total_amount)
    assert imported["u1"][3] == max(orders["o1"].created_at, orders["o3"].created_at)
    assert imported["u2"] == (1, 0, Decimal("0.00"), orders["o2"].created_at)
    for customer_id in db.scalars(select(Customer.id).where(Customer.source == RecordSource.OLIST)).all():
        customer_stats.refresh(db, customer_id)
    assert customer_stat_columns(db) == imported

    importer.reset(Summary())
    importer.load()
    assert customer_stat_columns(db) == imported
