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


@router.post("/query")
def query_assistant(
    body: AssistantQueryRequest,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Do?al dil sorgusunu mevcut okuma servislerine y?nlendirir; yazma i?lemlerinde onay ister."""
    return AssistantService(db).ask(actor, body.query)
