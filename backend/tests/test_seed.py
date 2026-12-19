import re
from decimal import Decimal

from sqlalchemy import func, select

from app.core.security import verify_password
from app.models import Category, Customer, Product, StockMovement, StockMovementType, User, UserRole
from app.models.enums import OrderStatus, PaymentMethod
from app.models.order import Order, OrderItem
from app.schemas.order import TRACKING_NUMBER_PATTERN
from app.seed import APPROVED_STATUSES, PRODUCTS, SAMPLE_ORDER_MARKER, SAMPLE_ORDERS, seed
from app.services import stock_ledger

PASSWORD = "Demo1234"


def counts(db):
    return {model.__name__: db.scalar(select(func.count()).select_from(model)) for model in (User, Product, Customer)}


def test_seed_creates_one_account_per_role(db):
    seed(db, PASSWORD)

    roles = set(db.scalars(select(User.role)))
    assert roles == {UserRole.ADMIN, UserRole.WAREHOUSE, UserRole.CUSTOMER}
    admin = db.scalar(select(User).where(User.role == UserRole.ADMIN))
    assert verify_password(PASSWORD, admin.password_hash)


def test_seed_links_customer_account_to_customer_record(db):
    seed(db, PASSWORD)

    customer_user = db.scalar(select(User).where(User.role == UserRole.CUSTOMER))
    assert customer_user.customer is not None
    assert customer_user.customer.email == customer_user.email


def test_seed_records_initial_stock_as_movements(db):
    seed(db, PASSWORD)

    stocked = {p[0]: p[5] for p in PRODUCTS if p[5] > 0}
    movements = db.scalars(select(StockMovement).join(Product)).all()
    assert len(movements) == len(stocked)
    for movement in movements:
        assert movement.movement_type == StockMovementType.IN
        assert movement.description == "Başlangıç stoğu"
        assert (movement.previous_stock, movement.new_stock) == (0, stocked[movement.product.sku])
        assert movement.product.stock == movement.new_stock


def test_seed_writes_initial_stock_through_stock_ledger(db, monkeypatch):
    calls = []
    original = stock_ledger.apply_movement
    monkeypatch.setattr(stock_ledger, "apply_movement", lambda *a, **kw: calls.append(kw) or original(*a, **kw))

    seed(db, PASSWORD)

    assert sorted(c["quantity"] for c in calls) == sorted(p[5] for p in PRODUCTS if p[5] > 0)


def test_seed_is_idempotent(db):
    seed(db, PASSWORD)
    first = counts(db)
    seed(db, PASSWORD)

    assert counts(db) == first


def test_seeded_accounts_can_log_in(client, db):
    seed(db, PASSWORD)

    for email in ("yonetici@example.com", "depo@example.com", "musteri@example.com"):
        response = client.post("/auth/login", json={"email": email, "password": PASSWORD})
        assert response.status_code == 200, email


# --- Örnek siparişler (--with-orders) ve pilot temizliği (--cleanup-pilot) ---


def order_count(db):
    return db.scalar(select(func.count()).select_from(Order))


def test_seed_with_orders_is_idempotent(db):
    result = seed(db, PASSWORD, with_orders=True)
    first = order_count(db)
    movements = db.scalar(select(func.count()).select_from(StockMovement))

    assert result["orders_created"] == len(SAMPLE_ORDERS) == first
    customer = db.scalar(select(Customer).where(Customer.email == "musteri@example.com"))
    db.refresh(customer)
    assert customer.order_count == first
    revenue = [o for o in db.scalars(select(Order)) if o.status in APPROVED_STATUSES]
    assert customer.revenue_order_count == len(revenue)
    assert customer.total_spent == sum(o.total_amount for o in revenue)
    assert seed(db, PASSWORD, with_orders=True)["orders_created"] == 0
    assert order_count(db) == first
    assert db.scalar(select(func.count()).select_from(StockMovement)) == movements


def test_sample_orders_use_real_order_codes_and_marked_notes(db):
    seed(db, PASSWORD, with_orders=True)

    for order in db.scalars(select(Order)):
        assert re.fullmatch(r"SIP-\d{4}-\d{6}", order.order_code)
        assert order.note.startswith(SAMPLE_ORDER_MARKER)
        assert order.shipping_address == "Örnek Mah. Demo Sok. No: 1, İstanbul"
        assert "None" not in order.shipping_address
        if order.shipped_at is not None:
            assert TRACKING_NUMBER_PATTERN.fullmatch(order.tracking_number)
        else:
            assert order.tracking_number is None


