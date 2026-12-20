from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.routing import SessionReleasingRoute
from app.models import StockMovementType, User, UserRole
from app.schemas.common import BusinessDateTime, Page, PageParams
from app.schemas.stock import (
    CriticalCount,
    CriticalProductOut,
    MovementFilters,
    MovementListItem,
    StockMovementRequest,
    StockMovementResult,
    StockSummary,
)
from app.schemas.stock_anomaly import AnomalyBenchmarkReportOut, StockAnomalyItem
from app.services.stock_anomaly_service import StockAnomalyService
from app.services.stock_service import StockService

router = APIRouter(prefix="/stock", tags=["Stok"], route_class=SessionReleasingRoute)

staff = require_roles(UserRole.ADMIN, UserRole.WAREHOUSE)
admin_only = require_roles(UserRole.ADMIN)


@router.post("/movements", response_model=StockMovementResult, status_code=201)
def record_movement(data: StockMovementRequest, actor: User = Depends(staff), db: Session = Depends(get_db)):
    """Elle stok girişi ya da çıkışı. İşlemi yapan kişi oturumdan alınır; yetersiz stokta 409 döner."""
    return StockService(db).record(actor, data)


@router.get("/movements", response_model=Page[MovementListItem])
def list_movements(
    page: PageParams = Depends(),
    date_from: BusinessDateTime | None = Query(None, alias="from"),
    date_to: BusinessDateTime | None = Query(None, alias="to"),
    product_id: int | None = None,
    type: list[StockMovementType] = Query(default=[]),
    user_id: int | None = None,
    order_code: str | None = Query(None, max_length=40),
    _: User = Depends(staff),
    db: Session = Depends(get_db),
):
    filters = MovementFilters(
        date_from=date_from,
        date_to=date_to,
        product_id=product_id,
        types=type,
        user_id=user_id,
        order_code=order_code,
    )
    return StockService(db).movements(filters, page)


@router.get("/critical", response_model=Page[CriticalProductOut])
def critical_products(
    page: PageParams = Depends(),
    category_id: list[int] = Query(default=[]),
    _: User = Depends(staff),
    db: Session = Depends(get_db),
):
    """Stoğu kritik eşiğin altındaki (0 < stok < eşik) aktif ürünler, en kritik olan önce."""
    return StockService(db).critical(page, category_ids=category_id)


@router.get("/out-of-stock", response_model=Page[CriticalProductOut])
def out_of_stock_products(
    page: PageParams = Depends(),
    category_id: list[int] = Query(default=[]),
    _: User = Depends(staff),
    db: Session = Depends(get_db),
):
    """Stoğu tükenmiş aktif ürünler (kritik eşiği 0 olanlar dahil). Kritik stok sayısına girmezler."""
    return StockService(db).out_of_stock(page, category_ids=category_id)


@router.get("/critical/count", response_model=CriticalCount)
def critical_count(_: User = Depends(staff), db: Session = Depends(get_db)):
    return CriticalCount(count=StockService(db).critical_count())


@router.get("/summary", response_model=StockSummary)
def stock_summary(_: User = Depends(staff), db: Session = Depends(get_db)):
    return StockService(db).summary()


@router.get("/anomalies", response_model=Page[StockAnomalyItem])
def list_stock_anomalies(
    page: PageParams = Depends(),
    date_from: BusinessDateTime | None = Query(None, alias="from"),
    date_to: BusinessDateTime | None = Query(None, alias="to"),
    product_id: int | None = None,
    min_score: float = Query(0.0, ge=0.0, le=1.0),
    only_anomalies: bool = Query(True),
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Beklenmedik buyuklukteki ya da mesai disi saatteki stok cikislarini skorlar."""
    return StockAnomalyService(db).list_anomalies(
        page,
        product_id=product_id,
        date_from=date_from,
        date_to=date_to,
        min_score=min_score,
        only_anomalies=only_anomalies,
    )


@router.get("/anomalies/benchmark", response_model=AnomalyBenchmarkReportOut)
def stock_anomaly_benchmark(
    seed: int = Query(42, ge=0, le=100_000),
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Yapay hata eklenmis sentetik stok verisinde anomali yakalama oranini raporlar."""
    return StockAnomalyService(db).benchmark_report(seed=seed)
