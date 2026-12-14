"""Uygulama içi bildirimler (PBI-51, FR-25): üreticiler ve personelin bildirim kutusu.

Bildirimler alıcı başına satır olarak yazılır; okundu işareti kişiseldir. Üç tür vardır:

- critical_stock: bir stok hareketi ürünü kritik eşiğin altına indirdiğinde (eşik ≤ önceki stok, yeni stok <
  eşik) stok defterinden, hareketle aynı işlemde üretilir. Hareket geri alınırsa bildirim de yazılmaz. Ürün
  yeniden eşiğe ulaşınca o ürünün okunmamış kritik stok bildirimleri okundu sayılır (durum çözüldü).
- purchase_order_late: beklenen teslim tarihi geçmiş, teslim beklenen satın alma siparişleri için
  python -m app.notifications komutuyla (cron) üretilir. Her kullanıcıya sipariş başına bir kez bildirilir.
- recommendation_pending: onay bekleyen stok önerileri; öneri üretimi (PBI-46) notify_recommendation_pending'i
  önerileri oluşturduğu işlemde bir kez çağırır (üretim başına tek özet bildirim).

Aynı kayıt için kullanıcı başına tek okunmamış bildirim olur; durum sürdükçe yeni bildirim üretilmez.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import NotFoundError
from app.models import NotificationType, Product, User, UserRole
from app.repositories.notification_repository import NotificationRepository
from app.repositories.purchasing_repository import PurchaseOrderRepository
from app.schemas.catalog import critical_threshold
from app.schemas.common import Page, PageParams
from app.schemas.notification import NotificationOut

STAFF = (UserRole.ADMIN, UserRole.WAREHOUSE)
RECOMMENDATION_ROUTE = "/stock/recommendations"


# --- Üreticiler ---


def on_stock_change(db: Session, product: Product, previous_stock: int, new_stock: int) -> None:
    """Stok defteri her hareketten sonra çağırır (apply_movement); yalnızca eşik geçişlerinde sorgu çalışır."""
    threshold = critical_threshold(product)
    if threshold <= 0:
        return
    repository = NotificationRepository(db)
    if new_stock < threshold <= previous_stock and product.is_active:
        body = "Stok tükendi." if new_stock == 0 else f"Stok {new_stock} adede düştü; kritik eşik {threshold}."
        repository.add_for_roles(
            STAFF,
            type=NotificationType.CRITICAL_STOCK,
            entity_type="product",
            entity_id=product.id,
            title=f"Kritik stok: {product.name} ({product.sku})",
            body=body,
            link=f"/products/{product.id}",
        )
    elif previous_stock < threshold <= new_stock:
        repository.resolve(
            type=NotificationType.CRITICAL_STOCK, entity_type="product", entity_id=product.id, at=datetime.now(UTC)
        )


def notify_recommendation_pending(
    db: Session,
    *,
    count: int,
    first_recommendation_id: int | None,
    link: str = RECOMMENDATION_ROUTE,
) -> int:
    """Bir öneri üretiminde oluşan yeni önerileri yöneticilere tek özet bildirimle duyurur.

    Öneri başına değil, üretim başına bir bildirim yazılır; kayıt üretimin ilk yeni önerisidir
    (entity_type "recommendation_run"), böylece aynı üretim iki kez bildirilmez. Yeni öneri yoksa bildirim
    yazılmaz. Commit çağıranın işidir. Eklenen bildirim sayısını döner.
    """
    if count <= 0 or first_recommendation_id is None:
        return 0
    return NotificationRepository(db).add_for_roles(
        (UserRole.ADMIN,),
        type=NotificationType.RECOMMENDATION_PENDING,
        entity_type="recommendation_run",
        entity_id=first_recommendation_id,
        title=f"{count} yeni stok önerisi onay bekliyor",
        body="Öneriler Stok Önerileri ekranında kararınızı bekliyor.",
        link=link,
    )


def notify_late_purchase_orders(db: Session, today: date | None = None) -> tuple[int, int]:
    """Beklenen tarihi geçmiş, teslim beklenen siparişleri personele bildirir ve commit eder.

    Her kullanıcıya sipariş başına bir kez bildirilir (okunduktan sonra da tekrar edilmez). (geciken sipariş
    sayısı, eklenen bildirim sayısı) döner.
    """
    today = today or clock.now().date()
    late = PurchaseOrderRepository(db).late(today)
    repository = NotificationRepository(db)
    created = 0
    for order in late:
        days = (today - order.expected_date).days
        created += repository.add_for_roles(
            STAFF,
            type=NotificationType.PURCHASE_ORDER_LATE,
            entity_type="purchase_order",
            entity_id=order.id,
            title=f"Geciken satın alma: {order.code}",
            body=f"{order.supplier.name} siparişinin beklenen teslim tarihi {days} gün geçti.",
            link=f"/purchase-orders/{order.id}",
            once=True,
        )
    db.commit()
    return len(late), created


# --- Bildirim kutusu ---


class NotificationService:
    def __init__(self, db: Session):
        self.db = db
        self.notifications = NotificationRepository(db)

    def list(self, user: User, page: PageParams, *, unread: bool) -> Page[NotificationOut]:
        items, total = self.notifications.list(user.id, unread=unread, offset=page.offset, limit=page.page_size)
        return Page[NotificationOut](
            items=[NotificationOut.model_validate(n) for n in items],
            total=total,
            page=page.page,
            page_size=page.page_size,
        )

    def unread_count(self, user: User) -> int:
        return self.notifications.unread_count(user.id)

    def mark_read(self, user: User, notification_id: int) -> NotificationOut:
        notification = self.notifications.get_own(user.id, notification_id)
        if notification is None:
            raise NotFoundError("Bildirim bulunamadı.")
        if notification.read_at is None:
            notification.read_at = datetime.now(UTC)
            self.db.commit()
        return NotificationOut.model_validate(notification)

    def mark_all_read(self, user: User) -> int:
        count = self.notifications.mark_all_read(user.id, datetime.now(UTC))
        self.db.commit()
        return count