def test_sample_orders_deduct_stock_through_ledger(db):
    seed(db, PASSWORD, with_orders=True)

    for order in db.scalars(select(Order)):
        movements = db.scalars(select(StockMovement).where(StockMovement.order_id == order.id)).all()
        if order.status in APPROVED_STATUSES:
            assert {(m.product_id, m.quantity) for m in movements} == {(i.product_id, i.quantity) for i in order.items}
            assert all(m.movement_type == StockMovementType.ORDER_OUT for m in movements)
            assert all(m.created_at == order.approved_at for m in movements)
        else:
            assert movements == []

    initial = {p[0]: p[5] for p in PRODUCTS}
    for product in db.scalars(select(Product)):
        ordered = db.scalar(
            select(func.coalesce(func.sum(OrderItem.quantity), 0))
            .join(Order)
            .where(OrderItem.product_id == product.id, Order.status.in_(APPROVED_STATUSES))
        )
        assert product.stock == initial[product.sku] - ordered >= 0


def test_sample_order_address_skips_empty_parts(db):
    seed(db, PASSWORD)
    customer = db.scalar(select(Customer).where(Customer.email == "musteri@example.com"))
    customer.city = None
    db.flush()

    seed(db, PASSWORD, with_orders=True)

    addresses = set(db.scalars(select(Order.shipping_address)))
    assert addresses == {"Örnek Mah. Demo Sok. No: 1"}


def add_order(db, customer, user, lines, *, code, total=None, approved=False):
    order = Order(
        order_code=code,
        customer_id=customer.id,
        status=OrderStatus.PREPARING if approved else OrderStatus.PENDING,
        payment_method=PaymentMethod.CREDIT_CARD,
        created_by_id=user.id,
        total_amount=total if total is not None else sum(p.sale_price * q for p, q in lines),
        items=[
            OrderItem(product_id=p.id, quantity=q, unit_price=p.sale_price, line_total=p.sale_price * q)
            for p, q in lines
        ],
    )
    db.add(order)
    db.flush()
    if approved:
        for product, qty in lines:
            stock_ledger.apply_movement(
                db,
                product,
                movement_type=StockMovementType.ORDER_OUT,
                quantity=qty,
                user_id=user.id,
                order_id=order.id,
            )
    db.flush()
    return order


def test_cleanup_pilot_removes_only_pilot_data(db):
    seed(db, PASSWORD)
    admin = db.scalar(select(User).where(User.email == "yonetici@example.com"))
    customer = db.scalar(select(Customer).where(Customer.email == "musteri@example.com"))
    electronics_id = db.scalar(select(Category.id).where(Category.name == "Elektronik"))
    pilot_category = Category(name="Deney 1")
    db.add(pilot_category)
    db.flush()
    in_category = Product(sku="DNY-1", name="Kalem", category=pilot_category, sale_price=Decimal("10.00"), stock=0)
    by_name = Product(
        sku="DNY-2",
        name="Deney ürünü 2",
        category_id=electronics_id,
        sale_price=Decimal("10.00"),
        stock=0,
    )
    db.add_all([in_category, by_name])
    db.flush()
    stock_ledger.record_initial_stock(db, in_category, 50, user_id=admin.id)
    stock_ledger.record_initial_stock(db, by_name, 50, user_id=admin.id)
    mouse = db.scalar(select(Product).where(Product.sku == "ELK-0003"))

    # Pilot ürün + pilot olmayan ürün içeren onaylı sipariş: iki ürünün de hareketi siparişe bağlı.
    mixed = add_order(db, customer, admin, [(in_category, 1), (mouse, 1)], code="SIP-2026-000101", approved=True)
    named = add_order(db, customer, admin, [(by_name, 2)], code="SIP-2026-000102")
    # Eski kurallara (10,00 ₺ tutar, SIP-2026-0001 öneki) uyan ama pilot ürün içermeyen gerçek sipariş.
    real = add_order(db, customer, admin, [(mouse, 1)], code="SIP-2026-000150", total=Decimal("10.00"), approved=True)
    pilot_ids = {mixed.id, named.id}

    result = seed(db, PASSWORD, cleanup_pilot=True)

    assert result["pilot_orders"] == 2
    assert result["pilot_products"] == 2
    assert result["pilot_categories"] == 1
    assert result["pilot_stock_movements"] == 4
    assert db.scalars(select(Order.id).where(Order.id.in_(pilot_ids))).all() == []
    assert db.scalar(select(Product).where(Product.sku.in_(["DNY-1", "DNY-2"]))) is None
    assert db.scalar(select(Category).where(Category.name == "Deney 1")) is None
    assert db.get(Order, real.id) is not None
    assert db.scalar(select(func.count()).select_from(StockMovement).where(StockMovement.order_id == real.id)) == 1
    # Silinen pilot siparişler müşteri istatistiklerinden de düşer.
    db.refresh(customer)
    assert (customer.order_count, customer.revenue_order_count, customer.total_spent) == (1, 1, Decimal("10.00"))


