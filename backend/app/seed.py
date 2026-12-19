"""Demo verisi: roller için örnek hesaplar, kategoriler, ürünler ve isteğe bağlı örnek siparişler.

Tekrar çalıştırılabilir; var olan kayıtlar atlanır. Hesap şifresi SEED_PASSWORD
ortam değişkeninden okunur (bkz. README, "Demo hesaplar").

    python -m app.seed
    python -m app.seed --with-orders      # son 60 güne yayılmış örnek siparişler
    python -m app.seed --with-modules     # tedarikçi, satın alma, sayım, öneri, bildirim ve denetim kayıtları
    python -m app.seed --cleanup-pilot    # Deney 1 pilotundan kalan ürün ve siparişleri siler
    python -m app.seed --deactivate-pilot # Deney 1 pilotundan kalan ürünleri ve kategoriyi pasife alır

Örnek siparişler gerçek sıradan kod alır (SIP-YYYY-NNNNNN) ve notları SAMPLE_ORDER_MARKER ile başlar.
Demo müşterinin aynı notlu bir siparişi varsa o örnek yeniden oluşturulmaz. Onaylanmış durumdaki
örneklerin (Hazırlanıyor, Kargolandı, Tamamlandı) stoğu, gerçek onaydaki gibi stok defterinden düşülür.

--with-modules ile yüklenen modül verisi app/seed_modules.py belgesindedir; uygulamanın servisleriyle oluşturulur.
Demo ortamı (scripts/demo-sifirla) --with-orders --with-modules ile çalıştırır.
"""

import argparse
import os
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import Category, Customer, Product, StockMovement, StockMovementType, User, UserRole
from app.models.enums import OrderStatus, PaymentMethod, RecordSource
from app.models.order import Order, OrderItem, OrderStatusHistory
from app.repositories.order_repository import OrderRepository
from app.seed_modules import seed_modules
from app.services import customer_stats
from app.services.order_service import compose_address
from app.services.stock_ledger import apply_movement, record_initial_stock

USERS = [
    {"full_name": "Elif Yılmaz", "email": "yonetici@example.com", "role": UserRole.ADMIN},
    {"full_name": "Ayşe Kaya", "email": "depo@example.com", "role": UserRole.WAREHOUSE},
    {"full_name": "Can Demir", "email": "musteri@example.com", "role": UserRole.CUSTOMER},
]

CUSTOMER_PROFILE = {
    "musteri@example.com": {"phone": "0532 000 00 00", "address": "Örnek Mah. Demo Sok. No: 1", "city": "İstanbul"},
}

CATEGORIES = [
    {"name": "Elektronik", "color": "#6366F1"},
    {"name": "Ofis Malzemeleri", "color": "#EC4899"},
    {"name": "Yedek Parça", "color": "#10B981"},
]

# (sku, ad, kategori, satış fiyatı, maliyet, başlangıç stoğu, kritik stok). Başlangıç stokları onaylı örnek
# siparişleri karşılar; Kablosuz Mouse ve USB-C Hub siparişlerden sonra da kritik seviyenin altında kalır.
PRODUCTS = [
    ("ELK-0001", "Kablosuz Mouse", "Elektronik", "449.90", "260.00", 9, 10),
    ("ELK-0002", "Logitech MX Master 3S", "Elektronik", "3500.00", "2450.00", 2, 5),
    ("ELK-0003", "Mekanik Klavye", "Elektronik", "1899.00", "1150.00", 25, 5),
    ("ELK-0004", "27 inç Monitör", "Elektronik", "7499.00", "5600.00", 8, 3),
    ("OFS-0001", "Ergonomik Ofis Koltuğu", "Ofis Malzemeleri", "4500.00", "3100.00", 15, 3),
    ("OFS-0002", "A4 Fotokopi Kağıdı (500 yaprak)", "Ofis Malzemeleri", "189.90", "120.00", 120, 30),
    ("YDK-0001", "USB-C Hub Multiport", "Yedek Parça", "750.00", "420.00", 6, 10),
    ("YDK-0002", "Laptop Şarj Adaptörü 65W", "Yedek Parça", "899.00", "540.00", 0, 5),
]

