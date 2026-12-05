from datetime import date, datetime

from app.schemas.common import ApiModel


class ForecastOut(ApiModel):
    id: int
    category_id: int
    category_name: str
    forecast_week: date
    horizon: int
    model_name: str
    q10: float
    q50: float
    q90: float
    generated_at: datetime


class ForecastRunResult(ApiModel):
    model_name: str
    week: date
    weeks_ahead: int
    categories: int
    rows: int
