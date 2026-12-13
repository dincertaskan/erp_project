from datetime import datetime

from app.models.enums import StockMovementType
from app.schemas.common import ApiModel
from app.schemas.stock import ProductRef


class StockAnomalyItem(ApiModel):
    movement_id: int
    product: ProductRef
    user_id: int
    user_name: str
    movement_type: StockMovementType
    quantity: int
    previous_stock: int
    new_stock: int
    description: str | None = None
    created_at: datetime
    local_hour: int
    score: float
    quantity_score: float
    time_score: float
    z_score: float | None = None
    is_anomaly: bool
    reasons: list[str]


class CategoryRecallOut(ApiModel):
    injected: int
    detected: int
    recall: float


class AnomalyBenchmarkReportOut(ApiModel):
    total_movements: int
    normal_count: int
    injected_count: int
    true_positives: int
    false_positives: int
    false_negatives: int
    recall: float
    precision: float
    f1_score: float
    by_category: dict[str, CategoryRecallOut]
