import logging
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest

from app.core import clock
from app.core.errors import ForbiddenError
from app.models import StockMovement, StockMovementType, UserRole
from app.schemas.report import SalesGroupBy
from app.services.assistant_service import (
    READ_ONLY_TOOLS,
    SAMPLE_QUERIES,
    AssistantService,
    route_intent,
    sample_queries_for,
)
from tests.conftest import auth_headers


class _FakePage:
    def __init__(self, total: int = 3):
        self.items = []
        self.total = total

    def model_dump(self):
        return {"items": self.items, "total": self.total}


class _FakeSummary:
    def model_dump(self):
        return {"active_products": 12, "critical_count": 2, "today_movements": 5}


class _FakeReport:
    def model_dump(self):
        return {"total_revenue": "12500.00", "orders_count": 8}


class _DummyStockService:
    def __init__(self, db):
        self.db = db

    def summary(self):
        return _FakeSummary()

    def critical(self, page, *, category_ids):
        return _FakePage(total=2)

    def movements(self, filters, page):
        return _FakePage(total=6)


class _DummyForecastService:
    def __init__(self, db):
        self.db = db

    def list(self, page, *, category_id, week_from, week_to):
        return _FakePage(total=4)


class _DummyReportService:
    def __init__(self, db):
        self.db = db

    def sales(self, *, date_from, date_to, group_by):
        return _FakeReport()


THIRTY_CASES: list[tuple[str, str, bool]] = [
    # 1-8: Tahmin / gelecek ay stoksuzluk niyetleri
    ("Hangi kategoride gelecek ay stoksuz kalabiliriz?", "forecasts", False),
    ("Gelecek hafta talep tahminleri ne durumda?", "forecasts", False),
    ("\u00d6n\u00fcm\u00fczdeki ay hangi \u00fcr\u00fcn t\u00fckenir?", "forecasts", False),
    ("Tahmin listesini getir", "forecasts", False),
    ("Gelecek ay i\u00e7in forecast verilerini g\u00f6ster", "forecasts", False),
    ("Hangi \u00fcr\u00fcn stoksuz kalabilir gelecek ay?", "forecasts", False),
    ("Gelecek hafta tahminleri nedir?", "forecasts", False),
    ("\u00d6n\u00fcm\u00fczdeki haftalarda talep tahmini nas\u0131l?", "forecasts", False),
    # 9-14: Kritik stok niyetleri
    ("Kritik stoktaki \u00fcr\u00fcnleri listele", "critical_stock", False),
    ("\u015e\u00fc an ka\u00e7 kritik \u00fcr\u00fcn var?", "critical_stock", False),
    ("Eksik stok durumunu g\u00f6ster", "critical_stock", False),
    ("Azalan stok kalemleri hangileri?", "critical_stock", False),
    ("Kritik \u00fcr\u00fcn listesini ver", "critical_stock", False),
    ("Kritik stoktaki kalemleri getir", "critical_stock", False),
    # 15-18: Stok hareketleri niyetleri
    ("Bug\u00fcnk\u00fc stok hareketlerini g\u00f6ster", "stock_movements", False),
    ("Son giri\u015f \u00e7\u0131k\u0131\u015f hareketleri neler?", "stock_movements", False),
    ("Stok hareket kay\u0131tlar\u0131n\u0131 getir", "stock_movements", False),
    ("Son movement kay\u0131tlar\u0131 nedir?", "stock_movements", False),
    # 19-22: Satis raporu / ciro niyetleri
    ("Son 30 g\u00fcn\u00fcn sat\u0131\u015f raporu nedir?", "sales_report", False),
    ("Bu ayki ciro ne kadar?", "sales_report", False),
    ("Sat\u0131\u015f raporunu g\u00f6ster", "sales_report", False),
    ("Son d\u00f6nem sat\u0131\u015f verilerini getir", "sales_report", False),
    # 23-27: Genel stok ozeti niyetleri
    ("Genel stok \u00f6zeti nedir?", "stock_summary", False),
    ("Depodaki genel durum nas\u0131l?", "stock_summary", False),
    ("Aktif \u00fcr\u00fcn say\u0131s\u0131 ka\u00e7?", "stock_summary", False),
    ("Stok \u00f6zeti ver", "stock_summary", False),
    ("Mevcut stok durumunu \u00f6zetle", "stock_summary", False),
    # 28-30: Yazma / aksiyon talepleri (onay zorunlu)
    ("Gelecek ay i\u00e7in yeni tahmin \u00fcret", "generate_forecasts", True),
    ("Depoya 50 adet stok giri\u015fi yap", "record_stock_movement", True),
    ("Kritik \u00fcr\u00fcnler i\u00e7in sipari\u015f tasla\u011f\u0131 olu\u015ftur", "create_purchase_draft", True),
]


