import threading
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, event, func, select

from app.core import clock
from app.core.errors import UnprocessableError
from app.models import (
    AuditEvent,
    AuditLog,
    Category,
    Forecast,
    Notification,
    Product,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderStatus,
    StockRecommendation,
    Supplier,
    User,
    UserRole,
)
from app.schemas.recommendation import RecommendationDecisionRequest
from app.services import audit
from app.services.purchase_order_service import DraftItem, PurchaseOrderService
from app.services.recommendation_service import REJECTION_COOLDOWN_DAYS, RecommendationService
from tests.conftest import THREAD_JOIN_TIMEOUT, ConcurrentSession, auth_headers, join_threads, unique


def test_recommendations_admin_only_and_workflow(client: TestClient, db, admin: User, warehouse: User, fixed_clock):
    cat = Category(name="Elektronik")
    db.add(cat)
    db.flush()

    sup = Supplier(
        name="Tedarik AS",
        contact_name="Ahmet Yilmaz",
        phone="05550000000",
        email="tedarik@example.com",
        is_active=True,
    )
    db.add(sup)
    db.flush()

    prod = Product(
        sku="SKU-REC-001",
        name="Akilli Sensor",
        category_id=cat.id,
        sale_price=Decimal("500.00"),
        cost_price=Decimal("250.00"),
        stock=5,
        min_stock=20,
        reorder_point=25,
        supplier_id=sup.id,
        lead_time_days=7,
        is_active=True,
    )
    db.add(prod)

    # Servis tahminleri bu iş haftasının Pazartesi gününden itibaren okur (sabitlenmiş saate göre).
    forecast = Forecast(
        category_id=cat.id,
        forecast_week=clock.start_of_week(fixed_clock).date(),
        horizon=4,
        model_name="baseline",
        q10=30.0,
        q50=50.0,
        q90=80.0,
    )
    db.add(forecast)
    db.commit()

    warehouse_headers = auth_headers(warehouse)
    admin_headers = auth_headers(admin)

    forbidden_res = client.get("/stock/recommendations", headers=warehouse_headers)
    assert forbidden_res.status_code == 403

    gen_res = client.post("/stock/recommendations/generate", headers=admin_headers)
    assert gen_res.status_code == 201

    list_res = client.get("/stock/recommendations", headers=admin_headers)
    assert list_res.status_code == 200
    (rec,) = [item for item in list_res.json()["items"] if item["product_id"] == prod.id]
    # Varsayılan maliyetlerle kritik kantil q90'dır: talep 80, stok 5, eşik (min_stock) 20.
    # 80 - 5 + (20 - 5) = 90 adet.
    assert (rec["status"], rec["recommended_quantity"], rec["final_quantity"]) == ("pending", 90, 90)

    approve_res = client.post(
        f"/stock/recommendations/{rec['id']}/decide",
        json={"action": "approve", "note": "Onaylandi"},
        headers=admin_headers,
    )
    assert approve_res.status_code == 200
    body = approve_res.json()
    assert body["recommendation"]["status"] == "approved"
    assert body["drafts_created"] == 1
    assert body["skipped"] == []
    assert body["metrics"]["acceptance_rate"] == 100.0

    (draft_line,) = db.scalars(select(PurchaseOrderLine).where(PurchaseOrderLine.product_id == prod.id)).all()
    draft = draft_line.purchase_order
    assert (draft.status, draft.supplier_id, draft_line.quantity) == (PurchaseOrderStatus.DRAFT, sup.id, 90)
    assert body["draft_codes"] == [draft.code]

    # Üretim başına her aktif yöneticiye tek özet bildirim yazılır.
    active_admins = db.scalar(
        select(func.count()).select_from(User).where(User.role == UserRole.ADMIN, User.is_active.is_(True))
    )
    notified = db.scalars(
        select(Notification.user_id).where(
            Notification.entity_type == "recommendation_run", Notification.entity_id == rec["id"]
        )
    ).all()
    assert len(notified) == active_admins
    assert notified.count(admin.id) == 1