def test_seed_does_not_cleanup_pilot_by_default(db):
    seed(db, PASSWORD)
    pilot_category = Category(name="Deney 1")
    db.add(pilot_category)
    db.flush()

    seed(db, PASSWORD)

    assert db.scalar(select(Category).where(Category.name == "Deney 1")) is not None


def test_seed_gives_demo_products_their_own_photo(db):
    seed(db, PASSWORD)

    images = dict(db.execute(select(Product.sku, Product.image_url)).all())
    assert images["ELK-0004"] == "/urun-gorselleri/elk-0004.webp"
    assert all(images[sku] == f"/urun-gorselleri/{sku.lower()}.webp" for sku, *_ in PRODUCTS)


def test_seed_fills_missing_photo_on_existing_demo_products(db):
    seed(db, PASSWORD)
    monitor = db.scalar(select(Product).where(Product.sku == "ELK-0004"))
    mouse = db.scalar(select(Product).where(Product.sku == "ELK-0001"))
    monitor.image_url = None
    mouse.image_url = "https://example.com/kendi-gorselim.jpg"
    db.commit()

    seed(db, PASSWORD)

    db.refresh(monitor)
    db.refresh(mouse)
    assert monitor.image_url == "/urun-gorselleri/elk-0004.webp"
    assert mouse.image_url == "https://example.com/kendi-gorselim.jpg"


def test_deactivate_pilot_hides_pilot_data_without_deleting(db):
    seed(db, PASSWORD)
    admin = db.scalar(select(User).where(User.email == "yonetici@example.com"))
    customer = db.scalar(select(Customer).where(Customer.email == "musteri@example.com"))
    electronics_id = db.scalar(select(Category.id).where(Category.name == "Elektronik"))
    pilot_category = Category(name="Deney 1")
    db.add(pilot_category)
    db.flush()
    in_category = Product(sku="DNY-1", name="Kalem", category=pilot_category, sale_price=Decimal("10.00"), stock=0)
    by_name = Product(
        sku="DNY-2",
        name="Deney ürünü 2",
        category_id=electronics_id,
        sale_price=Decimal("10.00"),
        stock=0,
    )
    db.add_all([in_category, by_name])
    db.flush()
    stock_ledger.record_initial_stock(db, in_category, 50, user_id=admin.id)
    stock_ledger.record_initial_stock(db, by_name, 50, user_id=admin.id)
    order = add_order(db, customer, admin, [(by_name, 2)], code="SIP-2026-000102")
    movements_before = db.scalar(select(func.count()).select_from(StockMovement))

    result = seed(db, PASSWORD, deactivate_pilot=True)

    assert result["pilot_inactive_products"] == 2
    assert result["pilot_inactive_categories"] == 1
    db.refresh(in_category)
    db.refresh(by_name)
    db.refresh(pilot_category)
    assert (in_category.is_active, by_name.is_active, pilot_category.is_active) == (False, False, False)
    assert db.get(Order, order.id) is not None
    assert db.scalar(select(func.count()).select_from(StockMovement)) == movements_before
    mouse = db.scalar(select(Product).where(Product.sku == "ELK-0003"))
    assert mouse.is_active is True
    assert db.get(Category, electronics_id).is_active is True

    again = seed(db, PASSWORD, deactivate_pilot=True)
    assert (again["pilot_inactive_products"], again["pilot_inactive_categories"]) == (0, 0)
