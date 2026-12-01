from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.routing import SessionReleasingRoute
from app.models import User, UserRole
from app.schemas.forecast import ForecastItemOut, ForecastRunResult
from app.services.forecast_service import DEFAULT_MODEL_NAME, ForecastService

router = APIRouter(prefix="/forecasts", tags=["Tahminler"], route_class=SessionReleasingRoute)

admin_only = require_roles(UserRole.ADMIN)


@router.get("", response_model=list[ForecastItemOut])
def get_forecasts(
    category_id: int | None = Query(default=None),
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Kategori bazli haftalik talep tahminlerini dondurur (yalnizca yonetici)."""
    return ForecastService(db).list_forecasts(category_id=category_id)


@router.post("/run", response_model=ForecastRunResult, status_code=201)
def trigger_forecast_run(
    weeks_ahead: int = Query(default=4, ge=1, le=12),
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Tahmin uretim isini manuel tetikler (yalnizca yonetici)."""
    count = ForecastService(db).generate_weekly_forecasts(weeks_ahead=weeks_ahead)
    return ForecastRunResult(model_name=DEFAULT_MODEL_NAME, weeks_ahead=weeks_ahead, inserted_or_updated=count)