def _pending_recommendation(db, make_product) -> StockRecommendation:
    supplier = Supplier(name="Öneri Tedarikçi", is_active=True)
    db.add(supplier)
    db.flush()
    product = make_product(stock=2, min_stock=10)
    product.supplier_id = supplier.id
    rec = StockRecommendation(
        product_id=product.id,
        category_id=product.category_id,
        forecast_week=date(2026, 12, 14),
        recommended_quantity=15,
        reason="Test önerisi",
    )
    db.add(rec)
    db.commit()
    return rec


def _draft_count(db, product_id: int) -> int:
    return db.scalar(
        select(func.count()).select_from(PurchaseOrderLine).where(PurchaseOrderLine.product_id == product_id)
    )


def test_adjust_without_quantity_returns_422(client, db, admin, make_product):
    rec = _pending_recommendation(db, make_product)

    res = client.post(f"/stock/recommendations/{rec.id}/decide", json={"action": "adjust"}, headers=auth_headers(admin))

    assert res.status_code == 422
    body = res.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["details"] == [{"field": "quantity", "message": "Düzeltme işlemi için yeni miktar girilmelidir."}]
    assert db.get(StockRecommendation, rec.id).status == "pending"


@pytest.mark.parametrize(("holding", "shortage", "field"), [(-1.0, 5.0, "holding_cost"), (1.0, 0.0, "shortage_cost")])
def test_invalid_cost_parameters_raise_unprocessable(db, holding, shortage, field):
    with pytest.raises(UnprocessableError) as exc:
        RecommendationService(db).generate(holding_cost=holding, shortage_cost=shortage)

    assert exc.value.details == [{"field": field, "message": "Maliyet parametreleri geçersiz."}]


@pytest.mark.parametrize("second", ["approve", "adjust", "reject"])
def test_decided_recommendation_cannot_be_decided_again(client, db, admin, make_product, second):
    rec = _pending_recommendation(db, make_product)
    headers = auth_headers(admin)

    first = client.post(f"/stock/recommendations/{rec.id}/decide", json={"action": "approve"}, headers=headers)
    assert first.status_code == 200
    assert first.json()["drafts_created"] == 1

    again = client.post(
        f"/stock/recommendations/{rec.id}/decide", json={"action": second, "quantity": 3}, headers=headers
    )

    assert again.status_code == 409
    assert again.json()["code"] == "RECOMMENDATION_ALREADY_DECIDED"
    assert _draft_count(db, rec.product_id) == 1
    stored = db.get(StockRecommendation, rec.id)
    db.refresh(stored)
    assert stored.status == "approved"
    assert stored.adjusted_quantity is None


def test_decide_unknown_recommendation_returns_404(client, admin):
    res = client.post("/stock/recommendations/999999/decide", json={"action": "reject"}, headers=auth_headers(admin))

    assert res.status_code == 404


def test_decide_locks_the_recommendation_row(db, admin, make_product):
    rec = _pending_recommendation(db, make_product)
    statements: list[str] = []
    connection = db.connection()

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(connection, "before_cursor_execute", record)
    try:
        RecommendationService(db).decide(admin, rec.id, RecommendationDecisionRequest(action="reject"))
    finally:
        event.remove(connection, "before_cursor_execute", record)

    assert any("stock_recommendations" in s and "FOR UPDATE" in s for s in statements)


def test_generate_without_forecast_uses_business_date(db, make_product, monkeypatch):
    product = make_product(stock=1, min_stock=10)
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 12, 31, 22, 30, tzinfo=UTC).astimezone(clock.BUSINESS_TZ))

    RecommendationService(db).generate(category_id=product.category_id)

    weeks = db.scalars(select(StockRecommendation.forecast_week).where(StockRecommendation.product_id == product.id))
    assert weeks.all() == [date(2027, 1, 1)]


def _pending_of(db, product_id: int) -> list[StockRecommendation]:
    return db.scalars(
        select(StockRecommendation).where(
            StockRecommendation.product_id == product_id, StockRecommendation.status == "pending"
        )
    ).all()


