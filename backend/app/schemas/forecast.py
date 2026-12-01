from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class ForecastItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category_id: int
    forecast_week: date
    horizon: int
    model_name: str
    q10: float
    q50: float
    q90: float
    created_at: datetime


class ForecastRunResult(BaseModel):
    model_name: str
    weeks_ahead: int
    inserted_or_updated: int
