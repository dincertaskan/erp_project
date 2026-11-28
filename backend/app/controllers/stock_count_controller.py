from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.routing import SessionReleasingRoute
from app.models import StockCountStatus, User, UserRole
from app.schemas.common import Page, PageParams
from app.schemas.stock_count import (
    StockCountCreate,
    StockCountDetail,
    StockCountLineBody,
    StockCountLineOut,
    StockCountListItem,
)
from app.services.stock_count_service import StockCountService

router = APIRouter(prefix="/stock/counts", tags=["Stok Sayımı"], route_class=SessionReleasingRoute)

staff = require_roles(UserRole.ADMIN, UserRole.WAREHOUSE)


@router.get("", response_model=Page[StockCountListItem])
def list_counts(
    page: PageParams = Depends(),
    status: StockCountStatus | None = None,
    _: User = Depends(staff),
    db: Session = Depends(get_db),
):
    """Sayım oturumları; açık (taslak) olanlar önce, sonra en yeni."""
    return StockCountService(db).list(page, status=status)


@router.post("", response_model=StockCountDetail, status_code=201)
def create_count(data: StockCountCreate, actor: User = Depends(staff), db: Session = Depends(get_db)):
    return StockCountService(db).create(actor, data)


@router.get("/{count_id}", response_model=StockCountDetail)
def get_count(count_id: int, _: User = Depends(staff), db: Session = Depends(get_db)):
    return StockCountService(db).detail(count_id)


@router.put("/{count_id}/lines", response_model=StockCountLineOut)
def upsert_line(count_id: int, data: StockCountLineBody, _: User = Depends(staff), db: Session = Depends(get_db)):
    """Ürünün sayılan miktarını girer; ürün sayımda varsa miktarı güncellenir."""
    return StockCountService(db).upsert_line(count_id, data)


@router.delete("/{count_id}/lines/{product_id}", status_code=204)
def delete_line(count_id: int, product_id: int, _: User = Depends(staff), db: Session = Depends(get_db)):
    StockCountService(db).delete_line(count_id, product_id)


@router.post("/{count_id}/complete", response_model=StockCountDetail)
def complete_count(count_id: int, actor: User = Depends(staff), db: Session = Depends(get_db)):
    """Farkları "Sayım düzeltmesi" hareketiyle stoğa işler. Fark, tamamlanma anındaki stoğa göre hesaplanır."""
    return StockCountService(db).complete(actor, count_id)


@router.post("/{count_id}/cancel", response_model=StockCountDetail)
def cancel_count(count_id: int, actor: User = Depends(staff), db: Session = Depends(get_db)):
    """Taslak sayımı stoğa dokunmadan kapatır."""
    return StockCountService(db).cancel(actor, count_id)
