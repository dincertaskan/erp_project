from contextlib import nullcontext
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import func, select

from app import recommendations as command
from app.core.config import settings
from app.models import (
    AuditEvent,
    AuditLog,
    Notification,
    NotificationType,
    Product,
    RecommendationStatus,
    StockRecommendation,
    User,
)
from app.services.recommendation_cleanup import CleanupCounts, cleanup_recommendations

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def _rec(db, product: Product, status: str = "pending", *, days_ago: int = 0) -> StockRecommendation:
    rec = StockRecommendation(
        product_id=product.id,
        category_id=product.category_id,
        forecast_week=date(2026, 12, 1),
        recommended_quantity=10,
        reason="test",
        status=status,
        created_at=NOW - timedelta(days=days_ago),
    )
    db.add(rec)
    db.flush()
    return rec


def _notification(
    db,
    user: User,
    entity_id: int,
    *,
    entity_type: str = "recommendation",
    type: NotificationType = NotificationType.RECOMMENDATION_PENDING,
    read: bool = False,
) -> Notification:
    """Eski (öneri başına) kod bildirimi böyle yazıyordu: entity_type "recommendation", entity_id öneri kimliği."""
    notification = Notification(
        user_id=user.id,
        type=type,
        entity_type=entity_type,
        entity_id=entity_id,
        title="Onay bekleyen öneri",
        link="/stock/recommendations",
        read_at=NOW if read else None,
    )
    db.add(notification)
    db.flush()
    return notification


@pytest.fixture
def leftovers(db, admin, make_product):
    """Eski "Öneri Üret" kodunun bırakabileceği kayıtlar ve korunması gerekenler."""
    low = make_product(stock=2, min_stock=5)  # kurala uyar (stok < eşik)
    low_single = make_product(stock=1, min_stock=5)  # kurala uyar, tek bekleyen öneri
    high = make_product(stock=10, min_stock=5)  # stok eşiğin üstünde
    at_threshold = make_product(stock=5, min_stock=5)  # stok = eşik, kritik değil
    inactive = make_product(stock=0, min_stock=5, is_active=False)

    duplicate = _rec(db, low, days_ago=2)
    newest = _rec(db, low, days_ago=1)
    approved = _rec(db, low, RecommendationStatus.APPROVED.value, days_ago=3)
    single = _rec(db, low_single)
    high_pending = _rec(db, high)
    rejected = _rec(db, high, RecommendationStatus.REJECTED.value, days_ago=5)
    adjusted = _rec(db, inactive, RecommendationStatus.ADJUSTED.value, days_ago=5)
    at_threshold_pending = _rec(db, at_threshold)
    inactive_pending = _rec(db, inactive)

    stale_notifications = [
        _notification(db, admin, duplicate.id),
        _notification(db, admin, high_pending.id),
        _notification(db, admin, inactive_pending.id),
        _notification(db, admin, 2_000_000_000),  # önerisi artık yok
    ]
    kept_notifications = [
        _notification(db, admin, newest.id),  # önerisi kalıyor
        _notification(db, admin, approved.id),  # karar verilmiş öneri
        _notification(db, admin, at_threshold_pending.id, read=True),  # okunmuş
        _notification(db, admin, high_pending.id, entity_type="recommendation_run"),  # yeni özet bildirim
        _notification(db, admin, high.id, entity_type="product", type=NotificationType.CRITICAL_STOCK),
    ]
    return {
        "deleted_recs": {r.id for r in (high_pending, at_threshold_pending, inactive_pending, duplicate)},
        "kept_recs": {r.id for r in (newest, approved, single, rejected, adjusted)},
        "stale_notifications": {n.id for n in stale_notifications},
        "kept_notifications": {n.id for n in kept_notifications},
    }


def _rec_ids(db) -> set[int]:
    return set(db.scalars(select(StockRecommendation.id)))


def _notification_ids(db) -> set[int]:
    return set(db.scalars(select(Notification.id)))


def _cleanup_logs(db) -> list[AuditLog]:
    return db.scalars(select(AuditLog).where(AuditLog.event_type == AuditEvent.RECOMMENDATIONS_CLEANED)).all()


def test_dry_run_reports_counts_and_deletes_nothing(db, leftovers):
    recs, notifications = _rec_ids(db), _notification_ids(db)
    audit_count = db.scalar(select(func.count()).select_from(AuditLog))

    counts = cleanup_recommendations(db, apply=False)

    assert counts == CleanupCounts(ineligible=3, duplicates=1, notifications=4)
    db.expire_all()
    assert _rec_ids(db) == recs
    assert _notification_ids(db) == notifications
    assert db.scalar(select(func.count()).select_from(AuditLog)) == audit_count


def test_apply_deletes_exactly_stale_records(db, leftovers):
    counts = cleanup_recommendations(db, apply=True)

    assert counts == CleanupCounts(ineligible=3, duplicates=1, notifications=4)
    db.expire_all()
    recs, notifications = _rec_ids(db), _notification_ids(db)
    assert not recs & leftovers["deleted_recs"]
    assert recs >= leftovers["kept_recs"]
    assert not notifications & leftovers["stale_notifications"]
    assert notifications >= leftovers["kept_notifications"]

    (log,) = _cleanup_logs(db)
    assert log.actor_id is None
    assert log.entity_type == "recommendation"
    assert log.new_value == {"ineligible": 3, "duplicates": 1, "notifications": 4}


