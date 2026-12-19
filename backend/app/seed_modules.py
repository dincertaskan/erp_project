"""Demo verisi (--with-modules): tedarikçiler, satın alma siparişleri, stok sayımları, stok önerileri, bildirimler
ve denetim günlüğü.

Kayıtlar uygulamanın servisleriyle oluşturulur (SupplierService, PurchaseOrderService, StockCountService,
RecommendationService, ProductService, UserService, AuthService, notify_late_purchase_orders); stok hareketleri,
durum geçmişi, bildirimler ve denetim kayıtları uygulamada olduğu gibi yazılır. Servisler işlem anının saatini
yazdığı için her adımdan sonra o adımda yazılan kayıtların zamanı son 6 haftaya yayılmış demo zamanına çekilir
(_dated). Adımlar zaman sırasıyla çalışır; böylece stok geçmişi, sayım farkları ve öneriler tutarlıdır.

Tekrar çalıştırılabilir: tedarikçiler adına, satın alma siparişleri ve sayımlar notlarına (DEMO_MARKER ile başlar),
öneri üretimi önerilerin varlığına, ek denetim işlemleri (fiyat değişikliği, rol değişikliği, hatalı giriş) kendi
denetim kayıtlarına göre denetlenir; var olan atlanır. Geciken satın alma bildirimi kendisi tekrar edilebilir.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import case, func, select, update
from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import UnauthorizedError
from app.models import (
    AuditEvent,
    AuditLog,
    Notification,
    Order,
    OrderItem,
    OrderStatus,
    Product,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderStatus,
    PurchaseOrderStatusHistory,
    RecommendationStatus,
    RecordSource,
    StockCount,
    StockCountLine,
    StockMovement,
    StockRecommendation,
    Supplier,
    User,
    UserRole,
)
from app.models.user import LoginAttempt
from app.repositories.purchasing_repository import SupplierRepository
from app.repositories.stock_count_repository import StockCountRepository
from app.repositories.stock_repository import critical_threshold
from app.schemas.catalog import ProductUpdateRequest
from app.schemas.purchasing import (
    PurchaseOrderLineRequest,
    PurchaseOrderRequest,
    ReceiveLine,
    ReceiveRequest,
    SupplierRequest,
)
from app.schemas.recommendation import RecommendationDecisionRequest
from app.schemas.stock_count import StockCountCreate, StockCountLineBody
from app.schemas.user import LoginRequest
from app.services.auth_service import AuthService
from app.services.notifications import notify_late_purchase_orders
from app.services.product_service import ProductService
from app.services.purchase_order_service import PurchaseOrderService
from app.services.recommendation_service import RecommendationService
from app.services.stock_count_service import StockCountService
from app.services.supplier_service import SupplierService
from app.services.user_service import UserService

DEMO_MARKER = "[Demo]"
ADMIN_EMAIL = "yonetici@example.com"
WAREHOUSE_EMAIL = "depo@example.com"
# Belgeleme için ayrılmış adres (RFC 5737); hatalı giriş denemesi bu adresten gelmiş görünür.
FAILED_LOGIN_IP = "203.0.113.24"

# --- Tedarikçiler ---


@dataclass(frozen=True)
class DemoSupplier:
    name: str
    contact_name: str
    phone: str
    email: str
    address: str
    note: str
    lead_time_days: int
    # Pasif tedarikçi bu kadar gün önce pasife alınır (önce aktif oluşturulur, geçmiş siparişi olabilir).
    deactivated_days_ago: int | None = None


SUPPLIERS = [
    DemoSupplier(
        "Anadolu Elektronik Tedarik Ltd.",
        "Murat Şahin",
        "0212 555 01 10",
        "satis@anadolu-elektronik.example.com",
        "Perpa Ticaret Merkezi B Blok Kat 4, Şişli, İstanbul",
        "Çevre birimleri ve aksesuar. Ödeme vadesi 30 gün.",
        7,
    ),
    DemoSupplier(
        "Ege Ofis Malzemeleri A.Ş.",
        "Zeynep Arslan",
        "0232 555 02 20",
        "siparis@egeofis.example.org",
        "Atatürk Organize Sanayi Bölgesi 10003 Sok. No: 5, Çiğli, İzmir",
        "Kırtasiye ve ofis mobilyası. 5.000 TL üzeri siparişte kargo ücretsiz.",
        5,
    ),
    DemoSupplier(
        "Başkent Yedek Parça San. ve Tic. Ltd. Şti.",
        "Hakan Öztürk",
        "0312 555 03 30",
        "info@baskentyedek.example.com",
        "Ostim OSB 1203. Cad. No: 18, Yenimahalle, Ankara",
        "Adaptör, kablo ve hub. Teslimatlar haftada iki gün.",
        10,
    ),
    DemoSupplier(
        "Marmara Bilişim Dağıtım A.Ş.",
        "Selin Koç",
        "0224 555 04 40",
        "bayi@marmarabilisim.example.org",
        "Nilüfer OSB Mavi Cad. No: 7, Nilüfer, Bursa",
        "Monitör ve klavye distribütörü. Fiyat teklifleri haftalık güncellenir.",
        6,
    ),
    DemoSupplier(
        "Akdeniz Ev ve Yaşam Ürünleri Ltd. Şti.",
        "Emre Çelik",
        "0242 555 05 50",
        "tedarik@akdenizyasam.example.com",
        "Antalya OSB 2. Kısım 22. Cad. No: 3, Döşemealtı, Antalya",
        "Ev, bahçe ve dekorasyon ürünleri.",
        8,
    ),
    DemoSupplier(
        "Karadeniz Ambalaj ve Kırtasiye Ltd. Şti.",
        "Gizem Aydın",
        "0462 555 06 60",
        "satis@karadenizambalaj.example.org",
        "Beşirli Mah. Sahil Cad. No: 41, Ortahisar, Trabzon",
        "Ambalaj, kırtasiye ve oyuncak. Minimum sipariş 20 koli.",
        12,
    ),
    DemoSupplier(
        "Kapadokya Bilgisayar Aksesuarları Ltd. Şti.",
        "Burak Yıldız",
        "0384 555 07 70",
        "info@kapadokyabilgisayar.example.com",
        "Yeni Sanayi Sitesi 3. Blok No: 9, Merkez, Nevşehir",
        "Teslimat gecikmeleri nedeniyle çalışma durduruldu.",
        9,
        deactivated_days_ago=23,
    ),
    DemoSupplier(
        "Toros Kozmetik ve Kişisel Bakım Ltd. Şti.",
        "Derya Kılıç",
        "0324 555 08 80",
        "siparis@toroskozmetik.example.org",
        "Mersin Serbest Bölge 4. Cad. No: 12, Akdeniz, Mersin",
        "Sözleşme yenilenmedi.",
        14,
        deactivated_days_ago=20,
    ),
]

# El yapımı demo ürünlerinin varsayılan tedarikçisi.
DEMO_PRODUCT_SUPPLIERS = {
    "ELK-0001": "Anadolu Elektronik Tedarik Ltd.",
    "ELK-0002": "Anadolu Elektronik Tedarik Ltd.",
    "ELK-0003": "Marmara Bilişim Dağıtım A.Ş.",
    "ELK-0004": "Marmara Bilişim Dağıtım A.Ş.",
    "OFS-0001": "Ege Ofis Malzemeleri A.Ş.",
    "OFS-0002": "Ege Ofis Malzemeleri A.Ş.",
    "YDK-0001": "Başkent Yedek Parça San. ve Tic. Ltd. Şti.",
    "YDK-0002": "Başkent Yedek Parça San. ve Tic. Ltd. Şti.",
}
# Olist ürünleri: her kategoriden en fazla bu kadar ürün (önce kritik stoktakiler), toplamda en fazla OLIST_LIMIT.
OLIST_PER_CATEGORY = 6
OLIST_LIMIT = 400
# Olist ürünlerinin kritik stok eşiği: veri setindeki toplam satış adedinin bu kadarda biri (aşağı yuvarlanır).
# Aktarımdaki alt sınır (2) çok satmamış on binlerce ürünü kritik stoğa düşürüyordu; bu oranla yalnızca
# gerçekten satışı olan ürünlerin eşiği stoklarının üstünde kalır (Olist demosunda ürünlerin yaklaşık %1,5'i).
OLIST_THRESHOLD_DIVISOR = 5

# --- Satın alma siparişleri ---


@dataclass(frozen=True)
class Step:
    """Sipariş üzerinde bir işlem: send (expected: bugüne göre beklenen teslim günü), receive (lines boşsa kalanın
    tamamı), cancel ya da update (taslağın satır miktarları)."""

    action: str
    days_ago: int
    hour: int
    minute: int = 0
    expected: int | None = None
    lines: dict[str, int] | None = None


@dataclass(frozen=True)
class DemoPurchaseOrder:
    note: str
    supplier: str
    lines: dict[str, int]
    days_ago: int
    hour: int
    steps: tuple[Step, ...] = ()
    # Taslakta beklenen teslim günü (bugüne göre gün).
    expected: int | None = None


PURCHASE_ORDERS = [
    DemoPurchaseOrder(
        "Aylık kırtasiye ve ofis tedariki",
        "Ege Ofis Malzemeleri A.Ş.",
        {"OFS-0002": 200, "OFS-0001": 6},
        41,
        10,
        (Step("send", 40, 9, 30, expected=-34), Step("receive", 34, 14)),
    ),
    DemoPurchaseOrder(
        "Klavye stok yenileme",
        "Marmara Bilişim Dağıtım A.Ş.",
        {"ELK-0003": 12},
        37,
        11,
        (Step("send", 36, 10, expected=-30), Step("receive", 30, 15, 30)),
    ),
    DemoPurchaseOrder(
        "USB-C hub siparişi",
        "Başkent Yedek Parça San. ve Tic. Ltd. Şti.",
        {"YDK-0001": 15},
        31,
        9,
        (Step("send", 30, 10, expected=-12), Step("receive", 14, 11, lines={"YDK-0001": 8})),
    ),
    DemoPurchaseOrder(
        "Monitör siparişi (tedarikçi fiyatı değişti)",
        "Marmara Bilişim Dağıtım A.Ş.",
        {"ELK-0004": 5},
        28,
        13,
        (Step("send", 27, 9, expected=-20), Step("cancel", 25, 16)),
    ),
    DemoPurchaseOrder(
        "Kablosuz mouse teklifi",
        "Kapadokya Bilgisayar Aksesuarları Ltd. Şti.",
        {"ELK-0001": 10},
        26,
        10,
        (Step("cancel", 24, 12),),
    ),
    DemoPurchaseOrder(
        "Fotokopi kağıdı ve ofis koltuğu",
        "Ege Ofis Malzemeleri A.Ş.",
        {"OFS-0002": 100, "OFS-0001": 4},
        19,
        10,
        (
            Step("send", 18, 9, expected=-12),
            Step("receive", 13, 10, 30, lines={"OFS-0002": 60, "OFS-0001": 4}),
            Step("receive", 9, 15),
        ),
    ),
    DemoPurchaseOrder(
        "Logitech MX Master yeniden sipariş",
        "Anadolu Elektronik Tedarik Ltd.",
        {"ELK-0002": 8},
        14,
        10,
        (Step("send", 13, 11, expected=-4),),
    ),
    DemoPurchaseOrder(
        "Mekanik klavye ek sipariş",
        "Marmara Bilişim Dağıtım A.Ş.",
        {"ELK-0003": 8},
        7,
        14,
        (Step("send", 6, 9, 30, expected=2),),
    ),
    DemoPurchaseOrder(
        "Ofis koltuğu ön siparişi",
        "Ege Ofis Malzemeleri A.Ş.",
        {"OFS-0001": 10},
        3,
        15,
        (Step("update", 2, 10, lines={"OFS-0001": 12}),),
        expected=10,
    ),
]

# --- Stok sayımları ---


@dataclass(frozen=True)
class DemoStockCount:
    note: str
    # SKU -> sayılan miktarın beklenenden (stok + hazırlanan siparişler) farkı
    differences: dict[str, int]
    days_ago: int
    hour: int
    # Tamamlanma saati (aynı gün); boşsa sayım taslak kalır.
    completed_hour: int | None = None


STOCK_COUNTS = [
    DemoStockCount(
        "Aylık depo sayımı: elektronik ve ofis rafları",
        {"ELK-0003": 2, "ELK-0004": -2, "OFS-0002": -5, "OFS-0001": 0, "YDK-0001": 0},
        10,
        9,
        completed_hour=16,
    ),
    DemoStockCount("Yıl sonu sayımı: yedek parça ve aksesuar", {"YDK-0001": 0, "YDK-0002": 0, "ELK-0001": -1}, 1, 9),
]

# --- Öneriler ve ek denetim işlemleri ---

RECOMMENDATIONS_AT = (2, 8, 30)
# Bu ürünün önerisi onaylanır; onay, ürünün tedarikçisine taslak satın alma siparişi açar.
APPROVED_RECOMMENDATION_SKU = "YDK-0002"
APPROVAL_AT = (1, 11, 0)
APPROVAL_NOTE = f"{DEMO_MARKER} Kritik stok önerisi onaylandı"

PRICE_CHANGE_SKU = "ELK-0003"
PRICE_CHANGE_SALE_PRICE = Decimal("1949.00")
PRICE_CHANGE_AT = (5, 14, 0)
# Depo sorumlusuna yıl sonu hazırlığı için geçici yönetici yetkisi verilir, sonra geri alınır.
ROLE_CHANGES = [((6, 10, 0), UserRole.ADMIN), ((4, 18, 0), UserRole.WAREHOUSE)]
FAILED_LOGIN_AT = (1, 8, 12)


def marked(text: str) -> str:
    return f"{DEMO_MARKER} {text}"


# --- Zaman ---

# Servislerin yazdığı yeni satırlar: (model, zaman sütunları). _dated bunları adımın demo zamanına çeker.
NEW_ROW_TIMES: list[tuple[type, tuple[str, ...]]] = [
    (AuditLog, ("created_at",)),
    (StockMovement, ("created_at",)),
    (PurchaseOrderStatusHistory, ("changed_at",)),
    (Notification, ("created_at",)),
    (Supplier, ("created_at", "updated_at")),
    (PurchaseOrder, ("created_at", "updated_at")),
    (StockCount, ("created_at",)),
    (StockCountLine, ("counted_at",)),
    (StockRecommendation, ("created_at",)),
    (LoginAttempt, ("created_at",)),
]


@contextmanager
def _dated(db: Session, at: datetime) -> Iterator[None]:
    """Blokta servislerin yazdığı yeni satırların zamanını at yapar ve commit eder."""
    marks = {model: db.scalar(select(func.coalesce(func.max(model.id), 0))) for model, _ in NEW_ROW_TIMES}
    yield
    for model, columns in NEW_ROW_TIMES:
        db.execute(
            update(model)
            .where(model.id > marks[model])
            .values({column: at for column in columns})
            .execution_options(synchronize_session=False)
        )
    db.commit()
    db.expire_all()


def _set(db: Session, model: type, row_id: int, **values) -> None:
    db.execute(update(model).where(model.id == row_id).values(**values).execution_options(synchronize_session=False))


# --- Seed ---


@dataclass
class _Run:
    db: Session
    admin: User
    warehouse: User
    now: datetime
    result: dict[str, int]
    products: dict[str, Product] = field(default_factory=dict)
    suppliers: dict[str, Supplier] = field(default_factory=dict)
    events: list[tuple[datetime, int, Callable[[datetime], None]]] = field(default_factory=list)

    def at(self, days_ago: int, hour: int, minute: int = 0) -> datetime:
        return (self.now - timedelta(days=days_ago)).replace(hour=hour, minute=minute, second=0, microsecond=0)

    def schedule(self, at: datetime, action: Callable[[datetime], None]) -> None:
        self.events.append((at, len(self.events), action))

    def product(self, sku: str) -> Product | None:
        if sku not in self.products:
            self.products[sku] = self.db.scalar(select(Product).where(Product.sku == sku))
        return self.products[sku]

    def supplier(self, name: str) -> Supplier | None:
        if name not in self.suppliers:
            self.suppliers[name] = SupplierRepository(self.db).get_by_name(name)
        return self.suppliers[name]


def _audit_exists(db: Session, event: AuditEvent, **filters) -> bool:
    query = select(AuditLog.id).where(AuditLog.event_type == event)
    for column, value in filters.items():
        query = query.where(getattr(AuditLog, column) == value)
    return db.scalar(query.limit(1)) is not None


def _plan_suppliers(run: _Run) -> None:
    for index, spec in enumerate(SUPPLIERS):
        if run.supplier(spec.name) is not None:
            continue

        def create(at: datetime, spec: DemoSupplier = spec) -> None:
            data = SupplierRequest(
                name=spec.name,
                contact_name=spec.contact_name,
                phone=spec.phone,
                email=spec.email,
                address=spec.address,
                note=spec.note,
            )
            with _dated(run.db, at):
                created = SupplierService(run.db).create(run.admin, data)
            run.suppliers[spec.name] = run.db.get(Supplier, created.id)
            run.result["suppliers_created"] += 1

        run.schedule(run.at(42, 9) + timedelta(minutes=index * 10), create)
        if spec.deactivated_days_ago is not None:

            def deactivate(at: datetime, spec: DemoSupplier = spec) -> None:
                supplier = run.suppliers[spec.name]
                with _dated(run.db, at):
                    SupplierService(run.db).set_status(run.admin, supplier.id, False)
                    _set(run.db, Supplier, supplier.id, updated_at=at)

            run.schedule(run.at(spec.deactivated_days_ago, 9), deactivate)


def assign_default_suppliers(db: Session) -> int:
    """Demo ürünlerine ve kategori başına birkaç Olist ürününe (önce kritik stoktakiler) aktif kalan demo tedarikçisi
    atar.

    Yalnızca tedarikçisi boş ürünlere atanır; Olist ürünlerine, hiçbirinde demo tedarikçisi yoksa atanır. Tedarik
    süresi boşsa tedarikçinin süresi yazılır. Atanan ürün sayısını döner.
    """
    repository = SupplierRepository(db)
    suppliers = {spec.name: (repository.get_by_name(spec.name), spec) for spec in SUPPLIERS}
    # Sonradan pasife alınan tedarikçilere ürün atanmaz: kritik stoktan taslak oluşturma her atanan üründe çalışır.
    active = [
        (s, spec)
        for s, spec in suppliers.values()
        if s is not None and s.is_active and spec.deactivated_days_ago is None
    ]
    if not active:
        return 0
    assignments: dict[int, list[int]] = {}
    for sku, name in DEMO_PRODUCT_SUPPLIERS.items():
        supplier, _ = suppliers[name]
        product = db.scalar(select(Product).where(Product.sku == sku, Product.supplier_id.is_(None)))
        if supplier is not None and supplier.is_active and product is not None:
            assignments.setdefault(supplier.id, []).append(product.id)

    demo_ids = [s.id for s, _ in suppliers.values() if s is not None]
    olist_done = db.scalar(
        select(Product.id).where(Product.source == RecordSource.OLIST, Product.supplier_id.in_(demo_ids)).limit(1)
    )
    if olist_done is None:
        rank = (
            func.row_number()
            .over(
                partition_by=Product.category_id,
                order_by=(case((Product.stock < critical_threshold(), 0), else_=1), Product.id),
            )
            .label("rank")
        )
        ranked = (
            select(Product.id, Product.category_id, rank)
            .where(Product.source == RecordSource.OLIST, Product.is_active.is_(True), Product.supplier_id.is_(None))
            .subquery()
        )
        rows = db.execute(
            select(ranked.c.id, ranked.c.category_id)
            .where(ranked.c.rank <= OLIST_PER_CATEGORY)
            .order_by(ranked.c.category_id, ranked.c.rank)
            .limit(OLIST_LIMIT)
        ).all()
        categories = sorted({category_id for _, category_id in rows})
        supplier_of = {category_id: active[i % len(active)][0].id for i, category_id in enumerate(categories)}
        for product_id, category_id in rows:
            assignments.setdefault(supplier_of[category_id], []).append(product_id)

    lead_times = {s.id: spec.lead_time_days for s, spec in active}
    assigned = 0
    for supplier_id, product_ids in assignments.items():
        assigned += db.execute(
            update(Product)
            .where(Product.id.in_(product_ids), Product.supplier_id.is_(None))
            .values(
                supplier_id=supplier_id,
                lead_time_days=func.coalesce(Product.lead_time_days, lead_times[supplier_id]),
                version=Product.version + 1,
            )
            .execution_options(synchronize_session=False)
        ).rowcount
    db.commit()
    db.expire_all()
    return assigned


def _plan_assignment(run: _Run) -> None:
    def assign(at: datetime) -> None:
        run.result["products_assigned"] += assign_default_suppliers(run.db)

    run.schedule(run.at(41, 8), assign)


def _purchase_order_exists(db: Session, note: str) -> bool:
    return db.scalar(select(PurchaseOrder.id).where(PurchaseOrder.note == note).limit(1)) is not None


def _line_ids(db: Session, order_id: int, quantities: dict[str, int]) -> list[ReceiveLine]:
    rows = db.execute(
        select(PurchaseOrderLine.id, Product.sku)
        .join(Product, Product.id == PurchaseOrderLine.product_id)
        .where(PurchaseOrderLine.purchase_order_id == order_id)
    ).all()
    return [ReceiveLine(line_id=line_id, quantity=quantities[sku]) for line_id, sku in rows if sku in quantities]


def _plan_purchase_orders(run: _Run) -> None:
    for spec in PURCHASE_ORDERS:
        note = marked(spec.note)
        if _purchase_order_exists(run.db, note):
            continue
        state: dict[str, int] = {}

        def create(at: datetime, spec: DemoPurchaseOrder = spec, note: str = note, state: dict = state) -> None:
            supplier = run.supplier(spec.supplier)
            products = [(run.product(sku), qty) for sku, qty in spec.lines.items()]
            if supplier is None or not supplier.is_active or any(p is None for p, _ in products):
                return
            data = PurchaseOrderRequest(
                supplier_id=supplier.id,
                expected_date=run.now.date() + timedelta(days=spec.expected) if spec.expected is not None else None,
                note=note,
                lines=[PurchaseOrderLineRequest(product_id=p.id, quantity=qty) for p, qty in products],
            )
            with _dated(run.db, at):
                state["id"] = PurchaseOrderService(run.db).create(run.admin, data).id
            run.result["purchase_orders_created"] += 1

        run.schedule(run.at(spec.days_ago, spec.hour), create)
        for step in spec.steps:

            def act(at: datetime, step: Step = step, spec: DemoPurchaseOrder = spec, state: dict = state) -> None:
                order_id = state.get("id")
                if order_id is None:
                    return
                service = PurchaseOrderService(run.db)
                with _dated(run.db, at):
                    values: dict = {"updated_at": at}
                    if step.action == "send":
                        service.send(run.admin, order_id)
                        values |= {
                            "order_date": at.date(),
                            "sent_at": at,
                            "expected_date": run.now.date() + timedelta(days=step.expected),
                        }
                    elif step.action == "receive":
                        lines = _line_ids(run.db, order_id, step.lines) if step.lines else None
                        detail = service.receive(run.warehouse, order_id, ReceiveRequest(lines=lines))
                        if detail.status == PurchaseOrderStatus.RECEIVED:
                            values["received_at"] = at
                    elif step.action == "cancel":
                        service.cancel(run.admin, order_id)
                        values["cancelled_at"] = at
                    elif step.action == "update":
                        order = service.detail(order_id)
                        quantities = {**spec.lines, **step.lines}
                        data = PurchaseOrderRequest(
                            supplier_id=order.supplier.id,
                            expected_date=order.expected_date,
                            note=order.note,
                            lines=[
                                PurchaseOrderLineRequest(product_id=run.product(sku).id, quantity=qty)
                                for sku, qty in quantities.items()
                            ],
                        )
                        service.update(run.admin, order_id, data)
                    _set(run.db, PurchaseOrder, order_id, **values)

            run.schedule(run.at(step.days_ago, step.hour, step.minute), act)


def _plan_stock_counts(run: _Run) -> None:
    for spec in STOCK_COUNTS:
        note = marked(spec.note)
        if run.db.scalar(select(StockCount.id).where(StockCount.note == note).limit(1)) is not None:
            continue

        def count(at: datetime, spec: DemoStockCount = spec, note: str = note) -> None:
            products = [(run.product(sku), diff) for sku, diff in spec.differences.items()]
            products = [(p, diff) for p, diff in products if p is not None and p.is_active]
            if not products:
                return
            service = StockCountService(run.db)
            with _dated(run.db, at):
                count_id = service.create(run.warehouse, StockCountCreate(note=note)).id
            run.result["stock_counts_created"] += 1
            with _dated(run.db, at + timedelta(hours=1, minutes=30)):
                reserved = StockCountRepository(run.db).reserved_quantities([p.id for p, _ in products])
                for product, difference in products:
                    run.db.refresh(product)
                    held = reserved.get(product.id, 0)
                    counted = max(held, product.stock + held + difference)
                    service.upsert_line(count_id, StockCountLineBody(product_id=product.id, counted_qty=counted))
            if spec.completed_hour is not None:
                completed_at = at.replace(hour=spec.completed_hour, minute=30)
                with _dated(run.db, completed_at):
                    service.complete(run.warehouse, count_id)
                    _set(run.db, StockCount, count_id, completed_at=completed_at)

        run.schedule(run.at(spec.days_ago, spec.hour), count)


def _plan_recommendations(run: _Run) -> None:
    if run.db.scalar(select(StockRecommendation.id).limit(1)) is not None:
        return
    generated: dict[str, bool] = {}

    def generate(at: datetime) -> None:
        with _dated(run.db, at):
            response = RecommendationService(run.db).generate(actor=run.admin)
        run.result["recommendations_created"] += response.created
        generated["done"] = True

    def approve(at: datetime) -> None:
        product = run.product(APPROVED_RECOMMENDATION_SKU)
        if not generated or product is None:
            return
        rec_id = run.db.scalar(
            select(StockRecommendation.id).where(
                StockRecommendation.product_id == product.id,
                StockRecommendation.status == RecommendationStatus.PENDING.value,
            )
        )
        if rec_id is None or product.supplier_id is None:
            return
        with _dated(run.db, at):
            payload = RecommendationDecisionRequest(action="approve", note=APPROVAL_NOTE)
            response = RecommendationService(run.db).decide(run.admin, rec_id, payload)
            _set(run.db, StockRecommendation, rec_id, decided_at=at)
        run.result["purchase_orders_created"] += response.drafts_created

    run.schedule(run.at(*RECOMMENDATIONS_AT), generate)
    run.schedule(run.at(*APPROVAL_AT), approve)


def _plan_audit_actions(run: _Run) -> None:
    product = run.product(PRICE_CHANGE_SKU)
    if product is not None and not _audit_exists(
        run.db, AuditEvent.PRODUCT_PRICE_CHANGED, entity_type="product", entity_id=product.id
    ):

        def change_price(at: datetime) -> None:
            run.db.refresh(product)
            if product.sale_price == PRICE_CHANGE_SALE_PRICE:
                return
            data = ProductUpdateRequest(
                sku=product.sku,
                name=product.name,
                category_id=product.category_id,
                sale_price=PRICE_CHANGE_SALE_PRICE,
                cost_price=product.cost_price,
                min_stock=product.min_stock,
                supplier_id=product.supplier_id,
                lead_time_days=product.lead_time_days,
                description=product.description,
                image_url=product.image_url,
                is_active=product.is_active,
            )
            with _dated(run.db, at):
                ProductService(run.db).update(run.admin, product.id, data)
            run.result["audit_actions"] += 1

        run.schedule(run.at(*PRICE_CHANGE_AT), change_price)

    if run.warehouse.role == UserRole.WAREHOUSE and not _audit_exists(
        run.db, AuditEvent.ROLE_CHANGED, entity_type="user", entity_id=run.warehouse.id
    ):
        for moment, role in ROLE_CHANGES:

            def change_role(at: datetime, role: UserRole = role) -> None:
                with _dated(run.db, at):
                    UserService(run.db).set_role(run.admin, run.warehouse.id, role)
                run.result["audit_actions"] += 1

            run.schedule(run.at(*moment), change_role)

    if not _audit_exists(run.db, AuditEvent.LOGIN_FAILED, entity_label=ADMIN_EMAIL):

        def failed_login(at: datetime) -> None:
            with _dated(run.db, at):
                try:
                    AuthService(run.db).login(
                        LoginRequest(email=ADMIN_EMAIL, password="yanlis-sifre-denemesi"), FAILED_LOGIN_IP
                    )
                except UnauthorizedError:
                    pass
            run.result["audit_actions"] += 1

        run.schedule(run.at(*FAILED_LOGIN_AT), failed_login)


def calibrate_olist_thresholds(db: Session) -> int:
    """Olist ürünlerinin min_stock değerini satış adedine göre ayarlar; değişen ürün sayısını döndürür.

    Eşik = iptal edilmemiş siparişlerdeki toplam adet // OLIST_THRESHOLD_DIVISOR. Hiç satmamış ya da az satmış
    ürünlerde eşik 0 olur ve bu ürünler kritik stok ile öneri listelerine girmez. Tekrar çalıştırılabilir.
    """
    sold = (
        select(func.coalesce(func.sum(OrderItem.quantity), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(OrderItem.product_id == Product.id, Order.status != OrderStatus.CANCELLED)
        .scalar_subquery()
    )
    threshold = sold // OLIST_THRESHOLD_DIVISOR
    changed = db.execute(
        update(Product)
        .where(Product.source == RecordSource.OLIST, Product.min_stock != threshold)
        .values(min_stock=threshold)
        .execution_options(synchronize_session=False)
    ).rowcount
    db.commit()
    return changed


def seed_modules(db: Session) -> dict[str, int]:
    """Tedarikçi, satın alma, sayım, öneri, bildirim ve denetim demo verisini servislerle yükler.

    Servisler her adımda commit eder. Sonuç: yeni oluşturulan kayıt sayıları.
    """
    result = {
        "thresholds_calibrated": 0,
        "suppliers_created": 0,
        "products_assigned": 0,
        "purchase_orders_created": 0,
        "stock_counts_created": 0,
        "recommendations_created": 0,
        "late_purchase_notifications": 0,
        "audit_actions": 0,
    }
    admin = db.scalar(select(User).where(User.email == ADMIN_EMAIL))
    warehouse = db.scalar(select(User).where(User.email == WAREHOUSE_EMAIL))
    if admin is None or warehouse is None:
        return result

    result["thresholds_calibrated"] = calibrate_olist_thresholds(db)
    run = _Run(db=db, admin=admin, warehouse=warehouse, now=clock.now(), result=result)
    _plan_suppliers(run)
    _plan_assignment(run)
    _plan_purchase_orders(run)
    _plan_stock_counts(run)
    _plan_recommendations(run)
    _plan_audit_actions(run)
    for at, _, action in sorted(run.events, key=lambda event: event[:2]):
        action(at)

    _, created = notify_late_purchase_orders(db)
    result["late_purchase_notifications"] = created
    return result