# Demo ürünlerinin kendi fotoğrafları; dosyalar frontend/public/urun-gorselleri/ altında.
DEMO_PRODUCT_IMAGES = {sku: f"/urun-gorselleri/{sku.lower()}.webp" for sku, *_ in PRODUCTS}

SAMPLE_ORDER_MARKER = "[Demo]"
APPROVED_STATUSES = frozenset({OrderStatus.PREPARING, OrderStatus.SHIPPED, OrderStatus.COMPLETED})

# (kaç gün önce, durum, ödeme yöntemi, [(sku, adet), ...], not). Notlar benzersizdir; tekrar kontrolü nota göre yapılır.
SAMPLE_ORDERS = [
    (
        56,
        OrderStatus.COMPLETED,
        PaymentMethod.CREDIT_CARD,
        [("ELK-0003", 2), ("OFS-0002", 5)],
        "Ofis başlangıç siparişi",
    ),
    (
        49,
        OrderStatus.COMPLETED,
        PaymentMethod.BANK_TRANSFER,
        [("ELK-0004", 1), ("OFS-0001", 1)],
        "Yönetici masası kurulumu",
    ),
    (42, OrderStatus.COMPLETED, PaymentMethod.CREDIT_CARD, [("ELK-0001", 4), ("YDK-0001", 2)], "Ekip donanım yenileme"),
    (35, OrderStatus.CANCELLED, PaymentMethod.CASH_ON_DELIVERY, [("ELK-0002", 1)], "Müşteri talebiyle iptal edildi"),
    (
        28,
        OrderStatus.COMPLETED,
        PaymentMethod.BANK_TRANSFER,
        [("OFS-0001", 2), ("OFS-0002", 10)],
        "Aylık ofis tedariki",
    ),
    (
        21,
        OrderStatus.COMPLETED,
        PaymentMethod.CREDIT_CARD,
        [("ELK-0004", 2), ("ELK-0003", 2)],
        "Yazılım ekibi monitör ve klavye",
    ),
    (15, OrderStatus.COMPLETED, PaymentMethod.CREDIT_CARD, [("ELK-0002", 1), ("YDK-0001", 3)], "Hızlı teslimat"),
    (
        10,
        OrderStatus.SHIPPED,
        PaymentMethod.BANK_TRANSFER,
        [("OFS-0002", 8), ("ELK-0001", 2)],
        "Kargo şubesine teslim edildi",
    ),
    (6, OrderStatus.SHIPPED, PaymentMethod.CREDIT_CARD, [("ELK-0003", 1), ("OFS-0001", 1)], "Yolda"),
    (
        3,
        OrderStatus.PREPARING,
        PaymentMethod.CREDIT_CARD,
        [("ELK-0004", 1), ("OFS-0002", 3)],
        "Depo paketleme aşamasında",
    ),
    (2, OrderStatus.PREPARING, PaymentMethod.BANK_TRANSFER, [("ELK-0003", 2)], "Kargoya hazır"),
    (
        1,
        OrderStatus.PENDING,
        PaymentMethod.CREDIT_CARD,
        [("OFS-0002", 4), ("ELK-0001", 1)],
        "Onay bekleyen yeni sipariş",
    ),
]

PILOT_CATEGORY = "Deney 1"
PILOT_PRODUCT_PATTERN = "Deney ürünü %"


