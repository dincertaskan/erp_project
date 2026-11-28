from datetime import datetime

from pydantic import Field

from app.models import StockCountStatus
from app.schemas.catalog import UserRef
from app.schemas.common import ApiModel, RequestModel
from app.schemas.stock import ProductRef

MAX_COUNTED_QTY = 1_000_000


class StockCountCreate(RequestModel):
    note: str | None = Field(None, max_length=500)


class StockCountLineBody(RequestModel):
    product_id: int
    counted_qty: int = Field(ge=0, le=MAX_COUNTED_QTY)


class StockCountLineOut(ApiModel):
    id: int
    product: ProductRef
    counted_qty: int
    # Taslakta ürünün güncel stoğu ve ona göre fark; tamamlanmış sayımda tamamlanma anındaki değerler.
    system_qty: int
    difference: int
    counted_at: datetime
    movement_id: int | None


class StockCountListItem(ApiModel):
    id: int
    status: StockCountStatus
    note: str | None
    created_by: UserRef
    closed_by: UserRef | None
    created_at: datetime
    completed_at: datetime | None
    cancelled_at: datetime | None
    line_count: int
    # Farkı sıfır olmayan satır sayısı (taslakta güncel stoğa göre).
    difference_count: int


class StockCountDetail(StockCountListItem):
    lines: list[StockCountLineOut]
