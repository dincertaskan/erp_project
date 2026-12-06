from types import SimpleNamespace

import pytest

from app.core.errors import ForbiddenError
from app.models import UserRole
from app.services.assistant_service import AssistantService, route_intent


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

    def movements(self, page):
        return _FakePage(total=6)


class _DummyForecastService:
    def __init__(self, db):
        self.db = db

    def list(self, page, *, category_id, week_from, week_to):
        return _FakePage(total=4)


class _DummyReportService:
    def __init__(self, db):
        self.db = db

    def sales(self, *, date_from, date_to):
        return _FakeReport()


THIRTY_CASES: list[tuple[str, str, bool]] = [
    # 1-8: Tahmin / gelecek ay stoksuzluk niyetleri
    ("Hangi kategoride gelecek ay stoksuz kalabiliriz?", "forecasts", False),
    ("Gelecek hafta talep tahminleri ne durumda?", "forecasts", False),
    ("?n?m?zdeki ay hangi ?r?n t?kenir?", "forecasts", False),
    ("Tahmin listesini getir", "forecasts", False),
    ("Gelecek ay i?in forecast verilerini g?ster", "forecasts", False),
    ("Hangi ?r?n stoksuz kalabilir gelecek ay?", "forecasts", False),
    ("Gelecek hafta tahminleri nedir?", "forecasts", False),
    ("?n?m?zdeki haftalarda talep tahmini nas?l?", "forecasts", False),
    # 9-14: Kritik stok niyetleri
    ("Kritik stoktaki ?r?nleri listele", "critical_stock", False),
    ("?u an ka? kritik ?r?n var?", "critical_stock", False),
    ("Eksik stok durumunu g?ster", "critical_stock", False),
    ("Azalan stok kalemleri hangileri?", "critical_stock", False),
    ("Kritik urun listesini ver", "critical_stock", False),
    ("Kritik stoktaki kalemleri getir", "critical_stock", False),
    # 15-18: Stok hareketleri niyetleri
    ("Bug?nk? stok hareketlerini g?ster", "stock_movements", False),
    ("Son giri? ??k?? hareketleri neler?", "stock_movements", False),
    ("Stok hareket kay?tlar?n? getir", "stock_movements", False),
    ("Son movement kay?tlar? nedir?", "stock_movements", False),
    # 19-22: Sat?? raporu / ciro niyetleri
    ("Son 30 g?n?n sat?? raporu nedir?", "sales_report", False),
    ("Bu ayki ciro ne kadar?", "sales_report", False),
    ("Sat?? raporunu g?ster", "sales_report", False),
    ("Son d?nem sat?? verilerini getir", "sales_report", False),
    # 23-27: Genel stok ?zeti niyetleri
    ("Genel stok ?zeti nedir?", "stock_summary", False),
    ("Depodaki genel durum nas?l?", "stock_summary", False),
    ("Aktif ?r?n say?s? ka??", "stock_summary", False),
    ("Stok ?zeti ver", "stock_summary", False),
    ("Mevcut stok durumunu ?zetle", "stock_summary", False),
    # 28-30: Yazma / aksiyon talepleri (onay zorunlu)
    ("Gelecek ay i?in yeni tahmin ?ret", "generate_forecasts", True),
    ("Depoya 50 adet stok giri?i yap", "record_stock_movement", True),
    ("Kritik ?r?nler i?in sipari? tasla?? olu?tur", "create_purchase_draft", True),
]


def test_thirty_question_routing_accuracy():
    assert len(THIRTY_CASES) == 30
    correct = 0
    for query, expected_target, expected_write in THIRTY_CASES:
        target, is_write, _ = route_intent(query)
        if target == expected_target and is_write == expected_write:
            correct += 1
    accuracy = (correct / len(THIRTY_CASES)) * 100
    assert accuracy >= 95.0, f"Beklenen do?ruluk alt?nda kald?: {accuracy:.1f}%"


def test_role_enforcement_and_write_confirmation(monkeypatch):
    monkeypatch.setattr("app.services.assistant_service.StockService", _DummyStockService)
    monkeypatch.setattr("app.services.assistant_service.ForecastService", _DummyForecastService)
    monkeypatch.setattr("app.services.assistant_service.ReportService", _DummyReportService)

    svc = AssistantService(db=object())
    admin = SimpleNamespace(id=1, role=UserRole.ADMIN)
    warehouse = SimpleNamespace(id=2, role=UserRole.WAREHOUSE)

    # Depo sorumlusu yaln?zca admin gerektiren tahmin/rapor sorgusunda engellenir
    with pytest.raises(ForbiddenError):
        svc.ask(warehouse, "Hangi kategoride gelecek ay stoksuz kalabiliriz?")

    # Depo sorumlusu stok ?zetine eri?ebilir
    res_wh = svc.ask(warehouse, "Genel stok ?zeti nedir?")
    assert res_wh["status"] == "ok"
    assert res_wh["requires_confirmation"] is False
    assert res_wh["tool"] == "stock_summary"

    # Yazma niyeti onays?z ?al??t?r?lmaz, onay bekler
    res_write = svc.ask(admin, "Kritik ?r?nler i?in sipari? tasla?? olu?tur")
    assert res_write["requires_confirmation"] is True
    assert res_write["status"] == "confirmation_required"
    assert res_write["data"] is None


def test_confirm_action_endpoint_logic() -> None:
    svc = AssistantService(db=None)  # type: ignore[arg-type]
    admin = SimpleNamespace(role="ADMIN", email="admin@erp.local")
    res = svc.confirm_action(admin, "create_purchase_draft", "Kritik ?r?nler i?in sipari? tasla?? olu?tur")
    assert res["status"] == "confirmed"
    assert res["requires_confirmation"] is False