def cleanup_pilot_data(db: Session) -> dict[str, int]:
    """Deney 1 pilotundan kalan ürünleri, bu ürünleri içeren siparişleri ve pilot kategorisini siler.

    Pilot ürün: "Deney 1" kategorisindeki ya da adı "Deney ürünü " ile başlayan ürün. Pilot sipariş: en az bir
    pilot ürün içeren sipariş. Commit çağıranın işidir; silme seed ile aynı işlemde yapılır.
    """
    pilot_category = db.scalar(select(Category).where(Category.name == PILOT_CATEGORY))
    product_filters = [Product.name.ilike(PILOT_PRODUCT_PATTERN)]
    if pilot_category is not None:
        product_filters.append(Product.category_id == pilot_category.id)
    product_ids = list(db.scalars(select(Product.id).where(or_(*product_filters))))
    order_ids = (
        list(db.scalars(select(OrderItem.order_id).where(OrderItem.product_id.in_(product_ids)).distinct()))
        if product_ids
        else []
    )

    summary = {"orders": 0, "products": 0, "stock_movements": 0, "categories": 0}
    if order_ids:
        customer_ids = list(db.scalars(select(Order.customer_id).where(Order.id.in_(order_ids)).distinct()))
        # stock_movements.order_id RESTRICT: siparişe bağlı bütün hareketler (pilot olmayan ürünler dahil) önce silinir.
        summary["stock_movements"] += db.execute(
            delete(StockMovement).where(StockMovement.order_id.in_(order_ids))
        ).rowcount
        db.execute(delete(OrderStatusHistory).where(OrderStatusHistory.order_id.in_(order_ids)))
        db.execute(delete(OrderItem).where(OrderItem.order_id.in_(order_ids)))
        summary["orders"] = db.execute(delete(Order).where(Order.id.in_(order_ids))).rowcount
        customer_stats.refresh_many(db, customer_ids)
    if product_ids:
        summary["stock_movements"] += db.execute(
            delete(StockMovement).where(StockMovement.product_id.in_(product_ids))
        ).rowcount
        summary["products"] = db.execute(delete(Product).where(Product.id.in_(product_ids))).rowcount
    if pilot_category is not None:
        db.delete(pilot_category)
        summary["categories"] = 1
    db.flush()
    db.expire_all()
    return summary


def deactivate_pilot_data(db: Session) -> dict[str, int]:
    """Deney 1 pilotundan kalan ürünleri ve pilot kategorisini pasife alır; hiçbir kaydı silmez.

    Pilot ürünler geçmiş siparişlerde kullanıldığı için silinmez. Pasif ürün ve kategori müşteri mağazasında
    görünmez; siparişler ve stok hareketleri olduğu gibi kalır. Commit çağıranın işidir.
    """
    pilot_category = db.scalar(select(Category).where(Category.name == PILOT_CATEGORY))
    product_filters = [Product.name.ilike(PILOT_PRODUCT_PATTERN)]
    if pilot_category is not None:
        product_filters.append(Product.category_id == pilot_category.id)
    products = list(db.scalars(select(Product).where(or_(*product_filters), Product.is_active.is_(True))))
    for product in products:
        product.is_active = False
    categories = 0
    if pilot_category is not None and pilot_category.is_active:
        pilot_category.is_active = False
        categories = 1
    db.flush()
    return {"products": len(products), "categories": categories}


def _sample_order_exists(db: Session, customer: Customer, note: str) -> bool:
    query = select(func.count()).select_from(Order).where(Order.customer_id == customer.id, Order.note == note)
    return db.scalar(query) > 0


