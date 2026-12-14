"""Bugünkü üretim kuralına uymayan bekleyen önerileri temizler (python -m app.recommendations cleanup).

Komut, eski üretimin bıraktığı kayıtlar için yazıldı: eski üretim ürünün stoğunu okuyamadığı için her basışta her
aktif ürüne bekleyen öneri ve her öneri için yöneticilere ayrı bildirim yazıyordu; bekleyen öneri kontrolü de yoktu.
Ancak kurallar kaydın ne zaman oluştuğuna bakmaz: artık kurala uymayan bekleyen öneri (örneğin dün üretilmiş, bugün
stoğu yükselmiş ürünün önerisi) de silinir. Yalnızca eski kayıtları silmek için before verilir: o zaman yalnızca
created_at'i bu tarihten (iş saat dilimi İstanbul, günün başı) önce olan öneri ve bildirimler silinir. Temizlik
yalnızca şunları siler:

- ineligible: ürünü bugünkü kurala uymayan bekleyen öneriler (ürün pasif ya da stok ≥ kritik eşik;
  eşik stock_repository.critical_threshold, üretimle aynı kural).
- duplicates: kurala uyan ürünün birden fazla bekleyen önerisi varsa en yenisi (created_at, sonra id)
  dışındakiler.
- notifications: eski öneri başına bildirimlerden (type recommendation_pending, entity_type "recommendation",
  entity_id öneri kimliği) okunmamış olup önerisi bu temizlikte silinen ya da artık var olmayanlar.

Karar verilmiş öneriler (approved, adjusted, rejected), satın alma siparişleri, denetim kayıtları, okunmuş
bildirimler ve yeni özet bildirimler (entity_type "recommendation_run") silinmez. Deneme çalıştırması aynı
koşullarla yalnızca sayar. Uygulamada silme tek işlemde yapılır ve bir şey silindiyse recommendations_cleaned
denetim kaydı yazılır; tekrar çalıştırmak bir şey silmez.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, time

from sqlalchemy import ColumnElement, Select, and_, delete, exists, func, not_, select
from sqlalchemy.orm import Session

from app.core import clock
from app.models import AuditEvent, Notification, NotificationType, Product, RecommendationStatus, StockRecommendation
from app.repositories.stock_repository import critical_threshold
from app.services import audit
from app.services.recommendation_service import ENTITY, GENERATE_LOCK_KEY

# Eski kodun öneri başına bildirimi bu kayıt türüyle yazıyordu; yeni özet bildirim "recommendation_run" kullanır.
LEGACY_NOTIFICATION_ENTITY = "recommendation"


@dataclass(frozen=True)
class CleanupCounts:
    ineligible: int
    duplicates: int
    notifications: int

    @property
    def total(self) -> int:
        return self.ineligible + self.duplicates + self.notifications


def _pending() -> ColumnElement[bool]:
    return StockRecommendation.status == RecommendationStatus.PENDING.value


def _start_of_business_day(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=clock.BUSINESS_TZ)


def _ineligible_ids(before: datetime | None = None) -> Select[tuple[int]]:
    eligible = and_(Product.is_active.is_(True), Product.stock < critical_threshold())
    query = (
        select(StockRecommendation.id)
        .join(Product, Product.id == StockRecommendation.product_id)
        .where(_pending(), not_(eligible))
    )
    if before is not None:
        query = query.where(StockRecommendation.created_at < before)
    return query


def _duplicate_ids(before: datetime | None = None) -> Select[tuple[int]]:
    # Sıralama tüm bekleyen öneriler üzerinden yapılır: before verilse de en yeni öneri her zaman kalır.
    ranked = select(
        StockRecommendation.id,
        StockRecommendation.created_at,
        func.row_number()
        .over(
            partition_by=StockRecommendation.product_id,
            order_by=(StockRecommendation.created_at.desc(), StockRecommendation.id.desc()),
        )
        .label("rank"),
    ).where(_pending(), StockRecommendation.id.not_in(_ineligible_ids()))
    ranked_sq = ranked.subquery()
    query = select(ranked_sq.c.id).where(ranked_sq.c.rank > 1)
    if before is not None:
        query = query.where(ranked_sq.c.created_at < before)
    return query


def _stale_notification(before: datetime | None = None) -> ColumnElement[bool]:
    surviving = exists().where(
        StockRecommendation.id == Notification.entity_id,
        StockRecommendation.id.not_in(_ineligible_ids(before)),
        StockRecommendation.id.not_in(_duplicate_ids(before)),
    )
    condition = and_(
        Notification.type == NotificationType.RECOMMENDATION_PENDING,
        Notification.entity_type == LEGACY_NOTIFICATION_ENTITY,
        Notification.read_at.is_(None),
        not_(surviving),
    )
    if before is not None:
        condition = and_(condition, Notification.created_at < before)
    return condition


def _count(db: Session, query: Select) -> int:
    return db.scalar(select(func.count()).select_from(query.subquery())) or 0


def _delete_recommendations(db: Session, ids: Select[tuple[int]]) -> int:
    # Durum silme ifadesinde yeniden denetlenir: arada karar verilen öneri silinmez.
    result = db.execute(
        delete(StockRecommendation)
        .where(StockRecommendation.id.in_(ids.scalar_subquery()), _pending())
        .execution_options(synchronize_session=False)
    )
    return result.rowcount


def cleanup_recommendations(db: Session, *, apply: bool, before: date | None = None) -> CleanupCounts:
    """Silinecek kayıtları türüne göre sayar (yalnızca okur); apply ise siler, denetim kaydı yazar ve commit eder.

    before verilirse yalnızca created_at'i o günün başından (İstanbul) önce olan kayıtlar sayılır ve silinir.
    """
    cutoff = _start_of_business_day(before) if before is not None else None
    if not apply:
        return CleanupCounts(
            ineligible=_count(db, _ineligible_ids(cutoff)),
            duplicates=_count(db, _duplicate_ids(cutoff)),
            notifications=_count(db, select(Notification.id).where(_stale_notification(cutoff))),
        )

    # Öneri üretimiyle aynı kilit: temizlik sürerken yeni bekleyen öneri yazılmaz.
    db.execute(select(func.pg_advisory_xact_lock(GENERATE_LOCK_KEY)))
    # Bildirim koşulu silinecek önerilere bakar; bu yüzden önce bildirimler, sonra mükerrerler (kurala uymayanları
    # dışlayarak sıralanır), en son kurala uymayan öneriler silinir.
    notifications = db.execute(
        delete(Notification).where(_stale_notification(cutoff)).execution_options(synchronize_session=False)
    ).rowcount
    duplicates = _delete_recommendations(db, _duplicate_ids(cutoff))
    ineligible = _delete_recommendations(db, _ineligible_ids(cutoff))
    counts = CleanupCounts(ineligible=ineligible, duplicates=duplicates, notifications=notifications)
    if counts.total:
        audit.record(
            db,
            AuditEvent.RECOMMENDATIONS_CLEANED,
            actor=None,
            entity_type=ENTITY,
            entity_id=None,
            entity_label="Stok önerileri",
            new={**asdict(counts), **({"before": before.isoformat()} if before is not None else {})},
        )
    db.commit()
    return counts
