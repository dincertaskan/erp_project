"""Stok miktarını değiştiren tüm işlemlerin geçtiği tek yer (elle giriş/çıkış, sipariş onayı, iptal iadesi,
sayım düzeltmesi, satın alma teslimi).

Stratejiler (Deney 1, ayar: STOCK_STRATEGY):
- pessimistic: ürün satırları SELECT ... FOR UPDATE ile kilitlenir; eşzamanlı işlemler sırayla çalışır.
- optimistic: kilit alınmaz; UPDATE "WHERE version = ?" ile yapılır (Product.version_id_col). Araya başka bir
  yazma girdiyse commit sırasında StockConflictError oluşur ve işlem yeniden denenebilir.
- none: yalnızca deneyde referans; kilit ve sürüm kontrolü olmadan oku-kontrol et-yaz. Eşzamanlı işlemler
  birbirinin yazdığını ezebilir (fazla satış). Üretimde kullanılmaz.

pessimistic ve optimistic stratejilerinde stok hiçbir zaman eksiye düşmez. Kilitler kimlik sırasıyla
alınır, böylece çok ürünlü işlemler birbirini kilitlemez.
"""

from collections.abc import Callable, Iterable

from sqlalchemy import bindparam, insert, select, update
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.orm.attributes import set_committed_value
from sqlalchemy.orm.exc import StaleDataError

from app.core.config import settings
from app.core.errors import ConflictError, NotFoundError
from app.models import Product, StockMovement, StockMovementType
from app.repositories.demand_repository import DemandRepository
from app.services import notifications

INITIAL_STOCK_DESCRIPTION = "Başlangıç stoğu"
DECREASING = {StockMovementType.OUT, StockMovementType.ORDER_OUT, StockMovementType.COUNT_OUT}
OPTIMISTIC_ATTEMPTS = 3


class InsufficientStockError(ConflictError):
    code = "INSUFFICIENT_STOCK"

    def __init__(self, shortages: list[dict]):
        if len(shortages) == 1:
            message = f"Yetersiz stok. Mevcut: {shortages[0]['available']}."
        else:
            message = f"{len(shortages)} üründe stok yetersiz."
        super().__init__(message, details=shortages)


class StockConflictError(ConflictError):
    code = "STOCK_CONFLICT"

    def __init__(self):
        super().__init__("Stok başka bir işlemle değişti. Lütfen tekrar deneyin.")


def shortage(product: Product, requested: int) -> dict:
    return {
        "product_id": product.id,
        "sku": product.sku,
        "name": product.name,
        "requested": requested,
        "available": product.stock,
    }


def lock_products(db: Session, product_ids: Iterable[int]) -> dict[int, Product]:
    """Ürünleri stratejiye göre yükler: kötümser modda satırlar kilitlenir, iyimser modda güncel hali okunur."""
    ids = sorted(set(product_ids))
    query = select(Product).options(joinedload(Product.category)).where(Product.id.in_(ids)).order_by(Product.id)
    if settings.STOCK_STRATEGY == "pessimistic":
        query = query.with_for_update(of=Product)
    else:
        query = query.execution_options(populate_existing=True)
    found = {p.id: p for p in db.scalars(query).all()}
    missing = [i for i in ids if i not in found]
    if missing:
        raise NotFoundError("Ürün bulunamadı.", details={"product_ids": missing})
    return found


