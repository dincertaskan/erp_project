from datetime import date, datetime
from decimal import Decimal

from pydantic import EmailStr, Field, field_validator

from app.models import PurchaseOrderStatus
from app.schemas.catalog import SupplierRef, UserRef
from app.schemas.common import ApiModel, RequestModel
from app.schemas.stock import ProductRef

MAX_ORDER_QTY = 1_000_000
MAX_LINES = 200

# --- Tedarikçiler ---


class SupplierOut(SupplierRef):
    contact_name: str | None
    phone: str | None
    email: str | None
    address: str | None
    note: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    # Varsayılan tedarikçisi bu olan aktif ürün sayısı
    product_count: int = 0


class SupplierRequest(RequestModel):
    name: str = Field(min_length=2, max_length=150)
    contact_name: str | None = Field(None, max_length=100)
    phone: str | None = Field(None, max_length=30)
    email: EmailStr | None = Field(None, max_length=255)
    address: str | None = Field(None, max_length=1000)
    note: str | None = Field(None, max_length=2000)
    is_active: bool = True

    @field_validator("email", mode="before")
    @classmethod
    def blank_email_is_none(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            value = value.strip().lower()
        return value or None

    @field_validator("contact_name", "phone", "address", "note")
    @classmethod
    def empty_to_none(cls, value: str | None) -> str | None:
        return value or None


# --- Satın alma siparişleri ---


class PurchaseOrderLineRequest(RequestModel):
    product_id: int
    quantity: int = Field(gt=0, le=MAX_ORDER_QTY)
    # Boş bırakılırsa ürünün maliyet fiyatı kullanılır.
    unit_cost: Decimal | None = Field(None, ge=0, max_digits=12, decimal_places=2)


class PurchaseOrderRequest(RequestModel):
    supplier_id: int
    # Boş bırakılırsa sipariş gönderilirken sipariş günü + tedarik süresi olarak hesaplanır.
    expected_date: date | None = None
    note: str | None = Field(None, max_length=1000)
    lines: list[PurchaseOrderLineRequest] = Field(min_length=1, max_length=MAX_LINES)

    @field_validator("note")
    @classmethod
    def empty_to_none(cls, value: str | None) -> str | None:
        return value or None

    @field_validator("lines")
    @classmethod
    def unique_products(cls, lines: list[PurchaseOrderLineRequest]) -> list[PurchaseOrderLineRequest]:
        if len({line.product_id for line in lines}) != len(lines):
            raise ValueError("Bir ürün siparişte yalnızca bir kez yer alabilir.")
        return lines


class DraftItem(RequestModel):
    product_id: int
    quantity: int = Field(gt=0, le=MAX_ORDER_QTY)


class DraftsRequest(RequestModel):
    """Ürün ve miktar listesinden, ürünlerin varsayılan tedarikçisine göre gruplanmış taslaklar."""

    items: list[DraftItem] = Field(min_length=1, max_length=MAX_LINES)
    note: str | None = Field(None, max_length=1000)

    @field_validator("note")
    @classmethod
    def empty_to_none(cls, value: str | None) -> str | None:
        return value or None


class ReceiveLine(RequestModel):
    line_id: int
    quantity: int = Field(gt=0, le=MAX_ORDER_QTY)


class ReceiveRequest(RequestModel):
    """lines boşsa kalan miktarların tamamı teslim alınır; verilirse yalnızca o satırlar (kısmi teslim)."""

    lines: list[ReceiveLine] | None = Field(None, max_length=MAX_LINES)

    @field_validator("lines")
    @classmethod
    def unique_lines(cls, lines: list[ReceiveLine] | None) -> list[ReceiveLine] | None:
        if lines is not None and len({line.line_id for line in lines}) != len(lines):
            raise ValueError("Bir satır yalnızca bir kez verilebilir.")
        return lines


class PurchaseOrderLineOut(ApiModel):
    id: int
    product: ProductRef
    quantity: int
    unit_cost: Decimal
    line_total: Decimal
    received_qty: int
    remaining_qty: int


class PurchaseOrderHistoryOut(ApiModel):
    from_status: PurchaseOrderStatus | None
    to_status: PurchaseOrderStatus
    changed_by: UserRef | None
    changed_at: datetime


class PurchaseOrderListItem(ApiModel):
    id: int
    code: str
    status: PurchaseOrderStatus
    supplier: SupplierRef
    order_date: date | None
    expected_date: date | None
    # Teslim bekleniyor ve beklenen tarih geçti
    is_late: bool
    line_count: int
    total_cost: Decimal
    created_at: datetime


class PurchaseOrderDetail(PurchaseOrderListItem):
    note: str | None
    created_by: UserRef | None
    sent_at: datetime | None
    received_at: datetime | None
    cancelled_at: datetime | None
    lines: list[PurchaseOrderLineOut]
    history: list[PurchaseOrderHistoryOut]


class DraftsResult(ApiModel):
    orders: list[PurchaseOrderDetail]
    # Varsayılan tedarikçisi olmayan ya da tedarikçisi pasif olduğu için taslağa eklenmeyen ürünler
    skipped: list[ProductRef]
