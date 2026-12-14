import re
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from urllib.parse import urlsplit

from pydantic import Field, field_validator

from app.core.config import settings
from app.models import Product, StockMovementType
from app.schemas.common import ApiModel, RequestModel

HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
SKU_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9-]{1,63}$")
Money = Field(ge=0, max_digits=12, decimal_places=2)
# Öteki miktar alanlarıyla (MAX_ORDER_QTY, MAX_COUNTED_QTY) aynı sınır. purchasing bu modülü içe aktardığı
# için sabit oradan alınamıyor; sınır olmadan int4 sütununu aşan değer veritabanında 500'e düşer.
MAX_STOCK_QTY = 1_000_000


class StockStatus(StrEnum):
    SUFFICIENT = "sufficient"
    CRITICAL = "critical"
    OUT_OF_STOCK = "out_of_stock"


def critical_threshold(product: Product) -> int:
    """stock_repository.critical_threshold'un Python karşılığı: ayar açıksa hesaplanmış eşik, yoksa min_stock."""
    if settings.DYNAMIC_REORDER_POINT and product.reorder_point is not None:
        return product.reorder_point
    return product.min_stock


def stock_status(stock: int, threshold: int) -> StockStatus:
    """stock_repository'deki tanımların Python karşılığı: stok 0 ise tükendi, 0 < stok < eşik ise kritik.

    Eşik critical_threshold ile bulunur. Önyüzdeki getStockStatus de aynı kuralı uygular.
    """
    if stock <= 0:
        return StockStatus.OUT_OF_STOCK
    if stock < threshold:
        return StockStatus.CRITICAL
    return StockStatus.SUFFICIENT


# --- Kategoriler ---


class CategoryRef(ApiModel):
    id: int
    name: str
    color: str


class CategoryOut(CategoryRef):
    is_active: bool
    created_at: datetime
    product_count: int = 0


class CategoryRequest(RequestModel):
    name: str = Field(min_length=2, max_length=100)
    color: str = "#4F46E5"
    is_active: bool = True

    @field_validator("color")
    @classmethod
    def valid_color(cls, value: str) -> str:
        if not HEX_COLOR.match(value):
            raise ValueError("Renk #RRGGBB biçiminde olmalıdır.")
        return value.upper()


# --- Ürünler ---


class SupplierRef(ApiModel):
    id: int
    name: str


class ProductOut(ApiModel):
    """Personelin gördüğü ürün bilgisi. Maliyet yalnızca yöneticiye gönderilir (karar 9)."""

    id: int
    sku: str
    name: str
    description: str | None
    category: CategoryRef
    sale_price: Decimal
    stock: int
    min_stock: int
    # Hesaplanmış yeniden sipariş noktası (PBI-47) ve stok durumunu belirleyen eşik.
    reorder_point: int | None = None
    critical_threshold: int
    stock_status: StockStatus
    # Varsayılan tedarikçi ve tedarik süresi (gün, PBI-48)
    supplier: SupplierRef | None = None
    lead_time_days: int | None = None
    image_url: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_movement_at: datetime | None = None


class ProductAdminOut(ProductOut):
    cost_price: Decimal


class ProductStats(ApiModel):
    sold_last_30_days: int
    last_movement_at: datetime | None
    # "Stoğa gelince haber ver" talepleri (PBI-54): bekleyen talep sayısı ve istenen toplam miktar.
    open_demand_requests: int = 0
    open_demand_quantity: int = 0


class ProductDetailOut(ProductOut):
    stats: ProductStats


class ProductAdminDetailOut(ProductAdminOut):
    stats: ProductStats


class _ProductFields(RequestModel):
    name: str = Field(min_length=2, max_length=200)
    category_id: int
    sale_price: Decimal = Money
    cost_price: Decimal = Money
    min_stock: int = Field(0, ge=0, le=MAX_STOCK_QTY)
    supplier_id: int | None = None
    lead_time_days: int | None = Field(None, ge=0, le=365)
    description: str | None = Field(None, max_length=2000)
    image_url: str | None = Field(None, max_length=500)
    is_active: bool = True

    # https kuralı burada değil: eklemede ProductCreateRequest, güncellemede (adres değiştiyse) servis uygular.
    @field_validator("image_url")
    @classmethod
    def empty_image_url_to_none(cls, value: str | None) -> str | None:
        return value or None

    @field_validator("description")
    @classmethod
    def empty_to_none(cls, value: str | None) -> str | None:
        return value or None


IMAGE_URL_HTTPS_MESSAGE = "Görsel adresi https:// ile başlamalıdır."


def is_https_image_url(value: str) -> bool:
    # Arayüzün CSP'si yalnızca https görsellere izin verir; http, protokolsüz (//), javascript:, data: reddedilir.
    return value.startswith("https://") and bool(urlsplit(value).netloc)


def _normalize_sku(value: str) -> str:
    value = value.upper()
    if not SKU_PATTERN.match(value):
        raise ValueError("SKU yalnızca büyük harf, rakam ve tire içerebilir (2-64 karakter).")
    return value


class ProductCreateRequest(_ProductFields):
    # Boş bırakılırsa kategoriye göre otomatik üretilir.
    sku: str | None = Field(None, max_length=64)
    initial_stock: int = Field(0, ge=0, le=MAX_STOCK_QTY)

    @field_validator("sku")
    @classmethod
    def valid_sku(cls, value: str | None) -> str | None:
        return _normalize_sku(value) if value else None

    @field_validator("image_url")
    @classmethod
    def https_image_url(cls, value: str | None) -> str | None:
        if value and not is_https_image_url(value):
            raise ValueError(IMAGE_URL_HTTPS_MESSAGE)
        return value


class ProductUpdateRequest(_ProductFields):
    sku: str = Field(max_length=64)

    @field_validator("sku")
    @classmethod
    def valid_sku(cls, value: str) -> str:
        return _normalize_sku(value)


class ProductSort(StrEnum):
    SKU = "sku"
    NAME = "name"
    SALE_PRICE = "sale_price"
    COST_PRICE = "cost_price"
    STOCK = "stock"
    CREATED_AT = "created_at"


class SkuSuggestion(ApiModel):
    sku: str


# --- Stok hareketleri (ürün detayı) ---


class UserRef(ApiModel):
    id: int
    full_name: str


class OrderRef(ApiModel):
    id: int
    order_code: str


class MovementOut(ApiModel):
    id: int
    movement_type: StockMovementType
    quantity: int
    previous_stock: int
    new_stock: int
    description: str | None
    created_at: datetime
    user: UserRef
    order: OrderRef | None
