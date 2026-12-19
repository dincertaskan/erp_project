from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.routing import SessionReleasingRoute
from app.models import User, UserRole
from app.schemas.common import RequestModel
from app.services.assistant_service import AssistantService, sample_queries_for

router = APIRouter(prefix="/assistant", tags=["Asistan"], route_class=SessionReleasingRoute)

# Asistan personel aracıdır: müşteri sorgu ve onay uçlarına erişemez (servis koduna ulaşmadan 403).
staff_only = require_roles(UserRole.ADMIN, UserRole.WAREHOUSE)


class AssistantQueryRequest(RequestModel):
    query: str = Field(..., min_length=1, max_length=500)


class AssistantConfirmRequest(RequestModel):
    tool: str = Field(..., min_length=1, max_length=100)
    query: str = Field(..., min_length=1, max_length=500)


@router.get("/sample-queries")
def list_sample_queries(actor: User = Depends(staff_only)) -> dict[str, list[str]]:
    """Kullanıcının rolüyle yanıt alabileceği hazır sorular."""
    return {"items": sample_queries_for(actor.role)}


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


# Dahili kalite kontrol seti: yalnızca yönetici çalıştırabilir.
@router.post("/validate")
def validate_assistant(
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    """PBI-49 doğrulama setini (30 soru + rol/onay kontrolleri) çalıştırır."""
    return AssistantService(db).run_validation_suite(actor)
