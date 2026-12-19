import re
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Self

from pydantic import AfterValidator, Field, field_validator, model_validator

from app.models import OrderStatus, PaymentMethod, RecordSource
from app.schemas.catalog import CategoryRef, MovementOut
from app.schemas.common import ApiModel, Page, RequestModel
from app.schemas.stock import ProductRef


class OrderAction(StrEnum):
    APPROVE = "approve"
    SHIP = "ship"
    COMPLETE = "complete"
    CANCEL = "cancel"


# --- İstekler ---


class OrderItemRequest(RequestModel):
    product_id: int
    quantity: int = Field(gt=0, le=10_000)


class OrderCreateRequest(RequestModel):
    customer_id: int
    items: list[OrderItemRequest] = Field(min_length=1, max_length=100)
    payment_method: PaymentMethod
    # Boş bırakılırsa müşterinin kayıtlı adresi kullanılır.
    shipping_address: str | None = Field(None, max_length=1000)
    note: str | None = Field(None, max_length=1000)

    @field_validator("items")
    @classmethod
    def unique_products(cls, items: list[OrderItemRequest]) -> list[OrderItemRequest]:
        ids = [item.product_id for item in items]
        if len(ids) != len(set(ids)):
            raise ValueError("Aynı ürün siparişe birden fazla kez eklenemez; adedi artırın.")
        return items


# Kargo takip numarası: yalnızca harf, rakam ve tire (PBI-59)
TRACKING_NUMBER_PATTERN = re.compile(r"[A-Za-z0-9-]{5,40}")
CARRIER_MAX_LENGTH = 40


def _tracking_number(value: str) -> str:
    if not TRACKING_NUMBER_PATTERN.fullmatch(value):
        raise ValueError("Takip numarası 5-40 karakter olmalı; yalnızca harf, rakam ve tire içerebilir.")
    return value


TrackingNumber = Annotated[str, AfterValidator(_tracking_number)]
Carrier = Annotated[str | None, Field(max_length=CARRIER_MAX_LENGTH), AfterValidator(lambda value: value or None)]


class ShipmentRequest(RequestModel):
    tracking_number: TrackingNumber
    carrier: Carrier = None


# --- Yanıtlar ---


class CustomerRef(ApiModel):
    id: int
    full_name: str


class CustomerCard(CustomerRef):
    email: str
    phone: str | None
    company_name: str | None
    address: str | None
    city: str | None


class Shortage(ApiModel):
    product_id: int
    sku: str
    name: str
    requested: int
    available: int


class OrderListItem(ApiModel):
    id: int
    order_code: str
    created_at: datetime
    status: OrderStatus
    customer: CustomerRef
    item_count: int
    total_amount: Decimal
    payment_method: PaymentMethod
    source: RecordSource
    # Yalnızca Onay Bekliyor durumunda dolu: bütün kalemlerin stoğu yetiyorsa true, yetmiyorsa false
    stock_sufficient: bool | None
    allowed_actions: list[OrderAction]


class OrderPage(Page[OrderListItem]):
    counts_by_status: dict[OrderStatus, int]


class OrderItemProduct(ProductRef):
    image_url: str | None
    category: CategoryRef
    stock: int


class OrderItemOut(ApiModel):
    id: int
    product: OrderItemProduct
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class UserRef(ApiModel):
    id: int
    full_name: str


class StatusHistoryOut(ApiModel):
    from_status: OrderStatus | None
    to_status: OrderStatus
    changed_at: datetime
    changed_by: UserRef | None


class OrderMovementOut(MovementOut):
    product: ProductRef


class DeliveryEstimate(ApiModel):
    earliest: date
    latest: date


class OrderDetail(OrderListItem):
    customer: CustomerCard
    shipping_address: str | None
    note: str | None
    created_by: UserRef | None
    approved_at: datetime | None
    shipped_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    tracking_number: str | None
    carrier: str | None
    # Yalnızca Kargolandı durumunda dolu
    estimated_delivery: DeliveryEstimate | None
    items: list[OrderItemOut]
    history: list[StatusHistoryOut]
    movements: list[OrderMovementOut]
    # Onay bekleyen siparişte stoğu yetmeyen kalemler (onaydan önce uyarı için)
    shortages: list[Shortage]


# --- Toplu depo işlemleri (PBI-56) ---

MAX_BULK_ORDERS = 200


class OrderIdsRequest(RequestModel):
    order_ids: list[int] = Field(min_length=1, max_length=MAX_BULK_ORDERS)

    @field_validator("order_ids")
    @classmethod
    def unique_ids(cls, ids: list[int]) -> list[int]:
        # Aynı sipariş iki kez gönderilirse bir kez sayılır; sıra korunur.
        return list(dict.fromkeys(ids))


class BulkShipment(ShipmentRequest):
    order_id: int


class BulkShipRequest(OrderIdsRequest):
    # Takip numarası girilmeyen siparişler de kargolanır; numara sonradan eklenebilir.
    shipments: list[BulkShipment] = Field(default_factory=list, max_length=MAX_BULK_ORDERS)

    @model_validator(mode="after")
    def shipments_match_orders(self) -> Self:
        ids = [shipment.order_id for shipment in self.shipments]
        if len(ids) != len(set(ids)):
            raise ValueError("Bir sipariş için birden fazla takip numarası gönderilemez.")
        if not set(ids) <= set(self.order_ids):
            raise ValueError("Takip numaraları yalnızca seçilen siparişler için gönderilebilir.")
        return self


class OrderRef(ApiModel):
    id: int
    order_code: str


class PickListOrder(OrderRef):
    customer: CustomerRef
    item_count: int


class PickListOrderQuantity(OrderRef):
    quantity: int


class PickListLine(ApiModel):
    product_id: int
    sku: str
    name: str
    quantity: int
    # Ürünün hangi siparişte kaç adet olduğu
    orders: list[PickListOrderQuantity]


class PickList(ApiModel):
    orders: list[PickListOrder]
    # Ürün başına toplam adet, SKU'ya göre sıralı
    lines: list[PickListLine]
    total_quantity: int


class BulkShipResult(ApiModel):
    shipped: list[OrderRef]
