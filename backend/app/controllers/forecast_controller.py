from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.routing import SessionReleasingRoute
from app.models import User, UserRole
from app.schemas.common import Page, PageParams
from app.schemas.forecast import ForecastOut, ForecastRunResult
from app.services.forecast_service import MAX_WEEKS_AHEAD, ForecastService

router = APIRouter(prefix="/forecasts", tags=["Tahminler"], route_class=SessionReleasingRoute)

admin_only = require_roles(UserRole.ADMIN)


@router.get("", response_model=Page[ForecastOut])
def list_forecasts(
    page: PageParams = Depends(),
    category_id: int | None = None,
    week_from: date | None = Query(None, alias="from", description="Bu tarihten itibaren tahmin edilen haftalar"),
    week_to: date | None = Query(None, alias="to", description="Bu tarihe kadar tahmin edilen haftalar"),
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Kategori bazlı haftalık talep tahminleri; en yeni hafta önce."""
    return ForecastService(db).list(page, category_id=category_id, week_from=week_from, week_to=week_to)


@router.post("/run", response_model=ForecastRunResult)
def run_forecasts(
    weeks_ahead: int = Query(4, ge=1, le=MAX_WEEKS_AHEAD),
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Tahminleri hemen üretir (haftalık komutun elle çalıştırılması); var olan tahminlerin üzerine yazar."""
    return ForecastService(db).generate(weeks_ahead=weeks_ahead)
