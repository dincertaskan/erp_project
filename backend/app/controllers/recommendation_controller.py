from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.routing import SessionReleasingRoute
from app.models import User, UserRole
from app.schemas.recommendation import (
    AcceptanceMetricsOut,
    RecommendationDecisionRequest,
    RecommendationDecisionResponse,
    RecommendationGenerateRequest,
    RecommendationGenerateResponse,
)
from app.services.recommendation_service import RecommendationService

router = APIRouter(
    prefix="/stock/recommendations",
    tags=["Stok Önerileri"],
    route_class=SessionReleasingRoute,
)

admin_only = require_roles(UserRole.ADMIN)


@router.get("")
def list_recommendations(
    status: str | None = Query(default=None),
    category_id: int | None = Query(default=None),
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    return RecommendationService(db).list_recommendations(status=status, category_id=category_id)


@router.get("/metrics", response_model=AcceptanceMetricsOut)
def get_recommendation_metrics(
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    return RecommendationService(db).metrics()


@router.post("/generate", response_model=RecommendationGenerateResponse, status_code=201)
def generate_recommendations(
    payload: RecommendationGenerateRequest | None = None,
    actor: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    body = payload or RecommendationGenerateRequest()
    return RecommendationService(db).generate(
        actor=actor,
        category_id=body.category_id,
        horizon_weeks=body.horizon_weeks,
        holding_cost=body.holding_cost,
        shortage_cost=body.shortage_cost,
    )


@router.post("/{recommendation_id}/decide", response_model=RecommendationDecisionResponse)
def decide_recommendation(
    recommendation_id: int,
    payload: RecommendationDecisionRequest,
    actor: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    return RecommendationService(db).decide(actor, recommendation_id, payload)
