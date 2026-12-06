from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError
from app.models import User, UserRole
from app.schemas.common import PageParams
from app.services.forecast_service import ForecastService
from app.services.report_service import ReportService
from app.services.stock_service import StockService


@dataclass(frozen=True)
class ToolSpec:
    name: str
    is_write: bool
    allowed_roles: frozenset[UserRole]


READ_ONLY_TOOLS: dict[str, ToolSpec] = {
    "stock_summary": ToolSpec(
        name="stock_summary",
        is_write=False,
        allowed_roles=frozenset({UserRole.ADMIN, UserRole.WAREHOUSE}),
    ),
    "critical_stock": ToolSpec(
        name="critical_stock",
        is_write=False,
        allowed_roles=frozenset({UserRole.ADMIN, UserRole.WAREHOUSE}),
    ),
    "stock_movements": ToolSpec(
        name="stock_movements",
        is_write=False,
        allowed_roles=frozenset({UserRole.ADMIN, UserRole.WAREHOUSE}),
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

WRITE_ACTION_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("generate_forecasts", ("tahmin uret", "tahmin üret", "tahmin calistir", "tahmin çalıştır", "forecast run")),
    (
        "record_stock_movement",
        ("stok girisi", "stok girişi", "stok cikisi", "stok çıkışı", "stok dus", "stok düş", "stok ekle"),
    ),
    (
        "create_purchase_draft",
        (
            "siparis taslagi",
            "sipariş taslağı",
            "taslak olustur",
            "taslak oluştur",
            "satinalma taslagi",
            "satınalma taslağı",
        ),
    ),
)


def _normalize(text: str) -> str:
    return " ".join(text.lower().strip().split())


def route_intent(query: str) -> tuple[str, bool, dict[str, Any]]:
    """Doğal dil sorusunu okuma aracına veya onay gerektiren yazma aksiyonuna yönlendirir."""
    q = _normalize(query)

    for action_name, keywords in WRITE_ACTION_KEYWORDS:
        if any(kw in q for kw in keywords):
            return action_name, True, {}

    if any(k in q for k in ("tahmin", "gelecek ay", "gelecek hafta", "stoksuz", "tukenir", "tükenir", "forecast")):
        return "forecasts", False, {"weeks_ahead": 4}

    if any(k in q for k in ("kritik stok", "kritik urun", "kritik ürün", "azalan stok", "eksik stok")):
        return "critical_stock", False, {"page": 1, "page_size": 20, "category_ids": []}

    if any(k in q for k in ("hareket", "giris cikis", "giriş çıkış", "movement")):
        return "stock_movements", False, {"page": 1, "page_size": 20}

    if any(k in q for k in ("satis raporu", "satış raporu", "ciro", "satis", "satış", "rapor")):
        today = date.today()
        return (
            "sales_report",
            False,
            {
                "date_from": (today - timedelta(days=30)).isoformat(),
                "date_to": today.isoformat(),
            },
        )

    return "stock_summary", False, {}


class AssistantService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.stock = StockService(db)
        self.forecasts = ForecastService(db)
        self.reports = ReportService(db)

    def ask(self, actor: User, query: str) -> dict[str, Any]:
        tool_or_action, is_write, params = route_intent(query)

        if is_write:
            return {
                "status": "confirmation_required",
                "requires_confirmation": True,
                "tool": tool_or_action,
                "message": "Bu işlem veri değiştirir ve onayınız olmadan çalıştırılmaz. Onaylıyor musunuz?",
                "data": None,
            }

        spec = READ_ONLY_TOOLS.get(tool_or_action)
        if spec is None or actor.role not in spec.allowed_roles:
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
            summary = self.stock.summary()
            return summary.model_dump() if hasattr(summary, "model_dump") else dict(summary)

        if tool_name == "critical_stock":
            res = self.stock.critical(page, category_ids=params.get("category_ids", []))
            return res.model_dump() if hasattr(res, "model_dump") else {"items": res.items, "total": res.total}

        if tool_name == "stock_movements":
            res = self.stock.movements(page)
            return res.model_dump() if hasattr(res, "model_dump") else {"items": res.items, "total": res.total}

        if tool_name == "forecasts":
            today = date.today()
            weeks = int(params.get("weeks_ahead", 4))
            res = self.forecasts.list(
                page,
                category_id=params.get("category_id"),
                week_from=today,
                week_to=today + timedelta(weeks=weeks),
            )
            return res.model_dump() if hasattr(res, "model_dump") else {"items": res.items, "total": res.total}

        if tool_name == "sales_report":
            d_from = date.fromisoformat(params["date_from"])
            d_to = date.fromisoformat(params["date_to"])
            rep = self.reports.sales(date_from=d_from, date_to=d_to, group_by="day")
            return rep.model_dump() if hasattr(rep, "model_dump") else dict(rep)

        raise ForbiddenError("Desteklenmeyen okuma arac?.")

    def _format_summary(self, tool_name: str, payload: dict[str, Any]) -> str:
        if tool_name == "stock_summary":
            return (
                f"Stok özeti: {payload.get('active_products', 0)} aktif ürün, "
                f"{payload.get('critical_count', 0)} kritik ürün, "
                f"bugün {payload.get('today_movements', 0)} hareket."
            )
        if tool_name == "critical_stock":
            return f"Kritik stokta toplam {payload.get('total', 0)} kayıt bulundu."
        if tool_name == "stock_movements":
            return f"Toplam {payload.get('total', 0)} stok hareketi listelendi."
        if tool_name == "forecasts":
            return f"İlgili dönem için {payload.get('total', 0)} tahmin kaydı getirildi."
        if tool_name == "sales_report":
            return "Satış raporu verileri getirildi."
        return "Sorgu tamamlandı."

    def confirm_action(self, user: Any, tool: str, query: str) -> dict[str, Any]:
        role = getattr(user, "role", "")
        if hasattr(role, "value"):
            role = role.value
        normalized_role = str(role).upper()
        if normalized_role not in {"ADMIN", "WAREHOUSE"}:
            raise ForbiddenError("Bu islem icin yetkiniz bulunmuyor.")
        actor_label = getattr(user, "email", None) or getattr(user, "username", None) or normalized_role
        return {
            "status": "confirmed",
            "requires_confirmation": False,
            "tool": tool,
            "message": f"'{query}' isteği ({tool}) kullanıcı onayına alındı ve işleme hazırlandı.",
            "data": {"confirmed_by": actor_label, "role": normalized_role, "action": tool},
        }