def test_thirty_question_suite_size():
    assert len(THIRTY_CASES) == 30


# Yönlendirme kural tabanlı ve deterministiktir; her soru ayrı ayrı doğru yere gitmelidir.
@pytest.mark.parametrize(("query", "expected_target", "expected_write"), THIRTY_CASES)
def test_question_routes_to_expected_tool(query, expected_target, expected_write):
    target, is_write, _ = route_intent(query)

    assert (target, is_write) == (expected_target, expected_write)


def test_role_enforcement_and_write_confirmation(monkeypatch):
    monkeypatch.setattr("app.services.assistant_service.StockService", _DummyStockService)
    monkeypatch.setattr("app.services.assistant_service.ForecastService", _DummyForecastService)
    monkeypatch.setattr("app.services.assistant_service.ReportService", _DummyReportService)

    svc = AssistantService(db=object())
    admin = SimpleNamespace(id=1, role=UserRole.ADMIN)
    warehouse = SimpleNamespace(id=2, role=UserRole.WAREHOUSE)

    # Depo sorumlusu yalnizca admin gerektiren tahmin/rapor sorgusunda engellenir
    with pytest.raises(ForbiddenError):
        svc.ask(warehouse, "Hangi kategoride gelecek ay stoksuz kalabiliriz?")

    # Depo sorumlusu stok ozetine erisebilir
    res_wh = svc.ask(warehouse, "Genel stok \u00f6zeti nedir?")
    assert res_wh["status"] == "ok"
    assert res_wh["requires_confirmation"] is False
    assert res_wh["tool"] == "stock_summary"

    # Yazma niyeti onaysiz calistirilmaz, onay bekler
    res_write = svc.ask(admin, "Kritik \u00fcr\u00fcnler i\u00e7in sipari\u015f tasla\u011f\u0131 olu\u015ftur")
    assert res_write["requires_confirmation"] is True
    assert res_write["status"] == "confirmation_required"
    assert res_write["data"] is None


def test_confirm_action_endpoint_logic() -> None:
    svc = AssistantService(db=None)  # type: ignore[arg-type]
    admin = SimpleNamespace(role=UserRole.ADMIN, email="admin@erp.local")
    res = svc.confirm_action(
        admin, "create_purchase_draft", "Kritik \u00fcr\u00fcnler i\u00e7in sipari\u015f tasla\u011f\u0131 olu\u015ftur"
    )
    assert res["status"] == "confirmed"
    assert res["requires_confirmation"] is False
    assert res["data"]["confirmed_by"] == "admin@erp.local"
    assert res["data"]["role"] == "ADMIN"


def test_unknown_read_tool_is_programmer_error() -> None:
    svc = AssistantService(db=object())  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        svc._execute_read_tool("drop_database", {})


def test_validation_suite_hides_internal_error_text(monkeypatch, caplog) -> None:
    original_ask = AssistantService.ask

    def _failing_ask(self, actor, query):
        if actor.role == UserRole.ADMIN:
            raise RuntimeError("gizli iç ayrıntı")
        return original_ask(self, actor, query)

    monkeypatch.setattr(AssistantService, "ask", _failing_ask)

    with caplog.at_level(logging.ERROR, logger="app.services.assistant_service"):
        report = AssistantService(db=None).run_validation_suite(SimpleNamespace(email="admin@erp.local"))  # type: ignore[arg-type]

    write_check = report["security_checks"][0]
    assert write_check["passed"] is False
    assert "gizli iç ayrıntı" not in write_check["detail"]
    assert write_check["detail"] == "Kontrol çalıştırılırken beklenmeyen bir hata oluştu."
    assert any("gizli iç ayrıntı" in (r.exc_text or "") for r in caplog.records)


