from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.core import clock
from app.models import (
    AuditEvent,
    AuditLog,
    Notification,
    NotificationType,
    Product,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderStatus,
    RecommendationStatus,
    RecordSource,
    StockCount,
    StockCountStatus,
    StockMovement,
    StockMovementType,
    StockRecommendation,
    Supplier,
    User,
    UserRole,
)
from app.models.enums import OrderStatus, PaymentMethod
from app.models.order import Order, OrderItem
from app.schemas.purchasing import DraftItem
from app.seed import PRODUCTS, SAMPLE_ORDER_MARKER, seed
from app.seed_modules import (
    DEMO_MARKER,
    OLIST_PER_CATEGORY,
    OLIST_THRESHOLD_DIVISOR,
    PURCHASE_ORDERS,
    STOCK_COUNTS,
    SUPPLIERS,
    calibrate_olist_thresholds,
)
from app.services.purchase_order_service import PurchaseOrderService
from app.services.stock_ledger import InsufficientStockError
from tests.conftest import unique

PASSWORD = "Demo1234"
MODELS = (
    Supplier,
    PurchaseOrder,
    PurchaseOrderLine,
    StockCount,
    StockRecommendation,
    StockMovement,
    Notification,
    AuditLog,
)


def seed_all(db):
    return seed(db, PASSWORD, with_orders=True, with_modules=True)


def table_counts(db):
    return {model.__name__: db.scalar(select(func.count()).select_from(model)) for model in MODELS}


def admin_of(db):
    return db.scalar(select(User).where(User.email == "yonetici@example.com"))


def test_seed_modules_creates_data_per_module_and_is_idempotent(db):
    first = seed_all(db)
    counts = table_counts(db)

    assert first["suppliers_created"] == len(SUPPLIERS) == counts["Supplier"]
    # Bir taslak, onaylanan öneriden (satın alma taslağı akışı) oluşur.
    assert first["purchase_orders_created"] == len(PURCHASE_ORDERS) + 1 == counts["PurchaseOrder"]
    assert first["stock_counts_created"] == len(STOCK_COUNTS) == counts["StockCount"]
    assert first["recommendations_created"] >= 2
    assert first["products_assigned"] >= len(PRODUCTS)
    assert first["late_purchase_notifications"] > 0
    assert first["audit_actions"] == 4

    second = seed_all(db)

    assert table_counts(db) == counts
    assert second["orders_created"] == 0
    assert all(value == 0 for key, value in second.items() if key != "orders_created")


def test_seed_modules_covers_every_purchase_order_status(db):
    seed_all(db)

    orders = db.scalars(select(PurchaseOrder)).all()
    assert {o.status for o in orders} == set(PurchaseOrderStatus)
    assert all(o.note.startswith(DEMO_MARKER) for o in orders)
    now = clock.now()
    for order in orders:
        assert now - timedelta(days=43) <= order.created_at <= now
        assert [h.changed_at for h in order.history] == sorted(h.changed_at for h in order.history)
        if order.status != PurchaseOrderStatus.DRAFT and order.sent_at is not None:
            assert order.order_date == order.sent_at.astimezone(clock.BUSINESS_TZ).date()
    late = [o for o in orders if o.expected_date and o.expected_date < now.date()]
    assert {o.status for o in late if o.status != PurchaseOrderStatus.RECEIVED} >= {
        PurchaseOrderStatus.ORDERED,
        PurchaseOrderStatus.PARTIALLY_RECEIVED,
    }
    inactive = db.scalars(select(Supplier).where(Supplier.is_active.is_(False))).all()
    assert len(inactive) == 2


def test_seed_modules_receipts_create_purchase_movements(db):
    seed_all(db)

    for order in db.scalars(select(PurchaseOrder)):
        movements = db.scalars(select(StockMovement).where(StockMovement.purchase_order_id == order.id)).all()
        assert all(m.movement_type == StockMovementType.PURCHASE_IN for m in movements)
        assert sum(m.quantity for m in movements) == sum(line.received_qty for line in order.lines)
        if order.status in (PurchaseOrderStatus.RECEIVED, PurchaseOrderStatus.PARTIALLY_RECEIVED):
            assert movements
            assert all(m.description == f"Satın alma siparişi {order.code}" for m in movements)
        else:
            assert movements == []


