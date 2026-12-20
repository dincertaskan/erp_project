from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.routing import SessionReleasingRoute
from app.models import PurchaseOrderStatus, User, UserRole
from app.schemas.common import Page, PageParams
from app.schemas.purchasing import (
    DraftsRequest,
    DraftsResult,
    PurchaseOrderDetail,
    PurchaseOrderListItem,
    PurchaseOrderRequest,
    ReceiveRequest,
)
from app.services.purchase_order_service import PurchaseOrderService

router = APIRouter(prefix="/purchase-orders", tags=["Satın Alma"], route_class=SessionReleasingRoute)

staff = require_roles(UserRole.ADMIN, UserRole.WAREHOUSE)
admin_only = require_roles(UserRole.ADMIN)


@router.get("", response_model=Page[PurchaseOrderListItem])
def list_purchase_orders(
    page: PageParams = Depends(),
    status: list[PurchaseOrderStatus] = Query(default=[]),
    supplier_id: int | None = None,
    product_id: int | None = None,
    search: str | None = Query(None, max_length=40),
    late: bool = False,
    _: User = Depends(staff),
    db: Session = Depends(get_db),
):
    """Satın alma siparişleri, en yeni önce. late=true: teslim beklenen ve beklenen tarihi geçmiş olanlar.
    product_id: yalnızca o ürünün satırı bulunan siparişler."""
    return PurchaseOrderService(db).list(
        page, statuses=status, supplier_id=supplier_id, search=search, late=late, product_id=product_id
    )


@router.post("", response_model=PurchaseOrderDetail, status_code=201)
def create_purchase_order(data: PurchaseOrderRequest, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Taslak sipariş. Birim maliyet boşsa ürünün maliyet fiyatı kullanılır."""
    return PurchaseOrderService(db).create(actor, data)


@router.post("/drafts", response_model=DraftsResult, status_code=201)
def create_drafts(data: DraftsRequest, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """(ürün, miktar) listesinden, ürünlerin varsayılan tedarikçisine göre gruplanmış taslaklar."""
    return PurchaseOrderService(db).create_drafts(actor, data.items, data.note)


@router.get("/{order_id}", response_model=PurchaseOrderDetail)
def get_purchase_order(order_id: int, _: User = Depends(staff), db: Session = Depends(get_db)):
    return PurchaseOrderService(db).detail(order_id)


@router.put("/{order_id}", response_model=PurchaseOrderDetail)
def update_purchase_order(
    order_id: int, data: PurchaseOrderRequest, actor: User = Depends(admin_only), db: Session = Depends(get_db)
):
    """Yalnızca taslak sipariş düzenlenebilir; satırlar verilen listeyle değiştirilir."""
    return PurchaseOrderService(db).update(actor, order_id, data)


@router.post("/{order_id}/send", response_model=PurchaseOrderDetail)
def send_purchase_order(order_id: int, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Taslak → sipariş verildi. Beklenen tarih boşsa bugün + tedarik süresi."""
    return PurchaseOrderService(db).send(actor, order_id)


@router.post("/{order_id}/receive", response_model=PurchaseOrderDetail)
def receive_purchase_order(
    order_id: int,
    data: ReceiveRequest | None = None,
    actor: User = Depends(staff),
    db: Session = Depends(get_db),
):
    """Teslim alınan miktarları "purchase_in" hareketiyle stoğa işler. Gövde yoksa kalan miktarların tamamı."""
    return PurchaseOrderService(db).receive(actor, order_id, data or ReceiveRequest())


@router.post("/{order_id}/cancel", response_model=PurchaseOrderDetail)
def cancel_purchase_order(order_id: int, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    return PurchaseOrderService(db).cancel(actor, order_id)
