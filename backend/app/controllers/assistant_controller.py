from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.routing import SessionReleasingRoute
from app.models import User
from app.services.assistant_service import AssistantService

router = APIRouter(prefix="/assistant", tags=["Asistan"], route_class=SessionReleasingRoute)


class AssistantQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)


class AssistantConfirmRequest(BaseModel):
    tool: str = Field(..., min_length=1, max_length=100)
    query: str = Field(..., min_length=1, max_length=500)


@router.post("/query")
def query_assistant(
    body: AssistantQueryRequest,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Dogal dil sorgusunu mevcut okuma servislerine yonlendirir; yazma islemlerinde onay ister."""
    return AssistantService(db).ask(actor, body.query)


@router.post("/confirm")
def confirm_assistant_action(
    body: AssistantConfirmRequest,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Onaylanan yazma/aksiyon talebini rol kontroluyle dogrular ve yanit dondurur."""
    return AssistantService(db).confirm_action(actor, body.tool, body.query)