def test_sales_report_tool_passes_group_by_enum(monkeypatch):
    calls: list[dict] = []

    class _RecordingReportService:
        def __init__(self, db):
            self.db = db

        def sales(self, **kwargs):
            calls.append(kwargs)
            return _FakeReport()

    monkeypatch.setattr("app.services.assistant_service.ReportService", _RecordingReportService)
    svc = AssistantService(db=object())

    res = svc.ask(SimpleNamespace(id=1, role=UserRole.ADMIN), "Satis raporu getir")

    assert res["tool"] == "sales_report"
    assert res["message"] == "Satış raporu verileri getirildi."
    assert calls[0]["group_by"] is SalesGroupBy.DAY
    assert calls[0]["date_to"] - calls[0]["date_from"] == timedelta(days=30)


def test_sales_report_tool_runs_against_database(db, admin):
    res = AssistantService(db).ask(admin, "Son 30 gunun satis raporu nedir?")

    assert res["status"] == "ok"
    assert res["data"]["group_by"] == "day"
    assert len(res["data"]["rows"]) == 31


def test_validation_suite_docstring_has_turkish_characters():
    doc = AssistantService.run_validation_suite.__doc__

    assert "?" not in doc
    assert "doğal dil" in doc and "güvenlik" in doc


@pytest.mark.parametrize("role", [UserRole.WAREHOUSE, UserRole.CUSTOMER])
def test_validation_endpoint_is_forbidden_for_non_admin(client, make_user, role):
    res = client.post("/assistant/validate", headers=auth_headers(make_user(role)))

    assert res.status_code == 403
    assert res.json()["code"] == "FORBIDDEN"


def test_validation_endpoint_runs_suite_for_admin(client, admin):
    res = client.post("/assistant/validate", headers=auth_headers(admin))

    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 30
    assert body["passed"] == body["total"]
    assert body["evaluated_by"] == admin.email
    assert all(check["passed"] for check in body["security_checks"]), body["security_checks"]


def test_confirm_rejects_unknown_tool(client, admin):
    res = client.post(
        "/assistant/confirm", json={"tool": "drop_database", "query": "her seyi sil"}, headers=auth_headers(admin)
    )

    assert res.status_code == 422
    assert res.json()["code"] == "VALIDATION_ERROR"
    assert res.json()["details"][0]["field"] == "tool"


def test_confirm_message_states_nothing_was_executed(client, warehouse):
    res = client.post(
        "/assistant/confirm",
        json={"tool": "record_stock_movement", "query": "Stok girisi yap"},
        headers=auth_headers(warehouse),
    )

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "confirmed"
    assert body["data"]["executed"] is False
    assert "hazırlandı" not in body["message"]
    assert "çalıştırılmadı" in body["message"]


def test_confirm_is_forbidden_for_customer(client, customer):
    res = client.post(
        "/assistant/confirm", json={"tool": "create_purchase_draft", "query": "taslak"}, headers=auth_headers(customer)
    )

    assert res.status_code == 403


def test_validation_suite_uses_real_roles():
    report = AssistantService(db=None).run_validation_suite(SimpleNamespace(email="admin@erp.local"))  # type: ignore[arg-type]

    names = [check["name"] for check in report["security_checks"]]
    assert not any("VIEWER" in name for name in names)
    assert any("CUSTOMER" in name for name in names)


# 31 Aralık 22:30 UTC, İstanbul'da 1 Ocak 01:30'dur.
_ISTANBUL_NEW_YEAR = datetime(2026, 12, 31, 22, 30, tzinfo=UTC).astimezone(clock.BUSINESS_TZ)


def test_sales_report_range_uses_business_date(monkeypatch):
    monkeypatch.setattr(clock, "now", lambda: _ISTANBUL_NEW_YEAR)

    _, _, params = route_intent("Satis raporu getir")

    assert params == {"date_from": "2026-12-02", "date_to": "2027-01-01"}


def test_forecasts_tool_uses_business_date(monkeypatch):
    calls: list[dict] = []

    class _RecordingForecastService(_DummyForecastService):
        def list(self, page, **kwargs):
            calls.append(kwargs)
            return _FakePage(total=0)

    monkeypatch.setattr("app.services.assistant_service.ForecastService", _RecordingForecastService)
    monkeypatch.setattr(clock, "now", lambda: _ISTANBUL_NEW_YEAR)
    svc = AssistantService(db=object())

    res = svc.ask(SimpleNamespace(id=1, role=UserRole.ADMIN), "Tahminleri listele")

    assert res["tool"] == "forecasts"
    assert calls[0]["week_from"] == date(2027, 1, 1)
    assert calls[0]["week_to"] == date(2027, 1, 29)