def apply_movement(
    db: Session,
    product: Product,
    *,
    movement_type: StockMovementType,
    quantity: int,
    user_id: int,
    order_id: int | None = None,
    purchase_order_id: int | None = None,
    description: str | None = None,
) -> StockMovement:
    """Ürünün stoğunu değiştirir ve hareketi kaydeder. Commit çağıranın işidir (commit_stock_changes)."""
    delta = -quantity if movement_type in DECREASING else quantity
    new_stock = product.stock + delta
    if new_stock < 0:
        raise InsufficientStockError([shortage(product, quantity)])

    movement = StockMovement(
        product_id=product.id,
        user_id=user_id,
        order_id=order_id,
        purchase_order_id=purchase_order_id,
        movement_type=movement_type,
        quantity=quantity,
        previous_stock=product.stock,
        new_stock=new_stock,
        description=description,
    )
    if settings.STOCK_STRATEGY == "none":
        # Deney 1 referansı: okunan değer üzerine sürüm kontrolsüz yazılır (kayıp güncelleme mümkündür).
        db.execute(update(Product).where(Product.id == product.id).values(stock=new_stock))
        set_committed_value(product, "stock", new_stock)
    else:
        product.stock = new_stock
    db.add(movement)
    if delta > 0 and new_stock > 0:
        # Stoğa gelince haber ver (PBI-54): stoğu artıran her işlem açık talepleri aynı işlemde bildirir.
        DemandRepository(db).mark_notified(product.id)
    # Bildirim merkezi (PBI-51): kritik eşiğin altına inişte personele bildirim, eşiğe dönüşte çözülme.
    # Hareketle aynı işlemde yazılır; hareket geri alınırsa bildirim de yazılmaz.
    notifications.on_stock_change(db, product, movement.previous_stock, new_stock)
    return movement


def record_initial_stock(db: Session, product: Product, quantity: int, *, user_id: int) -> StockMovement | None:
    """Yeni ürünün başlangıç stoğunu giriş hareketi olarak yazar. Ürün stoğu 0 ile eklenmiş ve flush edilmiş olmalı."""
    if quantity <= 0:
        return None
    return apply_movement(
        db,
        product,
        movement_type=StockMovementType.IN,
        quantity=quantity,
        user_id=user_id,
        description=INITIAL_STOCK_DESCRIPTION,
    )


def record_initial_stocks(db: Session, quantities: dict[int, int], *, user_id: int) -> int:
    """Toplu aktarım için record_initial_stock'un karşılığı: ürün başına tek tek yükleme yapmadan, toplu UPDATE ve
    INSERT ile yazar. Yalnızca aynı işlemde stoğu 0 ile eklenmiş (başka işlemlerin göremediği) ürünler içindir.
    Yazılan hareket sayısını döner."""
    rows = [{"pid": product_id, "qty": quantity} for product_id, quantity in quantities.items() if quantity > 0]
    if not rows:
        return 0
    table = Product.__table__
    db.execute(
        update(table)
        .where(table.c.id == bindparam("pid"), table.c.stock == 0)
        .values(stock=bindparam("qty"), version=table.c.version + 1),
        rows,
    )
    db.execute(
        insert(StockMovement),
        [
            {
                "product_id": row["pid"],
                "user_id": user_id,
                "movement_type": StockMovementType.IN,
                "quantity": row["qty"],
                "previous_stock": 0,
                "new_stock": row["qty"],
                "description": INITIAL_STOCK_DESCRIPTION,
            }
            for row in rows
        ],
    )
    return len(rows)


def flush_stock_changes(db: Session) -> None:
    """commit_stock_changes gibi, ama işlemi bitirmez: aynı işlemde devam eden yazmalardan önce çağrılır."""
    try:
        db.flush()
    except StaleDataError as exc:
        db.rollback()
        raise StockConflictError() from exc


def commit_stock_changes(db: Session) -> None:
    """İyimser modda araya giren bir yazma StockConflictError'a dönüşür."""
    try:
        db.commit()
    except StaleDataError as exc:
        db.rollback()
        raise StockConflictError() from exc


def with_retry[T](db: Session, operation: Callable[[], T]) -> T:
    """İyimser modda çakışan işlemi birkaç kez yeniden dener; kötümser modda tek sefer çalışır.

    Hata olursa işlem burada geri alınır: satır kilitleri hata yanıtını ve oturumun kapanmasını beklemeden
    bırakılır. Oturumu get_db kapatır ve FastAPI bunu iş parçacığı havuzunda yapar; aynı ürünü bekleyen istekler
    havuzu doldurmuşsa kapanış sıra bulamaz, kilit bırakılmaz ve istekler birbirini bekleyerek takılır.
    """
    attempts = OPTIMISTIC_ATTEMPTS if settings.STOCK_STRATEGY == "optimistic" else 1
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except StockConflictError:
            if attempt == attempts:
                raise
            db.expire_all()
        except BaseException:
            db.rollback()
            raise
    raise AssertionError("unreachable")
