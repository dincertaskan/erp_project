from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.routing import SessionReleasingRoute
from app.models import User, UserRole
from app.schemas.common import Page, PageParams
from app.schemas.notification import MarkedCount, NotificationOut, UnreadCount
from app.services.notifications import NotificationService

router = APIRouter(prefix="/notifications", tags=["Bildirimler"], route_class=SessionReleasingRoute)

staff = require_roles(UserRole.ADMIN, UserRole.WAREHOUSE)


@router.get("", response_model=Page[NotificationOut])
def list_notifications(
    page: PageParams = Depends(),
    unread: bool = False,
    user: User = Depends(staff),
    db: Session = Depends(get_db),
):
    """Oturumdaki kullanıcının bildirimleri, en yeni önce. unread=true: yalnızca okunmamışlar."""
    return NotificationService(db).list(user, page, unread=unread)


@router.get("/unread-count", response_model=UnreadCount)
def unread_count(user: User = Depends(staff), db: Session = Depends(get_db)):
    return UnreadCount(count=NotificationService(db).unread_count(user))


@router.post("/read-all", response_model=MarkedCount)
def mark_all_read(user: User = Depends(staff), db: Session = Depends(get_db)):
    return MarkedCount(count=NotificationService(db).mark_all_read(user))


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(notification_id: int, user: User = Depends(staff), db: Session = Depends(get_db)):
    """Yalnızca kullanıcının kendi bildirimi; başkasınınki 404 döner. Okunmuş bildirimde değişiklik yapmaz."""
    return NotificationService(db).mark_read(user, notification_id)
