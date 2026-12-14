from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.errors import AppError, ConflictError, NotFoundError
from app.models import AuditEvent, Product, StockCount, StockCountLine, StockCountStatus, StockMovementType, User
from app.repositories.stock_count_repository import StockCountRepository
from app.schemas.catalog import UserRef
from app.schemas.common import Page, PageParams
from app.schemas.stock import ProductRef
from app.schemas.stock_count import (
    StockCountCreate,
    StockCountDetail,
    StockCountLineBody,
    StockCountLineOut,
    StockCountListItem,
)
from app.services import audit
from app.services.stock_ledger import apply_movement, commit_stock_changes, lock_products, with_retry

COUNT_ADJUSTMENT_DESCRIPTION = "Sayım düzeltmesi"


def line_out(line: StockCountLine, reserved: dict[int, int]) -> StockCountLineOut:
    """Tamamlanmış satırda saklanan değerler, taslakta güncel stok ve bekleyen siparişler kullanılır."""
    if line.system_qty is not None:
        system_qty, reserved_qty = line.system_qty, line.reserved_qty or 0
    else:
        system_qty, reserved_qty = line.product.stock, reserved.get(line.product_id, 0)
    expected_qty = system_qty + reserved_qty
    return StockCountLineOut(
        id=line.id,
        product=ProductRef.model_validate(line.product),
        counted_qty=line.counted_qty,
        system_qty=system_qty,
        reserved_qty=reserved_qty,
        expected_qty=expected_qty,
        difference=line.difference if line.difference is not None else line.counted_qty - expected_qty,
        counted_at=line.counted_at,
        movement_id=line.movement_id,
    )


def _summary_fields(count: StockCount, line_count: int, difference_count: int) -> dict:
    return {
        "id": count.id,
        "status": count.status,
        "note": count.note,
        "created_by": UserRef.model_validate(count.created_by),
        "closed_by": UserRef.model_validate(count.closed_by) if count.closed_by else None,
        "created_at": count.created_at,
        "completed_at": count.completed_at,
        "cancelled_at": count.cancelled_at,
        "line_count": line_count,
        "difference_count": difference_count,
    }


