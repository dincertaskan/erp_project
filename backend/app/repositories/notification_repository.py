from __future__ import annotations

from collections.abc import Collection
from datetime import datetime

from sqlalchemy import exists, func, literal, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Notification, NotificationType, User, UserRole


class NotificationRepository:
    def __init__(self, db: Session):
        self.db = db

    def add_for_roles(
        self,
        roles: Collection[UserRole],
        *,
        type: NotificationType,
        entity_type: str,
        entity_id: int,
        title: str,
        body: str | None,
        link: str | None,
        once: bool = False,
    ) -> int:
        """Verilen rollerdeki her aktif kullanıcıya tek ifadeyle bildirim ekler; eklenen satır sayısını döner.

        Kullanıcının aynı kayıt için okunmamış bildirimi varsa eklenmez (kısmi tekil indeks). once=True ise
        okunmuş olsa da daha önce bildirilmiş kullanıcı atlanır (ör. geciken sipariş her çalıştırmada
        yeniden bildirilmez).
        """
        recipients = select(
            User.id,
            literal(type, Notification.__table__.c.type.type),
            literal(title),
            literal(body),
            literal(link),
            literal(entity_type),
            literal(entity_id),
        ).where(User.role.in_(roles), User.is_active.is_(True))
        if once:
            recipients = recipients.where(
                ~exists().where(
                    Notification.user_id == User.id,
                    Notification.type == type,
                    Notification.entity_type == entity_type,
                    Notification.entity_id == entity_id,
                )
            )
        statement = (
            insert(Notification)
            .from_select(["user_id", "type", "title", "body", "link", "entity_type", "entity_id"], recipients)
            .on_conflict_do_nothing(
                index_elements=["user_id", "type", "entity_type", "entity_id"],
                index_where=Notification.read_at.is_(None),
            )
            .returning(Notification.id)
        )
        return len(self.db.execute(statement).all())

    def resolve(self, *, type: NotificationType, entity_type: str, entity_id: int, at: datetime) -> int:
        """Durum ortadan kalkınca o kayda ait okunmamış bildirimleri herkes için okundu sayar."""
        return self.db.execute(
            update(Notification)
            .where(
                Notification.type == type,
                Notification.entity_type == entity_type,
                Notification.entity_id == entity_id,
                Notification.read_at.is_(None),
            )
            .values(read_at=at)
        ).rowcount

    def list(self, user_id: int, *, unread: bool, offset: int, limit: int) -> tuple[list[Notification], int]:
        query = select(Notification).where(Notification.user_id == user_id)
        if unread:
            query = query.where(Notification.read_at.is_(None))
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        items = self.db.scalars(
            query.order_by(Notification.created_at.desc(), Notification.id.desc()).offset(offset).limit(limit)
        ).all()
        return list(items), total

    def unread_count(self, user_id: int) -> int:
        return self.db.scalar(
            select(func.count()).where(Notification.user_id == user_id, Notification.read_at.is_(None))
        )

    def get_own(self, user_id: int, notification_id: int) -> Notification | None:
        return self.db.scalar(
            select(Notification).where(Notification.id == notification_id, Notification.user_id == user_id)
        )

    def mark_all_read(self, user_id: int, at: datetime) -> int:
        return self.db.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.read_at.is_(None))
            .values(read_at=at)
        ).rowcount