@pytest.mark.parametrize(
    ("query", "tool", "message"),
    [
        ("Kritik stoktaki urunleri listele", "critical_stock", "Kritik stokta toplam 2 kayıt bulundu."),
        ("Stok hareketlerini listele", "stock_movements", "Toplam 6 stok hareketi listelendi."),
        ("Genel stok ozeti nedir?", "stock_summary", "Stok özeti: 12 aktif ürün, 2 kritik ürün, bugün 5 hareket."),
        ("Tahminleri listele", "forecasts", "İlgili dönem için 4 tahmin kaydı getirildi."),
    ],
)
def test_read_tools_return_payload_and_summary(monkeypatch, query, tool, message):
    monkeypatch.setattr("app.services.assistant_service.StockService", _DummyStockService)
    monkeypatch.setattr("app.services.assistant_service.ForecastService", _DummyForecastService)
    svc = AssistantService(db=object())

    res = svc.ask(SimpleNamespace(id=1, role=UserRole.ADMIN), query)

    assert res["status"] == "ok"
    assert res["tool"] == tool
    assert res["message"] == message
    assert res["data"] is not None


def test_query_endpoint_runs_read_tool_for_warehouse(client, warehouse):
    res = client.post("/assistant/query", json={"query": "Genel stok özeti nedir?"}, headers=auth_headers(warehouse))

    assert res.status_code == 200
    assert res.json()["tool"] == "stock_summary"
    assert res.json()["requires_confirmation"] is False


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/assistant/query", {"query": "Genel stok özeti nedir?", "role": "admin"}),
        ("/assistant/confirm", {"tool": "record_stock_movement", "query": "Stok girisi yap", "execute": True}),
    ],
)
def test_assistant_endpoints_reject_unknown_fields(client, warehouse, path, payload):
    res = client.post(path, json=payload, headers=auth_headers(warehouse))

    assert res.status_code == 422
    assert res.json()["code"] == "VALIDATION_ERROR"


def test_query_endpoint_rejects_blank_query(client, warehouse):
    # Boşluklar silinince sorgu boş kalır.
    res = client.post("/assistant/query", json={"query": "   "}, headers=auth_headers(warehouse))

    assert res.status_code == 422
    assert res.json()["details"][0]["field"] == "query"


def test_query_endpoint_forbids_customer_reads(client, customer):
    res = client.post("/assistant/query", json={"query": "Genel stok özeti nedir?"}, headers=auth_headers(customer))

    assert res.status_code == 403


def test_query_endpoint_forbids_customer_write_intents(client, customer):
    # Yazma niyeti servise ulaşmadan reddedilir: müşteri onay isteği bile almaz.
    res = client.post(
        "/assistant/query",
        json={"query": "Kritik ürünler için sipariş taslağı oluştur"},
        headers=auth_headers(customer),
    )

    assert res.status_code == 403


@pytest.mark.parametrize("role", ["admin", "warehouse"])
def test_query_endpoint_allows_staff(client, request, role):
    user = request.getfixturevalue(role)

    res = client.post("/assistant/query", json={"query": "Genel stok özeti nedir?"}, headers=auth_headers(user))

    assert res.status_code == 200


def test_summary_numbers_use_turkish_thousands_separator():
    svc = AssistantService(db=object())

    stock = svc._format_summary(
        "stock_summary", {"active_products": 32959, "critical_count": 1250, "today_movements": 1004}
    )
    movements = svc._format_summary("stock_movements", {"total": 12500})

    assert stock == "Stok özeti: 32.959 aktif ürün, 1.250 kritik ürün, bugün 1.004 hareket."
    assert movements == "Toplam 12.500 stok hareketi listelendi."


def _add_movement(db, product, user, movement_type, quantity, hours_ago):
    movement = StockMovement(
        product_id=product.id,
        user_id=user.id,
        movement_type=movement_type,
        quantity=quantity,
        previous_stock=10,
        new_stock=10,
        created_at=datetime.now(UTC) - timedelta(hours=hours_ago),
    )
    db.add(movement)
    db.flush()
    return movement