def test_generate_only_recommends_products_below_threshold(db, make_product):
    low = make_product(stock=4, min_stock=10)
    out = make_product(stock=0, min_stock=3)
    enough = make_product(stock=10, min_stock=10)
    never_sold = make_product(stock=0, min_stock=0)
    inactive = make_product(stock=0, min_stock=10, is_active=False)

    result = RecommendationService(db).generate()

    assert (result.created, result.skipped) == (2, 0)
    assert len(_pending_of(db, low.id)) == 1
    assert len(_pending_of(db, out.id)) == 1
    for product in (enough, never_sold, inactive):
        assert _pending_of(db, product.id) == []


def test_generate_uses_current_stock_in_quantity(db, make_product):
    # Tahmin yokken talep eşik kadar sayılır: 10 - 4 stok + (10 - 4) eşik açığı = 12.
    product = make_product(stock=4, min_stock=10)

    RecommendationService(db).generate()

    (rec,) = _pending_of(db, product.id)
    assert rec.recommended_quantity == 12


def test_generate_skips_products_with_pending_recommendation(db, make_product):
    pending = make_product(stock=1, min_stock=10)
    decided = make_product(stock=1, min_stock=10)
    service = RecommendationService(db)
    service.generate()
    (old,) = _pending_of(db, decided.id)
    old.status = "rejected"
    old.decided_at = datetime.now(UTC) - timedelta(days=REJECTION_COOLDOWN_DAYS + 1)
    db.commit()

    result = service.generate()

    assert (result.created, result.skipped, result.skipped_pending) == (1, 1, 1)
    assert len(_pending_of(db, pending.id)) == 1
    assert len(_pending_of(db, decided.id)) == 1


@pytest.fixture
def committed_critical_products():
    """Gerçekten commit edilmiş, stoğu kritik eşiğin altındaki iki ürün (iş parçacıkları kendi oturumlarıyla görür)."""
    with ConcurrentSession() as session:
        category = Category(name=unique("Eşzamanlı Öneri"))
        products = [
            Product(
                sku=unique("REC"),
                name="Eşzamanlı Öneri Ürünü",
                category=category,
                stock=1,
                min_stock=10,
                sale_price=Decimal("1"),
            )
            for _ in range(2)
        ]
        session.add_all([category, *products])
        session.commit()
        last_audit_id = session.scalar(select(func.max(AuditLog.id))) or 0
        ids = (category.id, [p.id for p in products])
    yield ids
    category_id, product_ids = ids
    with ConcurrentSession() as session:
        rec_ids = list(
            session.scalars(select(StockRecommendation.id).where(StockRecommendation.product_id.in_(product_ids)))
        )
        session.execute(
            delete(Notification).where(
                Notification.entity_type == "recommendation_run", Notification.entity_id.in_(rec_ids)
            )
        )
        session.execute(
            delete(AuditLog).where(
                AuditLog.event_type == AuditEvent.RECOMMENDATIONS_GENERATED, AuditLog.id > last_audit_id
            )
        )
        session.execute(delete(StockRecommendation).where(StockRecommendation.id.in_(rec_ids)))
        session.execute(delete(Product).where(Product.id.in_(product_ids)))
        session.execute(delete(Category).where(Category.id == category_id))
        session.commit()


def test_generate_serializes_concurrent_runs(committed_critical_products):
    category_id, product_ids = committed_critical_products
    barrier = threading.Barrier(2, timeout=THREAD_JOIN_TIMEOUT)
    results: list[tuple[int, int]] = []
    errors: list[BaseException] = []

    def generate():
        with ConcurrentSession() as session:
            barrier.wait()
            try:
                result = RecommendationService(session).generate(category_id=category_id)
                results.append((result.created, result.skipped_pending))
            except BaseException as exc:  # iş parçacığındaki hata testte görünsün
                errors.append(exc)

    threads = [threading.Thread(target=generate) for _ in range(2)]
    for thread in threads:
        thread.start()
    join_threads(threads)

    assert errors == []
    # Biri iki öneriyi yazar; danışma kilidini bekleyen diğeri onları bekleyen öneri olarak görüp atlar.
    assert sorted(results) == [(0, 2), (2, 0)]
    with ConcurrentSession() as session:
        per_product = session.execute(
            select(StockRecommendation.product_id, func.count())
            .where(StockRecommendation.product_id.in_(product_ids))
            .group_by(StockRecommendation.product_id)
        ).all()
    assert sorted(per_product) == sorted((product_id, 1) for product_id in product_ids)


