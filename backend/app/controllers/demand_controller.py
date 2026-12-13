from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.routing import SessionReleasingRoute
from app.models import User, UserRole
from app.schemas.shop import DemandRequestBody, DemandRequestOut, MyDemandRequest
from app.services.demand_service import DemandService

router = APIRouter(tags=["Mağaza"], route_class=SessionReleasingRoute)

customer_only = require_roles(UserRole.CUSTOMER)


@router.post("/catalog/products/{product_id}/demand", response_model=DemandRequestOut)
def request_demand(
    product_id: int,
    data: DemandRequestBody | None = None,
    user: User = Depends(customer_only),
    db: Session = Depends(get_db),
):
    """Stoğa gelince haber ver: yalnızca stokta olmayan ürün için. Açık talep varsa miktarı güncellenir."""
    return DemandService(db, user).request(product_id, data.quantity if data is not None else 1)


@router.delete("/catalog/products/{product_id}/demand", status_code=204)
def withdraw_demand(product_id: int, user: User = Depends(customer_only), db: Session = Depends(get_db)):
    DemandService(db, user).withdraw(product_id)


@router.get("/me/demand-requests", response_model=list[MyDemandRequest])
def my_demand_requests(user: User = Depends(customer_only), db: Session = Depends(get_db)):
    """Açık talepler ve kapatılmamış stok bildirimleri (notified_at dolu olanlar stoğa girmiştir)."""
    return DemandService(db, user).mine()


@router.post("/me/demand-requests/seen", status_code=204)
def mark_demand_notices_seen(user: User = Depends(customer_only), db: Session = Depends(get_db)):
    """Stoğa giren ürün bildirimini kapatır."""
    DemandService(db, user).mark_seen()