class StockCountService:
    """Stok sayımı (PBI-58): sayılan miktarlar taslak oturumda toplanır, tamamlanınca farklar stoğa işlenir."""

    def __init__(self, db: Session):
        self.db = db
        self.counts = StockCountRepository(db)

    # --- Okuma ---

    def list(self, page: PageParams, *, status: StockCountStatus | None) -> Page[StockCountListItem]:
        rows, total = self.counts.list(status=status, offset=page.offset, limit=page.page_size)
        items = [StockCountListItem(**_summary_fields(count, lines, diffs)) for count, lines, diffs in rows]
        return Page[StockCountListItem](items=items, total=total, page=page.page, page_size=page.page_size)

    def detail(self, count_id: int) -> StockCountDetail:
        count = self.counts.get(count_id)
        if count is None:
            raise NotFoundError("Sayım bulunamadı.")
        return self._detail(count)

    def _detail(self, count: StockCount) -> StockCountDetail:
        reserved = {}
        if count.status != StockCountStatus.COMPLETED:
            reserved = self.counts.reserved_quantities([line.product_id for line in count.lines])
        lines = [line_out(line, reserved) for line in count.lines]
        difference_count = sum(1 for line in lines if line.difference != 0)
        return StockCountDetail(**_summary_fields(count, len(lines), difference_count), lines=lines)

    # --- Taslak ---

    def create(self, actor: User, data: StockCountCreate) -> StockCountDetail:
        count = StockCount(status=StockCountStatus.DRAFT, note=data.note or None, created_by_id=actor.id)
        self.db.add(count)
        self.db.commit()
        return self.detail(count.id)

    def _lock_draft(self, count_id: int) -> StockCount:
        count = self.counts.lock(count_id)
        if count is None:
            raise NotFoundError("Sayım bulunamadı.")
        if count.status != StockCountStatus.DRAFT:
            raise ConflictError("Tamamlanmış ya da iptal edilmiş sayım değiştirilemez.", code="STOCK_COUNT_CLOSED")
        return count

    def upsert_line(self, count_id: int, data: StockCountLineBody) -> StockCountLineOut:
        count = self._lock_draft(count_id)
        product = self.db.get(Product, data.product_id)
        if product is None:
            raise NotFoundError("Ürün bulunamadı.")
        if not product.is_active:
            raise AppError("Pasif ürün sayıma eklenemez.", code="PRODUCT_INACTIVE")
        line = next((line for line in count.lines if line.product_id == product.id), None)
        if line is None:
            line = StockCountLine(product=product)
            count.lines.append(line)
        line.counted_qty = data.counted_qty
        line.counted_at = datetime.now(UTC)
        self.db.commit()
        return line_out(line, self.counts.reserved_quantities([product.id]))

    def delete_line(self, count_id: int, product_id: int) -> None:
        count = self._lock_draft(count_id)
        line = next((line for line in count.lines if line.product_id == product_id), None)
        if line is None:
            raise NotFoundError("Ürün bu sayımda yok.")
        count.lines.remove(line)
        self.db.commit()

    def cancel(self, actor: User, count_id: int) -> StockCountDetail:
        count = self._lock_draft(count_id)
        count.status = StockCountStatus.CANCELLED
        count.cancelled_at = datetime.now(UTC)
        count.closed_by_id = actor.id
        audit.record(
            self.db,
            AuditEvent.STOCK_COUNT_CANCELLED,
            actor=actor,
            entity_type="stock_count",
            entity_id=count.id,
            entity_label=f"Sayım #{count.id}",
            new={"line_count": len(count.lines)},
        )
        self.db.commit()
        return self.detail(count_id)

    # --- Tamamlama ---

    def complete(self, actor: User, count_id: int) -> StockCountDetail:
        with_retry(self.db, lambda: self._complete(actor, count_id))
        return self.detail(count_id)

    def _complete(self, actor: User, count_id: int) -> None:
        count = self._lock_draft(count_id)
        if not count.lines:
            raise AppError("Sayımda ürün yok. Önce sayılan miktarları girin.", code="STOCK_COUNT_EMPTY")
        # Fark, kilitlenen ürünün tamamlanma anındaki stoğuna göre hesaplanır; sayım sırasındaki satışlar da dahil.
        # Ürün kilidi aynı ürünlerin sipariş onayını ve iptal iadesini de bekletir.
        product_ids = [line.product_id for line in count.lines]
        products = lock_products(self.db, product_ids)
        reserved = self.counts.reserved_quantities(product_ids)
        lines = sorted(count.lines, key=lambda line: line.product_id)
        below = [
            {
                "product_id": line.product_id,
                "sku": products[line.product_id].sku,
                "name": products[line.product_id].name,
                "counted": line.counted_qty,
                "reserved": reserved[line.product_id],
            }
            for line in lines
            if line.counted_qty < reserved.get(line.product_id, 0)
        ]
        if below:
            raise ConflictError(
                "Onaylanmış ve henüz kargolanmamış siparişler sayılandan fazla ürün gerektiriyor: "
                + ", ".join(f"{b['sku']} (sayılan {b['counted']}, siparişlerde {b['reserved']})" for b in below)
                + ". Sayımı ve hazırlanan siparişleri kontrol edin.",
                code="STOCK_COUNT_BELOW_RESERVED",
                details=below,
            )
        net_difference = 0
        for line in lines:
            product = products[line.product_id]
            reserved_qty = reserved.get(line.product_id, 0)
            # Hazırlanan siparişlerin ürünleri hâlâ raftadır: beklenen = stok + bekleyen, yeni stok = sayılan − bekleyen
            difference = line.counted_qty - (product.stock + reserved_qty)
            line.system_qty = product.stock
            line.reserved_qty = reserved_qty
            line.difference = difference
            line.movement = None
            if difference != 0:
                line.movement = apply_movement(
                    self.db,
                    product,
                    movement_type=StockMovementType.COUNT_IN if difference > 0 else StockMovementType.COUNT_OUT,
                    quantity=abs(difference),
                    user_id=actor.id,
                    description=f"{COUNT_ADJUSTMENT_DESCRIPTION} #{count.id}",
                )
            net_difference += difference
        count.status = StockCountStatus.COMPLETED
        count.completed_at = datetime.now(UTC)
        count.closed_by_id = actor.id
        audit.record(
            self.db,
            AuditEvent.STOCK_COUNT_COMPLETED,
            actor=actor,
            entity_type="stock_count",
            entity_id=count.id,
            entity_label=f"Sayım #{count.id}",
            new={
                "line_count": len(count.lines),
                "difference_count": sum(1 for line in count.lines if line.difference),
                "net_difference": net_difference,
            },
        )
        commit_stock_changes(self.db)