def test_generate_sends_one_summary_notification_per_run(db, admin, warehouse, make_product):
    for _ in range(3):
        make_product(stock=1, min_stock=10)
    service = RecommendationService(db)

    service.generate()
    service.generate()

    (notification,) = db.scalars(select(Notification).where(Notification.user_id == admin.id)).all()
    assert notification.title == "3 yeni stok önerisi onay bekliyor"
    assert notification.link == "/stock/recommendations"
    assert db.scalars(select(Notification).where(Notification.user_id == warehouse.id)).all() == []


def test_generate_endpoint_reports_created_and_skipped(client, db, admin, make_product):
    make_product(stock=1, min_stock=10)
    make_product(stock=50, min_stock=10)
    headers = auth_headers(admin)

    first = client.post("/stock/recommendations/generate", headers=headers)
    second = client.post("/stock/recommendations/generate", headers=headers)

    assert first.status_code == 201
    assert first.json() == {
        "created": 1,
        "skipped": 0,
        "skipped_pending": 0,
        "skipped_open_order": 0,
        "skipped_recently_rejected": 0,
    }
    assert second.json() == {
        "created": 0,
        "skipped": 1,
        "skipped_pending": 1,
        "skipped_open_order": 0,
        "skipped_recently_rejected": 0,
    }


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        # JSON ayrıştırıcısı Infinity ve NaN değişmezlerini kabul eder; bu yüzden gövde ham metin olarak gönderilir.
        ('{"holding_cost": Infinity}', "holding_cost"),
        ('{"holding_cost": NaN}', "holding_cost"),
        ('{"holding_cost": "inf"}', "holding_cost"),
        ('{"holding_cost": 1000001}', "holding_cost"),
        ('{"shortage_cost": Infinity}', "shortage_cost"),
        ('{"shortage_cost": NaN}', "shortage_cost"),
        ('{"shortage_cost": 1000001}', "shortage_cost"),
        ('{"horizon_weeks": 2, "unknown": 1}', "unknown"),
    ],
)
def test_generate_rejects_invalid_body(client, db, admin, make_product, payload, field):
    product = make_product(stock=1, min_stock=10)
    headers = {**auth_headers(admin), "Content-Type": "application/json"}

    res = client.post("/stock/recommendations/generate", content=payload, headers=headers)

    assert res.status_code == 422
    assert res.json()["code"] == "VALIDATION_ERROR"
    assert field in {d["field"] for d in res.json()["details"]}
    assert db.scalar(select(func.count()).where(StockRecommendation.product_id == product.id)) == 0


def test_generate_accepts_costs_at_the_upper_limit(client, make_product, admin):
    make_product(stock=1, min_stock=10)

    res = client.post(
        "/stock/recommendations/generate",
        json={"holding_cost": 1_000_000, "shortage_cost": 1_000_000, "horizon_weeks": 2},
        headers=auth_headers(admin),
    )

    assert res.status_code == 201
    assert res.json()["created"] == 1


def test_decide_rejects_unknown_fields_and_strips_note(client, db, admin, make_product):
    rec = _pending_recommendation(db, make_product)
    headers = auth_headers(admin)

    unknown = client.post(
        f"/stock/recommendations/{rec.id}/decide", json={"action": "reject", "extra": True}, headers=headers
    )
    assert unknown.status_code == 422
    assert "extra" in {d["field"] for d in unknown.json()["details"]}

    res = client.post(
        f"/stock/recommendations/{rec.id}/decide",
        json={"action": "reject", "note": "  stok yeterli  "},
        headers=headers,
    )
    assert res.status_code == 200
    assert res.json()["recommendation"]["decision_note"] == "stok yeterli"


def test_list_reads_each_category_forecast_band_once(db, make_product, make_category):
    category = make_category()
    for _ in range(3):
        make_product(category, stock=1, min_stock=10)
    RecommendationService(db).generate()
    statements: list[str] = []
    connection = db.connection()

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(connection, "before_cursor_execute", record)
    try:
        result = RecommendationService(db).list_recommendations()
    finally:
        event.remove(connection, "before_cursor_execute", record)

    assert len(result["items"]) == 3
    assert sum("FROM forecasts" in s for s in statements) == 1