def test_second_apply_deletes_nothing(db, leftovers):
    cleanup_recommendations(db, apply=True)

    assert cleanup_recommendations(db, apply=True) == CleanupCounts(0, 0, 0)
    assert cleanup_recommendations(db, apply=False) == CleanupCounts(0, 0, 0)
    assert len(_cleanup_logs(db)) == 1  # boş temizlik denetim günlüğüne yazılmaz


def test_duplicates_keep_newest_by_created_at(db, make_product):
    product = make_product(stock=0, min_stock=5)
    newest = _rec(db, product, days_ago=0).id
    older = _rec(db, product, days_ago=4).id  # daha büyük id, ama daha eski

    assert cleanup_recommendations(db, apply=True) == CleanupCounts(0, 1, 0)
    assert newest in _rec_ids(db)
    assert older not in _rec_ids(db)


@pytest.mark.parametrize(("dynamic", "deleted"), [(False, 1), (True, 0)])
def test_threshold_follows_dynamic_reorder_point(db, make_product, monkeypatch, dynamic, deleted):
    monkeypatch.setattr(settings, "DYNAMIC_REORDER_POINT", dynamic)
    product = make_product(stock=8, min_stock=5)
    product.reorder_point = 10  # dinamik eşikle kritik, elle girilen eşikle yeterli
    _rec(db, product)

    assert cleanup_recommendations(db, apply=False).ineligible == deleted


def test_command_dry_run_and_apply(db, leftovers, monkeypatch, capsys):
    monkeypatch.setattr(command, "SessionLocal", lambda: nullcontext(db))
    recs = _rec_ids(db)

    monkeypatch.setattr("sys.argv", ["app.recommendations", "cleanup"])
    assert command.main() == 0
    out = capsys.readouterr().out
    assert "Kurala uymayan bekleyen öneri: 3" in out
    assert "Mükerrer bekleyen öneri: 1" in out
    assert "Eski öneri bildirimi: 4" in out
    assert "--apply" in out
    assert _rec_ids(db) == recs

    monkeypatch.setattr("sys.argv", ["app.recommendations", "cleanup", "--apply"])
    assert command.main() == 0
    assert "Silindi" in capsys.readouterr().out
    assert len(_rec_ids(db)) == len(recs) - 4


def test_command_requires_subcommand(monkeypatch):
    monkeypatch.setattr("sys.argv", ["app.recommendations"])
    with pytest.raises(SystemExit) as exc:
        command.main()
    assert exc.value.code == 2


def test_ineligible_pending_is_removed_regardless_of_age(db, make_product):
    # Kural tarihe bakmaz: sonradan stoğu yükselen ürünün yeni bekleyen önerisi de silinir.
    product = make_product(stock=50, min_stock=5)
    fresh = _rec(db, product)
    fresh.created_at = datetime.now(UTC)
    db.flush()

    assert cleanup_recommendations(db, apply=True) == CleanupCounts(1, 0, 0)


def test_before_limits_cleanup_to_older_records(db, admin, make_product):
    high = make_product(stock=10, min_stock=5)
    low = make_product(stock=0, min_stock=5)
    old_ineligible = _rec(db, high, days_ago=3)
    new_ineligible = _rec(db, high)
    # 30 Kasım 21:30 UTC = 1 Aralık 00:30 İstanbul: iş saat diliminde 1 Aralık'tan önce değildir.
    boundary = _rec(db, high)
    boundary.created_at = datetime(2026, 11, 30, 21, 30, tzinfo=UTC)
    newest = _rec(db, low)
    old_duplicate = _rec(db, low, days_ago=4)
    new_duplicate = _rec(db, low, days_ago=0)
    new_duplicate.created_at = NOW - timedelta(hours=1)
    old_notification = _notification(db, admin, 2_000_000_000)
    old_notification.created_at = NOW - timedelta(days=5)
    new_notification = _notification(db, admin, 2_000_000_001)
    db.flush()

    before = date(2026, 12, 1)
    assert cleanup_recommendations(db, apply=False, before=before) == CleanupCounts(1, 1, 1)
    assert cleanup_recommendations(db, apply=True, before=before) == CleanupCounts(1, 1, 1)

    remaining = _rec_ids(db)
    assert {old_ineligible.id, old_duplicate.id} & remaining == set()
    assert {new_ineligible.id, boundary.id, newest.id, new_duplicate.id} <= remaining
    assert old_notification.id not in _notification_ids(db)
    assert new_notification.id in _notification_ids(db)
    (log,) = _cleanup_logs(db)
    assert log.new_value == {"ineligible": 1, "duplicates": 1, "notifications": 1, "before": "2026-12-01"}


def test_command_passes_before_date(db, make_product, monkeypatch, capsys):
    monkeypatch.setattr(command, "SessionLocal", lambda: nullcontext(db))
    high = make_product(stock=10, min_stock=5)
    _rec(db, high, days_ago=3)
    _rec(db, high)

    monkeypatch.setattr("sys.argv", ["app.recommendations", "cleanup", "--before", "2026-12-01"])
    assert command.main() == 0
    out = capsys.readouterr().out
    assert "Kurala uymayan bekleyen öneri: 1" in out
    assert "2026-12-01" in out


def test_command_rejects_invalid_before_date(monkeypatch):
    monkeypatch.setattr("sys.argv", ["app.recommendations", "cleanup", "--before", "01.12.2026"])
    with pytest.raises(SystemExit) as exc:
        command.main()
    assert exc.value.code == 2
