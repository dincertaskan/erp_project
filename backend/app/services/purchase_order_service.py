"""Satın alma siparişleri (PBI-48).

Yaşam döngüsü: taslak (draft) → sipariş verildi (ordered) → kısmen teslim alındı (partially_received) →
teslim alındı (received). Taslak, sipariş verilmiş ya da kısmen teslim alınmış sipariş iptal edilebilir
(cancelled); teslim alınmış miktarlar stokta kalır.

Teslim alınan miktarlar stok defterinden (stock_ledger) "purchase_in" hareketiyle stoğa işlenir. Sipariş
satırı kilitlenir (SELECT ... FOR UPDATE), ardından ürünler lock_products ile kilitlenir; aynı siparişi
eşzamanlı teslim almaya çalışan ikinci istek ilkinin commit'ini bekler ve kalan miktarı görür. Bu yüzden aynı
miktar iki kez stoğa girmez: tamamı teslim alınmış sipariş tekrar teslim alınamaz (409).

Öneri ekranının (PBI-46) kullanacağı giriş noktası create_drafts'tır: (ürün, miktar) listesinden ürünlerin
varsayılan tedarikçisine göre gruplanmış taslaklar üretir.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core import clock
from app.core.config import settings
from app.core.errors import AppError, ConflictError, NotFoundError
from app.models import (
    OPEN_PURCHASE_ORDER_STATUSES,
    AuditEvent,
    Product,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderStatus,
    PurchaseOrderStatusHistory,
    StockMovementType,
    Supplier,
    User,
)
from app.repositories.purchasing_repository import PurchaseOrderRepository, SupplierRepository
from app.schemas.catalog import SupplierRef, UserRef
from app.schemas.common import Page, PageParams
from app.schemas.purchasing import (
    DraftItem,
    DraftsResult,
    PurchaseOrderDetail,
    PurchaseOrderHistoryOut,
    PurchaseOrderLineOut,
    PurchaseOrderLineRequest,
    PurchaseOrderListItem,
    PurchaseOrderRequest,
    ReceiveRequest,
)
from app.schemas.stock import ProductRef
from app.services import audit
from app.services.stock_ledger import apply_movement, commit_stock_changes, lock_products, with_retry

ENTITY = "purchase_order"
RECEIPT_DESCRIPTION = "Satın alma siparişi"
CANCELLABLE = (PurchaseOrderStatus.DRAFT, *OPEN_PURCHASE_ORDER_STATUSES)


def today() -> date:
    return clock.now().date()


def is_late(order: PurchaseOrder, on: date) -> bool:
    return order.status in OPEN_PURCHASE_ORDER_STATUSES and order.expected_date is not None and order.expected_date < on


def lead_time(products: Iterable[Product]) -> int:
    """Siparişin tedarik süresi: satırlardaki en uzun süre; süresi girilmemiş ürün için REORDER_LEAD_TIME_DAYS."""
    default = settings.REORDER_LEAD_TIME_DAYS
    return max((p.lead_time_days if p.lead_time_days is not None else default) for p in products)


def _line_total(line: PurchaseOrderLine) -> Decimal:
    return (line.unit_cost * line.quantity).quantize(Decimal("0.01"))


def _audit_snapshot(order: PurchaseOrder) -> dict:
    """Taslağın denetim günlüğüne yazılan özeti: düzenlemeden önce ve sonra karşılaştırılır."""
    return {
        "supplier": order.supplier.name,
        "expected_date": order.expected_date.isoformat() if order.expected_date else None,
        "line_count": len(order.lines),
        "total_cost": sum((_line_total(line) for line in order.lines), Decimal("0.00")),
    }


def _summary(order: PurchaseOrder, line_count: int, total_cost: Decimal, on: date) -> dict:
    return {
        "id": order.id,
        "code": order.code,
        "status": order.status,
        "supplier": SupplierRef.model_validate(order.supplier),
        "order_date": order.order_date,
        "expected_date": order.expected_date,
        "is_late": is_late(order, on),
        "line_count": line_count,
        "total_cost": total_cost,
        "created_at": order.created_at,
    }


def detail_out(order: PurchaseOrder) -> PurchaseOrderDetail:
    lines = [
        PurchaseOrderLineOut(
            id=line.id,
            product=ProductRef.model_validate(line.product),
            quantity=line.quantity,
            unit_cost=line.unit_cost,
            line_total=_line_total(line),
            received_qty=line.received_qty,
            remaining_qty=line.quantity - line.received_qty,
        )
        for line in order.lines
    ]
    history = [
        PurchaseOrderHistoryOut(
            from_status=entry.from_status,
            to_status=entry.to_status,
            changed_by=UserRef.model_validate(entry.changed_by) if entry.changed_by else None,
            changed_at=entry.changed_at,
        )
        for entry in order.history
    ]
    return PurchaseOrderDetail(
        **_summary(order, len(lines), sum((line.line_total for line in lines), Decimal("0.00")), today()),
        note=order.note,
        created_by=UserRef.model_validate(order.created_by) if order.created_by else None,
        sent_at=order.sent_at,
        received_at=order.received_at,
        cancelled_at=order.cancelled_at,
        lines=lines,
        history=history,
    )


class PurchaseOrderService:
    def __init__(self, db: Session):
        self.db = db
        self.orders = PurchaseOrderRepository(db)
        self.suppliers = SupplierRepository(db)

    # --- Okuma ---

    def list(
        self,
        page: PageParams,
        *,
        statuses: list[PurchaseOrderStatus],
        supplier_id: int | None,
        search: str | None,
        late: bool,
        product_id: int | None = None,
    ) -> Page[PurchaseOrderListItem]:
        on = today()
        rows, total = self.orders.list(
            statuses=statuses,
            supplier_id=supplier_id,
            search=search,
            late_on=on if late else None,
            product_id=product_id,
            offset=page.offset,
            limit=page.page_size,
        )
        items = [PurchaseOrderListItem(**_summary(order, lines, cost, on)) for order, lines, cost in rows]
        return Page[PurchaseOrderListItem](items=items, total=total, page=page.page, page_size=page.page_size)

    def detail(self, order_id: int) -> PurchaseOrderDetail:
        order = self.orders.get(order_id)
        if order is None:
            raise NotFoundError("Satın alma siparişi bulunamadı.")
        return detail_out(order)

    # --- Taslak ---

    def _active_supplier(self, supplier_id: int) -> Supplier:
        supplier = self.suppliers.get(supplier_id)
        if supplier is None:
            raise AppError(
                "Tedarikçi bulunamadı.",
                code="SUPPLIER_NOT_FOUND",
                details=[{"field": "supplier_id", "message": "Tedarikçi bulunamadı."}],
            )
        if not supplier.is_active:
            raise AppError(
                "Pasif tedarikçiye sipariş verilemez.",
                code="SUPPLIER_INACTIVE",
                details=[{"field": "supplier_id", "message": "Pasif tedarikçiye sipariş verilemez."}],
            )
        return supplier

    def _line_products(self, lines: list[PurchaseOrderLineRequest]) -> dict[int, Product]:
        products = self.orders.products([line.product_id for line in lines])
        missing = sorted({line.product_id for line in lines} - products.keys())
        if missing:
            raise NotFoundError("Ürün bulunamadı.", details={"product_ids": missing})
        inactive = [p.sku for p in products.values() if not p.is_active]
        if inactive:
            raise AppError(f"Pasif ürün siparişe eklenemez: {', '.join(sorted(inactive))}.", code="PRODUCT_INACTIVE")
        return products

    @staticmethod
    def _check_expected_date(expected: date | None) -> None:
        if expected is not None and expected < today():
            message = "Beklenen teslim tarihi geçmişte olamaz."
            raise AppError(
                message, code="INVALID_EXPECTED_DATE", details=[{"field": "expected_date", "message": message}]
            )

    def _new_order(self, actor: User, supplier: Supplier, note: str | None, expected: date | None) -> PurchaseOrder:
        return PurchaseOrder(
            supplier=supplier,
            status=PurchaseOrderStatus.DRAFT,
            note=note,
            expected_date=expected,
            created_by_id=actor.id,
            history=[PurchaseOrderStatusHistory(to_status=PurchaseOrderStatus.DRAFT, changed_by_id=actor.id)],
        )

    def _store_new(self, actor: User, order: PurchaseOrder) -> None:
        # Kod commit'e en yakın anda alınır: sayaç satırının kilidi kısa sürer (bkz. OrderRepository.next_code).
        order.code = self.orders.next_code(clock.now().year)
        self.db.add(order)
        self.db.flush()
        audit.record(
            self.db,
            AuditEvent.PURCHASE_ORDER_CREATED,
            actor=actor,
            entity_type=ENTITY,
            entity_id=order.id,
            entity_label=order.code,
            new={
                "supplier": order.supplier.name,
                "line_count": len(order.lines),
                "total_cost": sum((_line_total(line) for line in order.lines), Decimal("0.00")),
            },
        )

    def create(self, actor: User, data: PurchaseOrderRequest) -> PurchaseOrderDetail:
        supplier = self._active_supplier(data.supplier_id)
        products = self._line_products(data.lines)
        self._check_expected_date(data.expected_date)
        order = self._new_order(actor, supplier, data.note, data.expected_date)
        for line in data.lines:
            product = products[line.product_id]
            order.lines.append(
                PurchaseOrderLine(
                    product=product,
                    quantity=line.quantity,
                    unit_cost=line.unit_cost if line.unit_cost is not None else product.cost_price,
                )
            )
        self._store_new(actor, order)
        self.db.commit()
        return self.detail(order.id)

    def create_drafts(
        self, actor: User, items: list[DraftItem], note: str | None = None, *, commit: bool = True
    ) -> DraftsResult:
        """(ürün, miktar) listesinden, ürünlerin varsayılan tedarikçisine göre gruplanmış taslak siparişler.

        Öneri ekranı (PBI-46) onaylanan önerileri buraya verir; kritik stok sayfası da aynı uçtan taslak üretir.
        Aynı ürün birden çok kez verilirse miktarlar toplanır. Varsayılan tedarikçisi olmayan, tedarikçisi pasif
        olan ya da kendisi pasif olan ürünler taslağa eklenmez, skipped içinde döner. Hiç taslak oluşmazsa 400.
        Birim maliyet ürünün maliyet fiyatıdır. commit=False ise taslaklar yalnızca flush edilir; çağıran kendi
        değişiklikleriyle (öneri kararı ve denetim kaydı gibi) tek işlemde commit eder.
        """
        quantities: dict[int, int] = {}
        for item in items:
            quantities[item.product_id] = quantities.get(item.product_id, 0) + item.quantity
        products = self.orders.products(quantities.keys())
        missing = sorted(quantities.keys() - products.keys())
        if missing:
            raise NotFoundError("Ürün bulunamadı.", details={"product_ids": missing})

        groups: dict[int, list[Product]] = {}
        skipped: list[Product] = []
        for product in sorted(products.values(), key=lambda p: p.id):
            supplier = product.supplier
            if supplier is None or not supplier.is_active or not product.is_active:
                skipped.append(product)
            else:
                groups.setdefault(supplier.id, []).append(product)
        skipped_refs = [ProductRef.model_validate(p) for p in skipped]
        if not groups:
            raise AppError(
                "Seçilen ürünlerin aktif bir varsayılan tedarikçisi yok; taslak oluşturulamadı. "
                "Ürün kartında tedarikçi seçin.",
                code="NO_DEFAULT_SUPPLIER",
                details=[ref.model_dump() for ref in skipped_refs],
            )

        created: list[PurchaseOrder] = []
        for supplier_id in sorted(groups):
            group = groups[supplier_id]
            order = self._new_order(actor, group[0].supplier, note, None)
            for product in group:
                order.lines.append(
                    PurchaseOrderLine(product=product, quantity=quantities[product.id], unit_cost=product.cost_price)
                )
            self._store_new(actor, order)
            created.append(order)
        if commit:
            self.db.commit()
        return DraftsResult(orders=[self.detail(order.id) for order in created], skipped=skipped_refs)

    def _lock(self, order_id: int) -> PurchaseOrder:
        order = self.orders.lock(order_id)
        if order is None:
            raise NotFoundError("Satın alma siparişi bulunamadı.")
        return order

    def _lock_draft(self, order_id: int) -> PurchaseOrder:
        order = self._lock(order_id)
        if order.status != PurchaseOrderStatus.DRAFT:
            raise ConflictError("Yalnızca taslak sipariş değiştirilebilir.", code="PURCHASE_ORDER_NOT_DRAFT")
        return order

    def update(self, actor: User, order_id: int, data: PurchaseOrderRequest) -> PurchaseOrderDetail:
        order = self._lock_draft(order_id)
        old = _audit_snapshot(order)
        if data.supplier_id != order.supplier_id:
            order.supplier = self._active_supplier(data.supplier_id)
        products = self._line_products(data.lines)
        self._check_expected_date(data.expected_date)
        order.note = data.note
        order.expected_date = data.expected_date
        # Satırlar yerinde güncellenir: aynı ürünün satırını silip yeniden eklemek (sipariş, ürün) tekilliğine takılır.
        wanted = {line.product_id: line for line in data.lines}
        for line in list(order.lines):
            if line.product_id not in wanted:
                order.lines.remove(line)
        existing = {line.product_id: line for line in order.lines}
        for product_id, line_data in wanted.items():
            product = products[product_id]
            unit_cost = line_data.unit_cost if line_data.unit_cost is not None else product.cost_price
            line = existing.get(product_id)
            if line is None:
                order.lines.append(PurchaseOrderLine(product=product, quantity=line_data.quantity, unit_cost=unit_cost))
            else:
                line.quantity = line_data.quantity
                line.unit_cost = unit_cost
        new = _audit_snapshot(order)
        if new != old:
            audit.record(
                self.db,
                AuditEvent.PURCHASE_ORDER_UPDATED,
                actor=actor,
                entity_type=ENTITY,
                entity_id=order.id,
                entity_label=order.code,
                old=old,
                new=new,
            )
        self.db.commit()
        return self.detail(order.id)

    # --- Durum geçişleri ---

    def _transition(self, actor: User, order: PurchaseOrder, status: PurchaseOrderStatus) -> None:
        order.history.append(
            PurchaseOrderStatusHistory(from_status=order.status, to_status=status, changed_by_id=actor.id)
        )
        order.status = status

    def send(self, actor: User, order_id: int) -> PurchaseOrderDetail:
        """Taslağı tedarikçiye verilmiş sayar. Beklenen tarih boşsa sipariş günü + tedarik süresidir."""
        order = self._lock_draft(order_id)
        supplier = self.suppliers.get(order.supplier_id)
        if supplier is None or not supplier.is_active:
            raise AppError("Pasif tedarikçiye sipariş verilemez.", code="SUPPLIER_INACTIVE")
        order_date = today()
        products = self.orders.products([line.product_id for line in order.lines])
        order.order_date = order_date
        if order.expected_date is None or order.expected_date < order_date:
            order.expected_date = order_date + timedelta(days=lead_time(products.values()))
        order.sent_at = datetime.now(UTC)
        self._transition(actor, order, PurchaseOrderStatus.ORDERED)
        audit.record(
            self.db,
            AuditEvent.PURCHASE_ORDER_SENT,
            actor=actor,
            entity_type=ENTITY,
            entity_id=order.id,
            entity_label=order.code,
            new={"order_date": order.order_date.isoformat(), "expected_date": order.expected_date.isoformat()},
        )
        self.db.commit()
        return self.detail(order.id)

    def cancel(self, actor: User, order_id: int) -> PurchaseOrderDetail:
        order = self._lock(order_id)
        if order.status not in CANCELLABLE:
            raise ConflictError(
                "Teslim alınmış ya da iptal edilmiş sipariş iptal edilemez.", code="PURCHASE_ORDER_CLOSED"
            )
        old_status = order.status
        order.cancelled_at = datetime.now(UTC)
        self._transition(actor, order, PurchaseOrderStatus.CANCELLED)
        audit.record(
            self.db,
            AuditEvent.PURCHASE_ORDER_CANCELLED,
            actor=actor,
            entity_type=ENTITY,
            entity_id=order.id,
            entity_label=order.code,
            old={"status": old_status.value},
            new={"status": PurchaseOrderStatus.CANCELLED.value},
        )
        self.db.commit()
        return self.detail(order.id)

    # --- Teslim alma ---

    def receive(self, actor: User, order_id: int, data: ReceiveRequest) -> PurchaseOrderDetail:
        with_retry(self.db, lambda: self._receive(actor, order_id, data))
        return self.detail(order_id)

    def _receive(self, actor: User, order_id: int, data: ReceiveRequest) -> None:
        order = self._lock(order_id)
        if order.status == PurchaseOrderStatus.RECEIVED:
            raise ConflictError("Bu sipariş zaten teslim alındı.", code="PURCHASE_ORDER_ALREADY_RECEIVED")
        if order.status not in OPEN_PURCHASE_ORDER_STATUSES:
            raise ConflictError(
                "Yalnızca sipariş verilmiş satın alma siparişi teslim alınabilir.", code="PURCHASE_ORDER_NOT_RECEIVABLE"
            )
        quantities = self._receipt_quantities(order, data)
        lines = sorted((line for line in order.lines if line.id in quantities), key=lambda line: line.product_id)
        products = lock_products(self.db, [line.product_id for line in lines])
        received = []
        for line in lines:
            quantity = quantities[line.id]
            product = products[line.product_id]
            apply_movement(
                self.db,
                product,
                movement_type=StockMovementType.PURCHASE_IN,
                quantity=quantity,
                user_id=actor.id,
                purchase_order_id=order.id,
                description=f"{RECEIPT_DESCRIPTION} {order.code}",
            )
            line.received_qty += quantity
            received.append({"sku": product.sku, "quantity": quantity})
        complete = all(line.received_qty == line.quantity for line in order.lines)
        new_status = PurchaseOrderStatus.RECEIVED if complete else PurchaseOrderStatus.PARTIALLY_RECEIVED
        if complete:
            order.received_at = datetime.now(UTC)
        self._transition(actor, order, new_status)
        audit.record(
            self.db,
            AuditEvent.PURCHASE_ORDER_RECEIVED,
            actor=actor,
            entity_type=ENTITY,
            entity_id=order.id,
            entity_label=order.code,
            new={"status": new_status.value, "lines": received, "quantity": sum(r["quantity"] for r in received)},
        )
        commit_stock_changes(self.db)

    @staticmethod
    def _receipt_quantities(order: PurchaseOrder, data: ReceiveRequest) -> dict[int, int]:
        remaining = {line.id: line.quantity - line.received_qty for line in order.lines}
        if data.lines is None:
            return {line_id: qty for line_id, qty in remaining.items() if qty > 0}
        unknown = [line.line_id for line in data.lines if line.line_id not in remaining]
        if unknown:
            raise AppError("Satır bu siparişe ait değil.", code="PURCHASE_ORDER_LINE_NOT_FOUND", details=unknown)
        over = [
            {"line_id": line.line_id, "requested": line.quantity, "remaining": remaining[line.line_id]}
            for line in data.lines
            if line.quantity > remaining[line.line_id]
        ]
        if over:
            raise ConflictError(
                "Teslim alınan miktar kalan miktardan fazla olamaz.", code="RECEIPT_EXCEEDS_REMAINING", details=over
            )
        if not data.lines:
            raise AppError("Teslim alınacak satır seçin.", code="RECEIPT_EMPTY")
        return {line.line_id: line.quantity for line in data.lines}