def seed_orders(db: Session, users: dict[str, User]) -> int:
    """Son 60 güne yayılmış, farklı durumlarda örnek siparişler üretir; yeni oluşturulan sipariş sayısını döner."""
    customer_user = users["musteri@example.com"]
    admin = users["yonetici@example.com"]
    warehouse = users["depo@example.com"]

    customer = db.scalar(select(Customer).where(Customer.user_id == customer_user.id))
    if customer is None:
        return 0

    products_by_sku = {p.sku: p for p in db.scalars(select(Product))}
    orders = OrderRepository(db)
    now = datetime.now(UTC)
    created_count = 0

    for days_ago, status, payment_method, items_spec, note_text in SAMPLE_ORDERS:
        note = f"{SAMPLE_ORDER_MARKER} {note_text}"
        lines = [(products_by_sku[sku], qty) for sku, qty in items_spec if sku in products_by_sku]
        if not lines or _sample_order_exists(db, customer, note):
            continue

        created_at = now - timedelta(days=days_ago)
        approved_at = created_at + timedelta(hours=3) if status in APPROVED_STATUSES else None
        shipped_at = created_at + timedelta(days=1) if status in {OrderStatus.SHIPPED, OrderStatus.COMPLETED} else None
        completed_at = created_at + timedelta(days=3) if status == OrderStatus.COMPLETED else None
        cancelled_at = created_at + timedelta(hours=2) if status == OrderStatus.CANCELLED else None

        order_code = orders.next_code(created_at.year)
        order = Order(
            order_code=order_code,
            customer_id=customer.id,
            status=status,
            total_amount=sum((product.sale_price * qty for product, qty in lines), Decimal("0.00")),
            payment_method=payment_method,
            shipping_address=compose_address(customer),
            note=note,
            created_by_id=customer_user.id,
            created_at=created_at,
            approved_at=approved_at,
            shipped_at=shipped_at,
            completed_at=completed_at,
            cancelled_at=cancelled_at,
            tracking_number=f"YK-{order_code.removeprefix('SIP-')}" if shipped_at else None,
            carrier="Yurtiçi Kargo" if shipped_at else None,
            source=RecordSource.APP,
            items=[
                OrderItem(
                    product_id=product.id,
                    quantity=qty,
                    unit_price=product.sale_price,
                    line_total=product.sale_price * qty,
                )
                for product, qty in lines
            ],
        )
        db.add(order)
        db.flush()

        steps = [(None, OrderStatus.PENDING, customer_user, created_at)]
        if approved_at:
            steps.append((OrderStatus.PENDING, OrderStatus.PREPARING, admin, approved_at))
        if shipped_at:
            steps.append((OrderStatus.PREPARING, OrderStatus.SHIPPED, warehouse, shipped_at))
        if completed_at:
            steps.append((OrderStatus.SHIPPED, OrderStatus.COMPLETED, warehouse, completed_at))
        if cancelled_at:
            steps.append((OrderStatus.PENDING, OrderStatus.CANCELLED, customer_user, cancelled_at))
        db.add_all(
            OrderStatusHistory(order_id=order.id, from_status=src, to_status=dst, changed_by_id=user.id, changed_at=at)
            for src, dst, user, at in steps
        )

        if approved_at:
            # Gerçek onaydaki gibi (OrderService._deduct_stock) stok defterinden ORDER_OUT hareketiyle düşülür.
            for product, qty in lines:
                movement = apply_movement(
                    db,
                    product,
                    movement_type=StockMovementType.ORDER_OUT,
                    quantity=qty,
                    user_id=admin.id,
                    order_id=order.id,
                    description=f"{order.order_code} siparişi onaylandı",
                )
                movement.created_at = approved_at
        db.flush()
        created_count += 1

    if created_count:
        customer_stats.refresh(db, customer.id)
    return created_count


