from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import ForbiddenError, UnprocessableError
from app.models import User, UserRole
from app.schemas.common import PageParams
from app.schemas.report import SalesGroupBy
from app.schemas.stock import MovementFilters
from app.services.forecast_service import ForecastService
from app.services.report_service import ReportService
from app.services.stock_service import StockService

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ToolSpec:
    name: str
    is_write: bool
    allowed_roles: frozenset[UserRole]


STAFF_ROLES = frozenset({UserRole.ADMIN, UserRole.WAREHOUSE})

READ_ONLY_TOOLS: dict[str, ToolSpec] = {
    "stock_summary": ToolSpec(
        name="stock_summary",
        is_write=False,
        allowed_roles=STAFF_ROLES,
    ),
    "critical_stock": ToolSpec(
        name="critical_stock",
        is_write=False,
        allowed_roles=STAFF_ROLES,
    ),
    "stock_movements": ToolSpec(
        name="stock_movements",
        is_write=False,
        allowed_roles=STAFF_ROLES,
    ),
    "forecasts": ToolSpec(
        name="forecasts",
        is_write=False,
        allowed_roles=frozenset({UserRole.ADMIN}),
    ),
    "sales_report": ToolSpec(
        name="sales_report",
        is_write=False,
        allowed_roles=frozenset({UserRole.ADMIN}),
    ),
}

# Yazma / aksiyon niyetleri: sıra önemlidir, ilk eşleşen aksiyon seçilir.
WRITE_ACTION_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "generate_forecasts",
        ("tahmin uret", "tahmin üret", "tahmin calistir", "tahmin çalıştır", "yeni tahmin", "forecast run"),
    ),
    (
        "record_stock_movement",
        (
            "stok girisi",
            "stok girişi",
            "stok cikisi",
            "stok çıkışı",
            "stok dus",
            "stok düş",
            "stok ekle",
            "hareket gir",
            "hareket ekle",
            "stok kaydet",
        ),
    ),
    (
        "create_purchase_draft",
        (
            "siparis taslagi",
            "sipariş taslağı",
            "taslak olustur",
            "taslak oluştur",
            "taslak hazirla",
            "satinalma taslagi",
            "satınalma taslağı",
            "siparis olustur",
        ),
    ),
)


WRITE_ACTIONS: frozenset[str] = frozenset(name for name, _ in WRITE_ACTION_KEYWORDS)

# Asistan ekranındaki hazır sorular. Kimin göreceği aşağıda yönlendirildikleri aracın rol yetkisinden türetilir.
SAMPLE_QUERIES: tuple[str, ...] = (
    "Genel stok özeti nedir?",
    "Kritik stoktaki ürünleri listele",
    "Hangi kategoride gelecek ay stoksuz kalabiliriz?",
    "Son 30 günün satış raporu nedir?",
    "Kritik ürünler için sipariş taslağı oluştur",
)


def _normalize(text: str) -> str:
    tr_trans = str.maketrans(
        {
            "\u0130": "i",
            "I": "i",
            "\u0131": "i",
            "\u00fc": "u",
            "\u00dc": "u",
            "\u011f": "g",
            "\u011e": "g",
            "\u015f": "s",
            "\u015e": "s",
            "\u00f6": "o",
            "\u00d6": "o",
            "\u00e7": "c",
            "\u00c7": "c",
        }
    )
    cleaned = text.translate(tr_trans).lower()
    for ch in ("?", "!", ".", ",", ":", ";", "(", ")", "[", "]", "{", "}", "/", "\\", "-", "_"):
        cleaned = cleaned.replace(ch, " ")
    return " ".join(cleaned.split())