def test_list_loads_products_and_categories_in_one_query_each(db, make_product, make_category):
    for _ in range(2):
        category = make_category()
        for _ in range(2):
            make_product(category, stock=1, min_stock=10)
    RecommendationService(db).generate()
    db.expire_all()
    statements: list[str] = []
    connection = db.connection()

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(connection, "before_cursor_execute", record)
    try:
        result = RecommendationService(db).list_recommendations()
    finally:
        event.remove(connection, "before_cursor_execute", record)

    assert len(result["items"]) == 4
    assert sum("FROM products" in s for s in statements) == 1
    assert sum("FROM categories" in s for s in statements) == 1


def _audit_logs(db, event: AuditEvent) -> list[AuditLog]:
    return db.scalars(select(AuditLog).where(AuditLog.event_type == event).order_by(AuditLog.id)).all()


def test_generate_is_audited_with_counts(client, db, admin, make_product):
    product = make_product(stock=1, min_stock=10)
    headers = auth_headers(admin)

    client.post("/stock/recommendations/generate", json={"category_id": product.category_id}, headers=headers)
    client.post("/stock/recommendations/generate", json={"category_id": product.category_id}, headers=headers)

    first, second = _audit_logs(db, AuditEvent.RECOMMENDATIONS_GENERATED)
    assert first.actor_id == admin.id
    assert first.entity_type == "recommendation"
    counts = {"skipped_pending": 0, "skipped_open_order": 0, "skipped_recently_rejected": 0}
    category = {"category_id": product.category_id, "category_name": product.category.name}
    assert first.new_value == {"created": 1, "skipped": 0, **counts, **category}
    assert second.new_value == {"created": 0, "skipped": 1, **counts, "skipped_pending": 1, **category}


def test_generate_for_all_categories_audits_no_category(db, make_product):
    make_product(stock=1, min_stock=10)

    RecommendationService(db).generate()

    (log,) = _audit_logs(db, AuditEvent.RECOMMENDATIONS_GENERATED)
    assert (log.new_value["category_id"], log.new_value["category_name"]) == (None, None)


@pytest.mark.parametrize(
    ("payload", "status", "quantity", "drafts"),
    [
        ({"action": "approve"}, "approved", 15, 1),
        ({"action": "adjust", "quantity": 20}, "adjusted", 20, 1),
        ({"action": "reject"}, "rejected", None, 0),
    ],
)
def test_decision_is_audited(client, db, admin, make_product, payload, status, quantity, drafts):
    rec = _pending_recommendation(db, make_product)

    res = client.post(f"/stock/recommendations/{rec.id}/decide", json=payload, headers=auth_headers(admin))

    assert res.status_code == 200
    (log,) = _audit_logs(db, AuditEvent.RECOMMENDATION_DECIDED)
    assert log.actor_id == admin.id
    assert (log.entity_type, log.entity_id) == ("recommendation", rec.id)
    assert log.entity_label == db.get(Product, rec.product_id).sku
    assert log.old_value == {"status": "pending", "order_quantity": 15}
    order_id = db.scalar(
        select(PurchaseOrderLine.purchase_order_id).where(PurchaseOrderLine.product_id == rec.product_id)
    )
    assert log.new_value["action"] == payload["action"]
    assert log.new_value["status"] == status
    assert log.new_value["order_quantity"] == quantity
    assert log.new_value["purchase_order_id"] == order_id
    assert (order_id is not None) == bool(drafts)


@pytest.mark.parametrize(("action", "quantity"), [("approve", None), ("adjust", 20), ("reject", None)])
def test_decision_status_draft_and_audit_commit_together(db, admin, make_product, monkeypatch, action, quantity):
    rec = _pending_recommendation(db, make_product)
    record = audit.record

    def failing_record(session, event, **kwargs):
        if event == AuditEvent.RECOMMENDATION_DECIDED:
            raise RuntimeError("denetim kaydı yazılamadı")
        return record(session, event, **kwargs)

    monkeypatch.setattr(audit, "record", failing_record)

    with pytest.raises(RuntimeError):
        RecommendationService(db).decide(admin, rec.id, RecommendationDecisionRequest(action=action, quantity=quantity))
    db.rollback()
    db.expire_all()

    stored = db.get(StockRecommendation, rec.id)
    assert (stored.status, stored.decided_at, stored.adjusted_quantity) == ("pending", None, None)
    assert _draft_count(db, rec.product_id) == 0
    assert _audit_logs(db, AuditEvent.PURCHASE_ORDER_CREATED) == []


