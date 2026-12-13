from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import NotificationType, pg_enum

UNREAD_CONDITION = "read_at IS NULL"


class Notification(Base):
    """Uygulama içi bildirim (PBI-51, FR-25). Her alıcı kullanıcı için ayrı satır: okundu işareti kişiseldir.

    Aynı açık durum için (tür + kayıt) kullanıcı başına tek okunmamış bildirim olabilir; üreticiler eklerken
    ON CONFLICT DO NOTHING ile bu tekilliğe dayanır. Bildirim okununca aynı durum yeniden bildirilebilir.
    """

    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_id_created_at", "user_id", "created_at"),
        Index(
            "uq_notifications_unread_entity",
            "user_id",
            "type",
            "entity_type",
            "entity_id",
            unique=True,
            postgresql_where=text(UNREAD_CONDITION),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    type: Mapped[NotificationType] = mapped_column(pg_enum(NotificationType, "notification_type"))
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str | None] = mapped_column(Text)
    # Önyüz rotası, ör. /products/12
    link: Mapped[str | None] = mapped_column(String(255))
    entity_type: Mapped[str] = mapped_column(String(30))
    entity_id: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
