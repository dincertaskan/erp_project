import math
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import ConflictError, NotFoundError, UnprocessableError
from app.models import Category, Forecast, Product, RecommendationStatus, StockRecommendation, User
from app.schemas.recommendation import (
    AcceptanceMetricsOut,
    ForecastBandPoint,
    RecommendationDecisionRequest,
    RecommendationDecisionResponse,
    RecommendationOut,
)
from app.services.notifications import notify_recommendation_pending
from app.services.purchase_order_service import DraftItem, PurchaseOrderService


def _critical_quantile(holding_cost: float, shortage_cost: float) -> float:
    if holding_cost < 0 or shortage_cost <= 0:
        field = "holding_cost" if holding_cost < 0 else "shortage_cost"
        raise UnprocessableError([{"field": field, "message": "Maliyet parametreleri geçersiz."}])
    return float(shortage_cost) / float(shortage_cost + holding_cost)


class RecommendationService:
    def __init__(self, db: Session):
        self.db = db

    def _forecast_band_for_category(self, category_id: int | None) -> list[ForecastBandPoint]:
        if category_id is None:
            return []
        rows = self.db.scalars(
            select(Forecast).where(Forecast.category_id == category_id).order_by(Forecast.forecast_week.asc()).limit(8)
        ).all()
        return [
            ForecastBandPoint(
                forecast_week=r.forecast_week,
                q10=r.q10,
                q50=r.q50,
                q90=r.q90,
                model_name=r.model_name,
            )
            for r in rows
        ]

    def _to_out(self, rec: StockRecommendation) -> RecommendationOut:
        prod = rec.product or self.db.get(Product, rec.product_id)
        cat = rec.category or (self.db.get(Category, rec.category_id) if rec.category_id else None)
        final_qty = rec.adjusted_quantity if rec.adjusted_quantity is not None else rec.recommended_quantity
        return RecommendationOut(
            id=rec.id,
            product_id=rec.product_id,
            product_name=prod.name if prod else f"Ürün #{rec.product_id}",
            product_sku=prod.sku if prod else "-",
            category_id=rec.category_id,
            category_name=cat.name if cat else None,
            forecast_week=rec.forecast_week,
            recommended_quantity=rec.recommended_quantity,
            adjusted_quantity=rec.adjusted_quantity,
            final_quantity=final_qty,
            reason=rec.reason,
            status=rec.status,
            decision_note=rec.decision_note,
            decided_at=rec.decided_at,
            created_at=rec.created_at,
            forecast_band=self._forecast_band_for_category(rec.category_id),
        )

    def metrics(self) -> AcceptanceMetricsOut:
        rows = self.db.scalars(select(StockRecommendation)).all()
        approved = sum(1 for r in rows if r.status == RecommendationStatus.APPROVED.value)
        adjusted = sum(1 for r in rows if r.status == RecommendationStatus.ADJUSTED.value)
        rejected = sum(1 for r in rows if r.status == RecommendationStatus.REJECTED.value)
        accepted = approved + adjusted
        total_decided = accepted + rejected
        rate = round((accepted / total_decided) * 100, 1) if total_decided > 0 else 0.0
        return AcceptanceMetricsOut(
            total_decided=total_decided,
            approved_count=approved,
            adjusted_count=adjusted,
            rejected_count=rejected,
            accepted_count=accepted,
            acceptance_rate=rate,
        )

    def list_recommendations(
        self,
        *,
        status: str | None = None,
        category_id: int | None = None,
    ) -> dict:
        stmt = select(StockRecommendation).order_by(StockRecommendation.id.desc())
        if status and status != "all":
            stmt = stmt.where(StockRecommendation.status == status)
        if category_id is not None:
            stmt = stmt.where(StockRecommendation.category_id == category_id)
        recs = self.db.scalars(stmt).all()
        return {
            "items": [self._to_out(r) for r in recs],
            "metrics": self.metrics(),
        }

    def generate(
        self,
        *,
        category_id: int | None = None,
        horizon_weeks: int = 2,
        holding_cost: float = 1.0,
        shortage_cost: float = 5.0,
    ) -> list[RecommendationOut]:
        q_star = _critical_quantile(holding_cost, shortage_cost)
        stmt = select(Product).where(Product.is_active.is_(True))
        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)
        products = self.db.scalars(stmt).all()

        created: list[RecommendationOut] = []
        target_week = clock.now().date()

        for prod in products:
            forecasts = (
                self.db.scalars(
                    select(Forecast)
                    .where(Forecast.category_id == prod.category_id)
                    .order_by(Forecast.forecast_week.asc())
                    .limit(horizon_weeks)
                ).all()
                if prod.category_id
                else []
            )

            if forecasts:
                q_vals = [f.q90 if q_star >= 0.75 else (f.q50 if q_star >= 0.4 else f.q10) for f in forecasts]
                projected_demand = sum(q_vals)
                week_ref = forecasts[0].forecast_week
            else:
                projected_demand = float(max(prod.reorder_point or prod.min_stock or 10, 5))
                week_ref = target_week

            current_stock = int(getattr(prod, "stock_quantity", 0) or 0)
            reorder_pt = int(getattr(prod, "reorder_point", None) or prod.min_stock or 0)
            recommended_qty = max(1, math.ceil(projected_demand - current_stock + max(0, reorder_pt - current_stock)))

            lead_days = getattr(prod, "lead_time_days", None) or 7
            reason = (
                f"{horizon_weeks} haftalık tahminde {math.ceil(projected_demand)} adet talep ve "
                f"{lead_days} gün tedarik süresiyle {recommended_qty} adet sipariş önerildi."
            )[:255]

            rec = StockRecommendation(
                product_id=prod.id,
                category_id=prod.category_id,
                forecast_week=week_ref,
                recommended_quantity=recommended_qty,
                adjusted_quantity=None,
                reason=reason,
                status=RecommendationStatus.PENDING.value,
            )
            self.db.add(rec)
            self.db.flush()

            notify_recommendation_pending(
                self.db,
                recommendation_id=rec.id,
                product=prod,
                quantity=recommended_qty,
                link="/stock/recommendations",
            )
            created.append(self._to_out(rec))

        self.db.commit()
        return created

    def decide(
        self,
        actor: User,
        recommendation_id: int,
        payload: RecommendationDecisionRequest,
    ) -> RecommendationDecisionResponse:
        # Satır kilitlenir: aynı öneriye eşzamanlı iki karar ikinci bir taslak sipariş üretemez.
        rec = self.db.scalar(
            select(StockRecommendation)
            .where(StockRecommendation.id == recommendation_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if rec is None:
            raise NotFoundError("Öneri bulunamadı.")
        if rec.status != RecommendationStatus.PENDING.value:
            raise ConflictError(
                "Bu öneri için zaten karar verilmiş. Sayfayı yenileyip tekrar deneyin.",
                code="RECOMMENDATION_ALREADY_DECIDED",
            )

        now = datetime.now(UTC)
        rec.decided_by_id = actor.id
        rec.decided_at = now
        rec.decision_note = payload.note

        drafts_created = 0
        draft_codes: list[str] = []
        skipped: list[dict] = []

        if payload.action == "reject":
            rec.status = RecommendationStatus.REJECTED.value
            rec.adjusted_quantity = None
        else:
            if payload.action == "adjust":
                if payload.quantity is None:
                    raise UnprocessableError(
                        [{"field": "quantity", "message": "Düzeltme işlemi için yeni miktar girilmelidir."}]
                    )
                rec.status = RecommendationStatus.ADJUSTED.value
                rec.adjusted_quantity = payload.quantity
                order_qty = payload.quantity
            else:
                rec.status = RecommendationStatus.APPROVED.value
                rec.adjusted_quantity = None
                order_qty = rec.recommended_quantity

            po_service = PurchaseOrderService(self.db)
            draft_res = po_service.create_drafts(
                actor,
                [DraftItem(product_id=rec.product_id, quantity=order_qty)],
                note=payload.note or f"Öneri #{rec.id} onayından oluşturuldu",
            )
            drafts_created = len(draft_res.orders)
            draft_codes = [d.code for d in draft_res.orders if getattr(d, "code", None)]
            skipped = [s.model_dump() if hasattr(s, "model_dump") else dict(s) for s in draft_res.skipped]

        self.db.commit()
        self.db.refresh(rec)

        return RecommendationDecisionResponse(
            recommendation=self._to_out(rec),
            drafts_created=drafts_created,
            draft_codes=draft_codes,
            skipped=skipped,
            metrics=self.metrics(),
        )