def test_create_drafts_still_commits_by_default(db, admin, make_product):
    rec = _pending_recommendation(db, make_product)

    PurchaseOrderService(db).create_drafts(admin, [DraftItem(product_id=rec.product_id, quantity=3)])
    db.rollback()

    assert _draft_count(db, rec.product_id) == 1


def _order_with_line(db, product: Product, status: PurchaseOrderStatus) -> PurchaseOrder:
    supplier = Supplier(name=f"Açık Sipariş Tedarikçi {product.id}-{status.value}", is_active=True)
    order = PurchaseOrder(
        code=f"SAT-TEST-{product.id}-{status.value}",
        supplier=supplier,
        status=status,
        lines=[PurchaseOrderLine(product_id=product.id, quantity=5, unit_cost=Decimal("1"))],
    )
    db.add(order)
    db.flush()
    return order


@pytest.mark.parametrize(
    ("status", "skipped"),
    [
        (PurchaseOrderStatus.DRAFT, True),
        (PurchaseOrderStatus.ORDERED, True),
        (PurchaseOrderStatus.PARTIALLY_RECEIVED, True),
        (PurchaseOrderStatus.RECEIVED, False),
        (PurchaseOrderStatus.CANCELLED, False),
    ],
)
def test_generate_skips_products_with_open_purchase_order(db, make_product, status, skipped):
    product = make_product(stock=1, min_stock=10)
    _order_with_line(db, product, status)

    result = RecommendationService(db).generate(category_id=product.category_id)

    assert (result.created, result.skipped, result.skipped_open_order) == ((0, 1, 1) if skipped else (1, 0, 0))
    assert len(_pending_of(db, product.id)) == (0 if skipped else 1)


@pytest.mark.parametrize(
    ("days_ago", "skipped"), [(0, True), (REJECTION_COOLDOWN_DAYS - 1, True), (REJECTION_COOLDOWN_DAYS + 1, False)]
)
def test_generate_skips_recently_rejected_products(db, make_product, days_ago, skipped):
    product = make_product(stock=1, min_stock=10)
    db.add(
        StockRecommendation(
            product_id=product.id,
            category_id=product.category_id,
            forecast_week=date(2026, 12, 14),
            recommended_quantity=5,
            reason="Reddedilen öneri",
            status="rejected",
            decided_at=datetime.now(UTC) - timedelta(days=days_ago),
        )
    )
    db.flush()

    result = RecommendationService(db).generate(category_id=product.category_id)

    assert (result.created, result.skipped, result.skipped_recently_rejected) == ((0, 1, 1) if skipped else (1, 0, 0))
    assert len(_pending_of(db, product.id)) == (0 if skipped else 1)


def test_generate_counts_each_product_under_one_skip_reason(db, make_product, make_category):
    category = make_category()
    pending = make_product(category, stock=1, min_stock=10)
    ordered = make_product(category, stock=1, min_stock=10)
    rejected = make_product(category, stock=1, min_stock=10)
    fresh = make_product(category, stock=1, min_stock=10)
    service = RecommendationService(db)
    service.generate(category_id=category.id)
    for product in (ordered, rejected, fresh):
        (rec,) = _pending_of(db, product.id)
        db.delete(rec)
    _order_with_line(db, ordered, PurchaseOrderStatus.ORDERED)
    _order_with_line(db, pending, PurchaseOrderStatus.DRAFT)  # bekleyen önerisi de var: tek sebep sayılır
    db.add(
        StockRecommendation(
            product_id=rejected.id,
            category_id=category.id,
            forecast_week=date(2026, 12, 14),
            recommended_quantity=5,
            reason="Reddedilen öneri",
            status="rejected",
            decided_at=datetime.now(UTC),
        )
    )
    db.flush()

    result = service.generate(category_id=category.id)

    assert result.model_dump() == {
        "created": 1,
        "skipped": 3,
        "skipped_pending": 1,
        "skipped_open_order": 1,
        "skipped_recently_rejected": 1,
    }
    assert len(_pending_of(db, fresh.id)) == 1


