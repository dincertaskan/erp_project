from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.routing import SessionReleasingRoute
from app.models import User, UserRole
from app.services.assistant_service import AssistantService

router = APIRouter(prefix="/assistant", tags=["Asistan"], route_class=SessionReleasingRoute)

# Asistan personel aracıdır: müşteri sorgu ve onay uçlarına erişemez (servis koduna ulaşmadan 403).
staff_only = require_roles(UserRole.ADMIN, UserRole.WAREHOUSE)


class AssistantQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)


class AssistantConfirmRequest(BaseModel):
    tool: str = Field(..., min_length=1, max_length=100)
    query: str = Field(..., min_length=1, max_length=500)


@router.post("/query")
def query_assistant(
    body: AssistantQueryRequest,
    actor: User = Depends(staff_only),
    db: Session = Depends(get_db),
):
    """Doğal dil sorgusunu mevcut okuma servislerine yönlendirir; yazma işlemlerinde onay ister."""
    return AssistantService(db).ask(actor, body.query)


@router.post("/confirm")
def confirm_assistant_action(
    body: AssistantConfirmRequest,
    actor: User = Depends(staff_only),
    db: Session = Depends(get_db),
):
    """Onaylanan yazma/aksiyon talebini rol kontrolüyle doğrular ve yanıt döndürür."""
    return AssistantService(db).confirm_action(actor, body.tool, body.query)


@router.post("/validate")
def validate_assistant(
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """PBI-49 do\u011frulama setini (30 soru + rol/onay kontrolleri) \u00e7al\u0131\u015ft\u0131r\u0131r."""
    return AssistantService(db).run_validation_suite(actor)
