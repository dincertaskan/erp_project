from datetime import datetime

from app.models import NotificationType
from app.schemas.common import ApiModel


class NotificationOut(ApiModel):
    id: int
    type: NotificationType
    title: str
    body: str | None
    # Önyüz rotası (ör. /products/12)
    link: str | None
    entity_type: str
    entity_id: int
    created_at: datetime
    read_at: datetime | None


class UnreadCount(ApiModel):
    count: int


class MarkedCount(ApiModel):
    # Okundu işaretlenen bildirim sayısı
    count: int