def test_seed_modules_stock_counts_have_surplus_and_shortage(db):
    seed_all(db)

    completed = db.scalar(select(StockCount).where(StockCount.status == StockCountStatus.COMPLETED))
    differences = [line.difference for line in completed.lines]
    assert any(d > 0 for d in differences) and any(d < 0 for d in differences)
    for line in completed.lines:
        assert (line.movement is not None) == (line.difference != 0)
    draft = db.scalar(select(StockCount).where(StockCount.status == StockCountStatus.DRAFT))
    assert draft.lines and draft.completed_at is None


def test_seed_modules_recommendations_and_notifications(db):
    seed_all(db)

    statuses = list(db.scalars(select(StockRecommendation.status)))
    assert statuses.count(RecommendationStatus.PENDING.value) >= 1
    assert RecommendationStatus.APPROVED.value in statuses
    types = set(db.scalars(select(Notification.type)))
    assert types == {
        NotificationType.CRITICAL_STOCK,
        NotificationType.PURCHASE_ORDER_LATE,
        NotificationType.RECOMMENDATION_PENDING,
    }
    assert db.scalar(select(func.max(Notification.created_at))) <= clock.now()


def test_seed_modules_writes_audit_entries_through_services(db):
    seed_all(db)

    events = set(db.scalars(select(AuditLog.event_type)))
    assert events >= {
        AuditEvent.SUPPLIER_CREATED,
        AuditEvent.SUPPLIER_UPDATED,
        AuditEvent.PURCHASE_ORDER_CREATED,
        AuditEvent.PURCHASE_ORDER_UPDATED,
        AuditEvent.PURCHASE_ORDER_SENT,
        AuditEvent.PURCHASE_ORDER_RECEIVED,
        AuditEvent.PURCHASE_ORDER_CANCELLED,
        AuditEvent.STOCK_COUNT_COMPLETED,
        AuditEvent.RECOMMENDATIONS_GENERATED,
        AuditEvent.RECOMMENDATION_DECIDED,
        AuditEvent.PRODUCT_PRICE_CHANGED,
        AuditEvent.ROLE_CHANGED,
        AuditEvent.LOGIN_FAILED,
    }
    oldest = db.scalar(select(func.min(AuditLog.created_at)))
    assert oldest < clock.now() - timedelta(days=40)
    # Geçici yetki geri alındı: depo hesabı yine depo rolünde.
    warehouse = db.scalar(select(User).where(User.email == "depo@example.com"))
    assert warehouse.role == UserRole.WAREHOUSE


def test_seed_modules_enables_purchase_drafts_from_critical_stock(db):
    seed_all(db)

    products = db.scalars(select(Product).where(Product.sku.in_([p[0] for p in PRODUCTS]))).all()
    assert all(p.supplier is not None and p.supplier.is_active for p in products)
    mouse = next(p for p in products if p.sku == "ELK-0001")
    assert mouse.stock < mouse.min_stock

    result = PurchaseOrderService(db).create_drafts(admin_of(db), [DraftItem(product_id=mouse.id, quantity=10)])

    assert len(result.orders) == 1 and result.skipped == []
    assert result.orders[0].supplier.id == mouse.supplier_id


@pytest.fixture
def sell(db, customer):
    def order(product, quantity, status=OrderStatus.COMPLETED):
        total = product.sale_price * quantity
        o = Order(
            order_code=unique("SEEDSALE"),
            customer_id=customer.customer.id,
            status=status,
            payment_method=PaymentMethod.CREDIT_CARD,
            total_amount=total,
        )
        o.items.append(OrderItem(product=product, quantity=quantity, unit_price=product.sale_price, line_total=total))
        db.add(o)
        db.flush()
        return o

    return order