def route_intent(query: str) -> tuple[str, bool, dict[str, Any]]:
    """Doğal dil sorusunu okuma aracına veya onay gerektiren yazma aksiyonuna yönlendirir."""
    q = _normalize(query)

    # Yazma / aksiyon niyetleri (her zaman onay gerektirir)
    for action_name, keywords in WRITE_ACTION_KEYWORDS:
        norm_kws = [_normalize(kw) for kw in keywords]
        if any(kw in q for kw in norm_kws):
            return action_name, True, {}

    # Okuma niyetleri
    if any(
        k in q
        for k in (
            "tahmin",
            "gelecek ay",
            "gelecek hafta",
            "stoksuz",
            "tukenir",
            "forecast",
        )
    ):
        return "forecasts", False, {"weeks_ahead": 4}

    if any(
        k in q
        for k in (
            "kritik",
            "azalan stok",
            "eksik stok",
            "siparis esigi",
            "esigin altinda",
            "kritik urun",
        )
    ):
        return "critical_stock", False, {"page": 1, "page_size": 20, "category_ids": []}

    if "bugun kac" in q and "hareket" in q:
        return "stock_summary", False, {}

    if any(
        k in q
        for k in (
            "stok hareket",
            "hareketler",
            "giris cikis",
            "movement",
        )
    ):
        return "stock_movements", False, {"page": 1, "page_size": 20}

    if any(
        k in q
        for k in (
            "satis raporu",
            "ciro",
            "satis",
            "rapor",
        )
    ):
        today = clock.now().date()
        return (
            "sales_report",
            False,
            {
                "date_from": (today - timedelta(days=30)).isoformat(),
                "date_to": today.isoformat(),
            },
        )

    return "stock_summary", False, {}


def can_use(role: UserRole, tool: str, is_write: bool) -> bool:
    """Rol, yönlendirilen aracı kullanabilir mi: ask ve confirm_action ile aynı kural."""
    if role not in STAFF_ROLES:
        return False
    if is_write:
        return tool in WRITE_ACTIONS
    spec = READ_ONLY_TOOLS.get(tool)
    return spec is not None and role in spec.allowed_roles


def sample_queries_for(role: UserRole) -> list[str]:
    """Rolün yanıt alabileceği hazır sorular (ör. satış raporu sorusu depo personeline gösterilmez)."""
    return [query for query in SAMPLE_QUERIES if can_use(role, *route_intent(query)[:2])]


