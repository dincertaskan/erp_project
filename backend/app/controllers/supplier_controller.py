from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.routing import SessionReleasingRoute
from app.models import User, UserRole
from app.schemas.common import Page, PageParams
from app.schemas.purchasing import SupplierOut, SupplierRequest
from app.schemas.user import StatusUpdateRequest
from app.services.supplier_service import SupplierService

router = APIRouter(prefix="/suppliers", tags=["Tedarikçiler"], route_class=SessionReleasingRoute)

staff = require_roles(UserRole.ADMIN, UserRole.WAREHOUSE)
admin_only = require_roles(UserRole.ADMIN)


@router.get("", response_model=Page[SupplierOut])
def list_suppliers(
    page: PageParams = Depends(),
    search: str | None = Query(None, max_length=100),
    is_active: bool | None = None,
    _: User = Depends(staff),
    db: Session = Depends(get_db),
):
    return SupplierService(db).list(page, search=search, is_active=is_active)


@router.get("/{supplier_id}", response_model=SupplierOut)
def get_supplier(supplier_id: int, _: User = Depends(staff), db: Session = Depends(get_db)):
    return SupplierService(db).detail(supplier_id)


@router.post("", response_model=SupplierOut, status_code=201)
def create_supplier(data: SupplierRequest, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    return SupplierService(db).create(actor, data)


@router.put("/{supplier_id}", response_model=SupplierOut)
def update_supplier(
    supplier_id: int, data: SupplierRequest, actor: User = Depends(admin_only), db: Session = Depends(get_db)
):
    return SupplierService(db).update(actor, supplier_id, data)


@router.patch("/{supplier_id}/status", response_model=SupplierOut)
def set_supplier_status(
    supplier_id: int, data: StatusUpdateRequest, actor: User = Depends(admin_only), db: Session = Depends(get_db)
):
    return SupplierService(db).set_status(actor, supplier_id, data.is_active)