def test_seed_modules_assigns_suppliers_to_olist_products_per_category(db, make_category, make_product, sell):
    first, second = make_category(), make_category()
    plenty = [make_product(first, stock=50, min_stock=5) for _ in range(OLIST_PER_CATEGORY)]
    critical = [make_product(first, stock=1, min_stock=5) for _ in range(2)]
    few = [make_product(second, stock=50, min_stock=5) for _ in range(2)]
    for product in [*plenty, *critical, *few]:
        product.source = RecordSource.OLIST
    for product in critical:
        sell(product, 5 * OLIST_THRESHOLD_DIVISOR)
    db.flush()

    seed_all(db)
    assigned = {p.id: p.supplier_id for p in db.scalars(select(Product).where(Product.source == RecordSource.OLIST))}

    in_first = [pid for pid in (p.id for p in [*plenty, *critical]) if assigned[pid] is not None]
    assert len(in_first) == OLIST_PER_CATEGORY
    assert all(assigned[p.id] is not None for p in critical)
    assert all(assigned[p.id] is not None for p in few)
    assert assigned[critical[0].id] != assigned[few[0].id]
    assert all(db.get(Supplier, supplier_id).is_active for supplier_id in assigned.values() if supplier_id)

    seed_all(db)

    assert {p.id: p.supplier_id for p in db.scalars(select(Product).where(Product.source == RecordSource.OLIST))} == (
        assigned
    )


def test_seed_modules_fills_an_existing_demo_db_without_sample_orders(db):
    """Var olan bir demo veritabanı (örnek sipariş yok, stoklar azalmış) yalnızca modül verisiyle doldurulabilir."""
    seed(db, PASSWORD)
    db.commit()
    for product in db.scalars(select(Product)):
        product.stock = 1
    db.commit()

    # Örnek sipariş adımı bu durumda stok yetmediği için durur; demo-hazirla --seed bu yüzden onu çalıştırmaz.
    with pytest.raises(InsufficientStockError):
        seed(db, PASSWORD, with_orders=True)
    db.rollback()

    result = seed(db, PASSWORD, with_modules=True)

    assert db.scalar(select(func.count()).select_from(Order).where(Order.note.startswith(SAMPLE_ORDER_MARKER))) == 0
    assert result["suppliers_created"] == len(SUPPLIERS)
    assert result["purchase_orders_created"] >= len(PURCHASE_ORDERS)
    assert result["stock_counts_created"] == len(STOCK_COUNTS)
    assert db.scalar(select(func.count()).select_from(Supplier)) == len(SUPPLIERS)
    assert db.scalar(select(func.count()).select_from(StockCount)) == len(STOCK_COUNTS)
    assert db.scalar(select(func.min(Product.stock))) >= 0


def test_calibrate_olist_thresholds_follows_sales(db, make_category, make_product, sell):
    category = make_category()
    best_seller = make_product(category, stock=1, min_stock=2)
    sold_once = make_product(category, stock=0, min_stock=2)
    only_cancelled = make_product(category, stock=1, min_stock=2)
    app_product = make_product(category, stock=1, min_stock=4)
    for product in (best_seller, sold_once, only_cancelled):
        product.source = RecordSource.OLIST
    sell(best_seller, 3 * OLIST_THRESHOLD_DIVISOR)
    sell(best_seller, 2)
    sell(sold_once, 1)
    sell(only_cancelled, 4 * OLIST_THRESHOLD_DIVISOR, status=OrderStatus.CANCELLED)
    db.commit()

    assert calibrate_olist_thresholds(db) == 3

    for product in (best_seller, sold_once, only_cancelled, app_product):
        db.refresh(product)
    # Çok satan ürünün eşiği satışa göre stoğunun üstünde kalır; az satan ve yalnızca iptal edilenler 0 olur.
    assert best_seller.min_stock == 3
    assert sold_once.min_stock == 0
    assert only_cancelled.min_stock == 0
    # Uygulamada açılan ürünlerin eşiğine dokunulmaz.
    assert app_product.min_stock == 4
    # Tekrar çalıştırılabilir: ikinci çalıştırma hiçbir ürünü değiştirmez.
    assert calibrate_olist_thresholds(db) == 0
