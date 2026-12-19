from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import RequestModel
from app.schemas.purchasing import MAX_ORDER_QTY

# Maliyetler yalnızca oranlanır (q* = eksik / (eksik + elde tutma)); sonsuz ya da NaN değer q*'ı bozar.
MAX_COST = 1_000_000


class RecommendationGenerateRequest(RequestModel):
    category_id: int | None = None
    horizon_weeks: int = Field(default=2, ge=1, le=8)
    holding_cost: float = Field(default=1.0, ge=0, le=MAX_COST, allow_inf_nan=False)
    shortage_cost: float = Field(default=5.0, gt=0, le=MAX_COST, allow_inf_nan=False)


class RecommendationGenerateResponse(BaseModel):
    """skipped toplam atlanan ürün sayısıdır; her ürün tek sebeple sayılır (sıra: bekleyen öneri, açık satın alma
    siparişi, yakında reddedilmiş öneri)."""

    created: int
    skipped: int
    skipped_pending: int = 0
    skipped_open_order: int = 0
    skipped_recently_rejected: int = 0


class RecommendationDecisionRequest(RequestModel):
    action: str = Field(pattern="^(approve|adjust|reject)$")
    # Düzeltilen miktar satın alma taslağına yazılır; taslak satırının sınırını aşamaz.
    quantity: int | None = Field(default=None, ge=1, le=MAX_ORDER_QTY)
    note: str | None = Field(default=None, max_length=500)


class ForecastBandPoint(BaseModel):
    forecast_week: date
    q10: float
    q50: float
    q90: float
    model_name: str


class ForecastFeatureContribution(BaseModel):
    feature: str
    label: str
    contribution: float
    direction: str = "neutral"


class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: str
    product_sku: str
    image_url: str | None = None
    category_id: int | None
    category_name: str | None
    forecast_week: date
    recommended_quantity: int
    adjusted_quantity: int | None
    final_quantity: int
    reason: str
    status: str
    decision_note: str | None
    decided_at: datetime | None
    created_at: datetime
    forecast_band: list[ForecastBandPoint] = []
    top_features: list[ForecastFeatureContribution] = []


class AcceptanceMetricsOut(BaseModel):
    total_decided: int
    approved_count: int
    adjusted_count: int
    rejected_count: int
    accepted_count: int
    acceptance_rate: float


class RecommendationDecisionResponse(BaseModel):
    recommendation: RecommendationOut
    drafts_created: int = 0
    draft_codes: list[str] = []
    skipped: list[dict] = []
    metrics: AcceptanceMetricsOut