@pytest.mark.parametrize("role", ["admin", "warehouse"])
def test_query_endpoint_lists_recent_stock_movements(client, db, request, make_product, admin, role):
    # Sahte servis yok: asistan gerçek StockService ve veritabanı ile çalışır.
    user = request.getfixturevalue(role)
    product = make_product()
    oldest = _add_movement(db, product, admin, StockMovementType.IN, 5, hours_ago=48)
    newest = _add_movement(db, product, admin, StockMovementType.OUT, 1, hours_ago=1)
    middle = _add_movement(db, product, admin, StockMovementType.IN, 3, hours_ago=5)

    res = client.post("/assistant/query", json={"query": "Son stok hareketlerini getir"}, headers=auth_headers(user))

    assert res.status_code == 200
    body = res.json()
    assert body["tool"] == "stock_movements"
    assert body["data"]["total"] == 3
    assert [item["id"] for item in body["data"]["items"]] == [newest.id, middle.id, oldest.id]
    assert body["message"] == "Toplam 3 stok hareketi listelendi."
    # Stok hareketleri ekranıyla aynı sırayı verir (en yeni önce).
    listed = client.get("/stock/movements", headers=auth_headers(user)).json()
    assert [item["id"] for item in listed["items"]] == [item["id"] for item in body["data"]["items"]]


def test_sample_queries_follow_tool_roles():
    # Her hazır sorunun kime gösterileceği, yönlendirildiği aracın rol yetkisinden gelir.
    assert sample_queries_for(UserRole.ADMIN) == list(SAMPLE_QUERIES)
    warehouse = sample_queries_for(UserRole.WAREHOUSE)
    assert "Son 30 günün satış raporu nedir?" not in warehouse
    assert "Hangi kategoride gelecek ay stoksuz kalabiliriz?" not in warehouse
    assert warehouse == [
        "Genel stok özeti nedir?",
        "Kritik stoktaki ürünleri listele",
        "Kritik ürünler için sipariş taslağı oluştur",
    ]
    assert sample_queries_for(UserRole.CUSTOMER) == []
    for query in warehouse:
        tool, is_write, _ = route_intent(query)
        assert is_write or UserRole.WAREHOUSE in READ_ONLY_TOOLS[tool].allowed_roles


@pytest.mark.parametrize("role", ["admin", "warehouse"])
def test_every_sample_query_shown_to_a_role_is_answered(client, request, role):
    user = request.getfixturevalue(role)

    res = client.get("/assistant/sample-queries", headers=auth_headers(user))

    assert res.status_code == 200
    items = res.json()["items"]
    assert items == sample_queries_for(user.role)
    for query in items:
        answer = client.post("/assistant/query", json={"query": query}, headers=auth_headers(user))
        assert answer.status_code == 200, query


def test_sample_queries_are_forbidden_for_customers(client, customer):
    assert client.get("/assistant/sample-queries", headers=auth_headers(customer)).status_code == 403


def test_assistant_critical_count_matches_stock_card_and_critical_page(client, warehouse, make_product):
    # Kritik: stok > 0 ve eşiğin altında. Stoğu 0 olan Stokta Yok sayılır; pasif ürün sayılmaz.
    make_product(stock=2, min_stock=5)
    make_product(stock=4, min_stock=5)
    make_product(stock=5, min_stock=5)
    make_product(stock=0, min_stock=5)
    make_product(stock=1, min_stock=5, is_active=False)
    headers = auth_headers(warehouse)

    card = client.get("/stock/summary", headers=headers).json()["critical_count"]
    page = client.get("/stock/critical", headers=headers).json()["total"]
    badge = client.get("/stock/critical/count", headers=headers).json()["count"]
    summary = client.post("/assistant/query", json={"query": "Genel stok özeti nedir?"}, headers=headers).json()
    critical = client.post(
        "/assistant/query", json={"query": "Kritik stoktaki ürünleri listele"}, headers=headers
    ).json()

    assert card == page == badge == 2
    assert summary["data"]["critical_count"] == 2
    assert "2 kritik ürün" in summary["message"]
    assert critical["data"]["total"] == 2
    assert critical["message"] == "Kritik stokta toplam 2 kayıt bulundu."