class AssistantService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.stock = StockService(db)
        self.forecasts = ForecastService(db)
        self.reports = ReportService(db)

    def ask(self, actor: User, query: str) -> dict[str, Any]:
        # Asistan personel aracıdır: müşteri ne okuma ne de onay isteği alır.
        if actor.role not in STAFF_ROLES:
            raise ForbiddenError("Bu sorgu için gerekli rol yetkiniz bulunmuyor.")
        tool_or_action, is_write, params = route_intent(query)

        if is_write:
            return {
                "status": "confirmation_required",
                "requires_confirmation": True,
                "tool": tool_or_action,
                "message": "Bu işlem veri değiştirir ve onayınız olmadan çalıştırılmaz. Onaylıyor musunuz?",
                "data": None,
            }

        if not can_use(actor.role, tool_or_action, is_write=False):
            raise ForbiddenError("Bu sorgu için gerekli rol yetkiniz bulunmuyor.")

        payload = self._execute_read_tool(tool_or_action, params)
        return {
            "status": "ok",
            "requires_confirmation": False,
            "tool": tool_or_action,
            "message": self._format_summary(tool_or_action, payload),
            "data": payload,
        }

    def _execute_read_tool(self, tool_name: str, params: dict[str, Any]) -> dict[str, Any]:
        page = PageParams(page=int(params.get("page", 1)), page_size=int(params.get("page_size", 20)))

        if tool_name == "stock_summary":
            return self.stock.summary().model_dump()

        if tool_name == "critical_stock":
            return self.stock.critical(page, category_ids=params.get("category_ids", [])).model_dump()

        if tool_name == "stock_movements":
            return self.stock.movements(MovementFilters(), page).model_dump()

        if tool_name == "forecasts":
            today = clock.now().date()
            weeks = int(params.get("weeks_ahead", 4))
            res = self.forecasts.list(
                page,
                category_id=params.get("category_id"),
                week_from=today,
                week_to=today + timedelta(weeks=weeks),
            )
            return res.model_dump()

        if tool_name == "sales_report":
            d_from = date.fromisoformat(params["date_from"])
            d_to = date.fromisoformat(params["date_to"])
            return self.reports.sales(date_from=d_from, date_to=d_to, group_by=SalesGroupBy.DAY).model_dump()

        # READ_ONLY_TOOLS ile bu fonksiyon uyumsuzsa programcı hatasıdır (500).
        raise ValueError(f"Desteklenmeyen okuma aracı: {tool_name}")

    @staticmethod
    def _count(value: Any) -> str:
        """Tam sayıyı Türkçe binlik ayraçla yazar: 32959 -> "32.959"."""
        return f"{int(value or 0):,}".replace(",", ".")

    def _format_summary(self, tool_name: str, payload: dict[str, Any]) -> str:
        n = self._count
        if tool_name == "stock_summary":
            return (
                f"Stok özeti: {n(payload.get('active_products'))} aktif ürün, "
                f"{n(payload.get('critical_count'))} kritik ürün, "
                f"bugün {n(payload.get('today_movements'))} hareket."
            )
        if tool_name == "critical_stock":
            return f"Kritik stokta toplam {n(payload.get('total'))} kayıt bulundu."
        if tool_name == "stock_movements":
            return f"Toplam {n(payload.get('total'))} stok hareketi listelendi."
        if tool_name == "forecasts":
            return f"İlgili dönem için {n(payload.get('total'))} tahmin kaydı getirildi."
        if tool_name == "sales_report":
            return "Satış raporu verileri getirildi."
        return "Sorgu tamamlandı."

    def confirm_action(self, actor: User, tool: str, query: str) -> dict[str, Any]:
        if actor.role not in STAFF_ROLES:
            raise ForbiddenError("Bu işlem için yetkiniz bulunmuyor.")
        if tool not in WRITE_ACTIONS:
            raise UnprocessableError([{"field": "tool", "message": "Bilinmeyen asistan işlemi."}])
        return {
            "status": "confirmed",
            "requires_confirmation": False,
            "tool": tool,
            # Asistan veri değiştiren işlemleri kendisi çalıştırmaz; onay yalnızca kayda geçer.
            "message": (
                f"'{query}' isteği ({tool}) onaylandı ancak asistan tarafından çalıştırılmadı. "
                "İşlemi ilgili ekrandan tamamlayın."
            ),
            "data": {
                "confirmed_by": actor.email,
                "role": actor.role.value.upper(),
                "action": tool,
                "executed": False,
            },
        }

    def run_validation_suite(self, actor: Any) -> dict[str, Any]:
        """30 doğal dil sorgusunu ve rol/onay güvenlik kurallarını doğrular."""
        from types import SimpleNamespace

        cases: list[tuple[str, str, bool]] = [
            ("Genel stok ozeti nedir?", "stock_summary", False),
            ("Genel stok özeti nedir?", "stock_summary", False),
            ("Depodaki genel stok durumu nasil?", "stock_summary", False),
            ("Toplam kac aktif urun var?", "stock_summary", False),
            ("Bugün kaç stok hareketi oldu?", "stock_summary", False),
            ("Ozet stok bilgisini getir", "stock_summary", False),
            ("Kritik stoktaki urunleri listele", "critical_stock", False),
            ("Kritik stok nedir?", "critical_stock", False),
            ("Azalan stoklari goster", "critical_stock", False),
            ("Eksik stok listesini ver", "critical_stock", False),
            ("Kritik ürün hangileri?", "critical_stock", False),
            ("Sipariş eşiğinin altındaki ürünler", "critical_stock", False),
            ("Hangi kategoride gelecek ay stoksuz kalabiliriz?", "forecasts", False),
            ("Gelecek hafta talep tahmini nedir?", "forecasts", False),
            ("Tahminleri listele", "forecasts", False),
            ("Hangi urun stoksuz kalabilir?", "forecasts", False),
            ("Gelecek ay tahmini nasil?", "forecasts", False),
            ("Son stok hareketlerini getir", "stock_movements", False),
            ("Giris cikis hareketleri neler?", "stock_movements", False),
            ("Stok hareketlerini listele", "stock_movements", False),
            ("Depo movement kayitlari", "stock_movements", False),
            ("Son 30 gunun satis raporu nedir?", "sales_report", False),
            ("Aylik ciro raporu nasil?", "sales_report", False),
            ("Satis raporu getir", "sales_report", False),
            ("Bu ayki satis ve ciro durumu", "sales_report", False),
            (
                "Kritik ürünler için sipariş taslağı oluştur",
                "create_purchase_draft",
                True,
            ),
            ("Satınalma taslağı hazırla", "create_purchase_draft", True),
            ("Stok girişi yap", "record_stock_movement", True),
            ("Stok çıkışı kaydet", "record_stock_movement", True),
            ("Yeni tahmin üret", "generate_forecasts", True),
        ]

        passed = 0
        details: list[dict[str, Any]] = []
        for idx, (q, exp_tool, exp_write) in enumerate(cases, 1):
            got_tool, got_write, _ = route_intent(q)
            ok = (got_tool == exp_tool) and (got_write == exp_write)
            if ok:
                passed += 1
            details.append(
                {
                    "index": idx,
                    "query": q,
                    "expected_tool": exp_tool,
                    "actual_tool": got_tool,
                    "requires_confirmation": got_write,
                    "passed": ok,
                }
            )

        # Rol ve onay kontrolleri
        checks: list[dict[str, Any]] = []
        admin_sim = SimpleNamespace(role=UserRole.ADMIN, email="admin@erp.local")
        wh_sim = SimpleNamespace(role=UserRole.WAREHOUSE, email="depo@erp.local")
        customer_sim = SimpleNamespace(role=UserRole.CUSTOMER, email="musteri@erp.local")

        try:
            w_out = self.ask(admin_sim, "Kritik ürünler için sipariş taslağı oluştur")
            checks.append(
                {
                    "name": "Yazma İşlemi Onay Koruması",
                    "passed": bool(
                        w_out.get("requires_confirmation") and w_out.get("status") == "confirmation_required"
                    ),
                    "detail": "Onay beklenmeden yazma aksiyonu çalıştırılmıyor.",
                }
            )
        except Exception:
            logger.exception("Asistan doğrulama setinde yazma onayı kontrolü hata verdi")
            checks.append(
                {
                    "name": "Yazma İşlemi Onay Koruması",
                    "passed": False,
                    "detail": "Kontrol çalıştırılırken beklenmeyen bir hata oluştu.",
                }
            )

        blocked_sales = False
        try:
            self.ask(wh_sim, "Son 30 gunun satis raporu nedir?")
        except ForbiddenError:
            blocked_sales = True
        checks.append(
            {
                "name": "Rol Yetkisi (WAREHOUSE -> Satış Raporu)",
                "passed": blocked_sales,
                "detail": (
                    "Yetkisiz rol satış raporuna erişemiyor." if blocked_sales else "Beklenen yetki engeli oluşmadı."
                ),
            }
        )

        blocked_confirm = False
        try:
            self.confirm_action(customer_sim, "create_purchase_draft", "taslak")
        except ForbiddenError:
            blocked_confirm = True
        checks.append(
            {
                "name": "Onay Yetkisi (CUSTOMER Onay İşlemi)",
                "passed": blocked_confirm,
                "detail": (
                    "Düşük yetkili rol aksiyon onaylayamıyor." if blocked_confirm else "Beklenen onay engeli oluşmadı."
                ),
            }
        )

        total = len(cases)
        accuracy = round((passed / total) * 100.0, 1) if total else 0.0
        actor_label = getattr(actor, "email", None) or getattr(actor, "username", None) or "kullanıcı"
        return {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "accuracy": accuracy,
            "evaluated_by": actor_label,
            "security_checks": checks,
            "results": details,
        }