def seed(
    db: Session,
    password: str,
    with_orders: bool = False,
    cleanup_pilot: bool = False,
    with_modules: bool = False,
    deactivate_pilot: bool = False,
) -> dict[str, int]:
    """Demo verisini tek işlemde yükler. Sonuç: yeni örnek sipariş sayısı ve istenirse pilot temizliği özeti.

    with_modules ise ardından modül verisi servislerle yüklenir (servisler adım adım commit eder).
    """
    result = {"orders_created": 0}
    if cleanup_pilot:
        result.update({f"pilot_{key}": value for key, value in cleanup_pilot_data(db).items()})
    elif deactivate_pilot:
        result.update({f"pilot_inactive_{key}": value for key, value in deactivate_pilot_data(db).items()})

    users = {}
    for data in USERS:
        user = db.scalar(select(User).where(User.email == data["email"]))
        if user is None:
            user = User(**data, password_hash=hash_password(password))
            db.add(user)
            db.flush()
        users[data["email"]] = user

    for email, profile in CUSTOMER_PROFILE.items():
        user = users[email]
        if db.scalar(select(Customer).where(Customer.user_id == user.id)) is None:
            db.add(Customer(user_id=user.id, full_name=user.full_name, email=user.email, **profile))
    db.flush()

    categories = {}
    for data in CATEGORIES:
        category = db.scalar(select(Category).where(Category.name == data["name"]))
        if category is None:
            category = Category(**data)
            db.add(category)
            db.flush()
        categories[data["name"]] = category

    admin = users["yonetici@example.com"]
    for sku, name, category_name, sale_price, cost_price, stock, min_stock in PRODUCTS:
        existing = db.scalar(select(Product).where(Product.sku == sku))
        if existing is not None:
            # Var olan demo veritabanı yeniden doldurulduğunda eksik fotoğraf tamamlanır.
            if existing.image_url is None:
                existing.image_url = DEMO_PRODUCT_IMAGES[sku]
            continue
        product = Product(
            sku=sku,
            name=name,
            image_url=DEMO_PRODUCT_IMAGES[sku],
            category=categories[category_name],
            sale_price=Decimal(sale_price),
            cost_price=Decimal(cost_price),
            stock=0,
            min_stock=min_stock,
        )
        db.add(product)
        db.flush()
        record_initial_stock(db, product, stock, user_id=admin.id)

    if with_orders:
        result["orders_created"] = seed_orders(db, users)
    db.commit()
    if with_modules:
        result.update(seed_modules(db))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Amberp demo verisi yükleyici")
    parser.add_argument(
        "--with-orders",
        action="store_true",
        help="Son 60 güne yayılmış örnek siparişleri de oluşturur.",
    )
    parser.add_argument(
        "--with-modules",
        action="store_true",
        help=(
            "Tedarikçiler, satın alma siparişleri, stok sayımları, stok önerileri, bildirimler ve denetim kayıtlarını "
            "da oluşturur (son 6 haftaya yayılmış)."
        ),
    )
    parser.add_argument(
        "--cleanup-pilot",
        action="store_true",
        help="Deney 1 pilotundan kalan ürünleri, bu ürünleri içeren siparişleri ve pilot kategorisini siler.",
    )
    parser.add_argument(
        "--deactivate-pilot",
        action="store_true",
        help=(
            "Deney 1 pilotundan kalan ürünleri ve pilot kategorisini pasife alır (mağazada görünmez); "
            "siparişler ve stok hareketleri silinmez."
        ),
    )
    args = parser.parse_args()

    password = os.getenv("SEED_PASSWORD")
    if not password:
        sys.exit("SEED_PASSWORD tanımlı değil. README'deki 'Demo hesaplar' bölümüne bakın.")
    with SessionLocal() as db:
        result = seed(
            db,
            password,
            with_orders=args.with_orders,
            cleanup_pilot=args.cleanup_pilot,
            with_modules=args.with_modules,
            deactivate_pilot=args.deactivate_pilot,
        )

    if args.cleanup_pilot:
        print(
            f"Pilot verisi silindi: {result['pilot_orders']} sipariş, {result['pilot_products']} ürün, "
            f"{result['pilot_stock_movements']} stok hareketi, {result['pilot_categories']} kategori."
        )
    if args.deactivate_pilot and not args.cleanup_pilot:
        print(
            f"Pilot verisi pasife alındı: {result['pilot_inactive_products']} ürün, "
            f"{result['pilot_inactive_categories']} kategori (siparişler silinmedi)."
        )
    if args.with_orders:
        print(f"Demo verisi yüklendi ({result['orders_created']} yeni örnek sipariş eklendi).")
    else:
        print("Demo verisi yüklendi.")
    if args.with_modules:
        print(
            f"Modül verisi: {result['thresholds_calibrated']} Olist ürününün kritik eşiği ayarlandı, "
            f"{result['suppliers_created']} tedarikçi, {result['products_assigned']} ürüne tedarikçi "
            f"atandı, {result['purchase_orders_created']} satın alma siparişi, {result['stock_counts_created']} sayım, "
            f"{result['recommendations_created']} öneri, {result['late_purchase_notifications']} geciken satın alma "
            f"bildirimi, {result['audit_actions']} ek denetim işlemi."
        )


if __name__ == "__main__":
    main()