FORECAST_TODAY = datetime(2026, 12, 16, 10, 0, tzinfo=clock.BUSINESS_TZ)  # Çarşamba; iş haftası 14 Aralık


def _forecast(db, category, week: date, value: float, *, horizon=1, model="lgbm", generated_hours_ago=0) -> None:
    db.add(
        Forecast(
            category_id=category.id,
            forecast_week=week,
            horizon=horizon,
            model_name=model,
            q10=value,
            q50=value,
            q90=value,
            generated_at=FORECAST_TODAY - timedelta(hours=generated_hours_ago),
        )
    )


@pytest.fixture
def forecast_history(db, make_category, monkeypatch):
    """Geçmiş hafta, aynı hafta için iki ufuk ve aynı hafta/ufuk için iki model içeren tahminler."""
    monkeypatch.setattr(clock, "now", lambda: FORECAST_TODAY)
    category = make_category()
    _forecast(db, category, date(2026, 12, 7), 1000)  # geçmiş hafta: kullanılmaz
    _forecast(db, category, date(2026, 12, 14), 10, horizon=1, generated_hours_ago=48)
    _forecast(db, category, date(2026, 12, 14), 99, horizon=2, generated_hours_ago=1)  # büyük ufuk: kullanılmaz
    _forecast(db, category, date(2026, 12, 21), 50, horizon=1, model="eski", generated_hours_ago=24)
    _forecast(db, category, date(2026, 12, 21), 20, horizon=1, model="yeni", generated_hours_ago=2)
    _forecast(db, category, date(2026, 12, 28), 7, horizon=2)
    db.flush()
    return category


def test_generate_uses_one_forecast_per_upcoming_week(db, make_product, forecast_history):
    product = make_product(forecast_history, stock=4, min_stock=10)

    RecommendationService(db).generate(category_id=forecast_history.id, horizon_weeks=2)

    (rec,) = _pending_of(db, product.id)
    assert rec.forecast_week == date(2026, 12, 14)
    # Talep 10 + 20 = 30; 30 - 4 stok + (10 - 4) eşik açığı = 32.
    assert rec.recommended_quantity == 32
    assert "30 adet talep" in rec.reason


def test_forecast_band_lists_one_row_per_upcoming_week(db, forecast_history):
    band = RecommendationService(db)._read_forecast_band(forecast_history.id)

    assert [(p.forecast_week, p.q50, p.model_name) for p in band] == [
        (date(2026, 12, 14), 10, "lgbm"),
        (date(2026, 12, 21), 20, "yeni"),
        (date(2026, 12, 28), 7, "lgbm"),
    ]


def test_top_features_from_band_returns_top_3_sorted():
    from datetime import date

    from app.schemas.recommendation import ForecastBandPoint
    from app.services.recommendation_service import RecommendationService

    band = [
        ForecastBandPoint(forecast_week=date(2026, 12, 14), q10=10.0, q50=20.0, q90=30.0, model_name="lgbm"),
        ForecastBandPoint(forecast_week=date(2026, 12, 21), q10=12.0, q50=25.0, q90=35.0, model_name="lgbm"),
        ForecastBandPoint(forecast_week=date(2026, 12, 28), q10=15.0, q50=30.0, q90=40.0, model_name="lgbm"),
    ]
    top = RecommendationService._top_features_from_band(band)

    assert len(top) == 3
    assert {item.feature for item in top} == {"season", "last_month", "trend"}
    assert {item.label for item in top} == {"Mevsim etkisi", "Geçen ay satışı", "Talep trendi"}
    assert [abs(item.contribution) for item in top] == sorted([abs(item.contribution) for item in top], reverse=True)
    for item in top:
        if item.contribution > 0:
            assert item.direction == "up"
        elif item.contribution < 0:
            assert item.direction == "down"
        else:
            assert item.direction == "neutral"


def test_top_features_from_band_empty():
    from app.services.recommendation_service import RecommendationService

    assert RecommendationService._top_features_from_band([]) == []
