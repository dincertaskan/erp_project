from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.domain.stock_anomaly import (
    OUTGOING_MOVEMENT_TYPES,
    AnomalyConfig,
    MovementSample,
    run_synthetic_benchmark,
    score_movements,
)
from app.models import StockMovement
from app.schemas.common import Page, PageParams
from app.schemas.stock import ProductRef
from app.schemas.stock_anomaly import AnomalyBenchmarkReportOut, CategoryRecallOut, StockAnomalyItem


class StockAnomalyService:
    def __init__(self, db: Session, config: AnomalyConfig | None = None):
        self.db = db
        self.config = config or AnomalyConfig()

    def list_anomalies(
        self,
        page: PageParams,
        *,
        product_id: int | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        min_score: float = 0.0,
        only_anomalies: bool = True,
    ) -> Page[StockAnomalyItem]:
        stmt = (
            select(StockMovement)
            .options(joinedload(StockMovement.product), joinedload(StockMovement.user))
            .where(StockMovement.movement_type.in_(OUTGOING_MOVEMENT_TYPES))
            .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        )
        if product_id is not None:
            stmt = stmt.where(StockMovement.product_id == product_id)

        movements = list(self.db.scalars(stmt).all())
        samples = [
            MovementSample(
                id=m.id,
                product_id=m.product_id,
                movement_type=m.movement_type,
                quantity=m.quantity,
                previous_stock=m.previous_stock,
                created_at=m.created_at,
            )
            for m in movements
        ]
        scores = score_movements(samples, config=self.config)

        items: list[StockAnomalyItem] = []
        for movement in movements:
            if date_from is not None and movement.created_at < date_from:
                continue
            if date_to is not None and movement.created_at > date_to:
                continue

            result = scores[movement.id]
            if only_anomalies and not result.is_anomaly:
                continue
            if result.score < min_score:
                continue

            items.append(
                StockAnomalyItem(
                    movement_id=movement.id,
                    product=ProductRef(
                        id=movement.product.id,
                        sku=movement.product.sku,
                        name=movement.product.name,
                    ),
                    user_id=movement.user_id,
                    user_name=movement.user.full_name,
                    movement_type=movement.movement_type,
                    quantity=movement.quantity,
                    previous_stock=movement.previous_stock,
                    new_stock=movement.new_stock,
                    description=movement.description,
                    created_at=movement.created_at,
                    local_hour=result.local_hour,
                    score=result.score,
                    quantity_score=result.quantity_score,
                    time_score=result.time_score,
                    z_score=result.z_score,
                    is_anomaly=result.is_anomaly,
                    reasons=list(result.reasons),
                )
            )

        items.sort(key=lambda item: (item.score, item.created_at, item.movement_id), reverse=True)
        total = len(items)
        page_items = items[page.offset : page.offset + page.page_size]
        return Page(items=page_items, total=total, page=page.page, page_size=page.page_size)

    def benchmark_report(self, seed: int = 42) -> AnomalyBenchmarkReportOut:
        report = run_synthetic_benchmark(seed=seed, config=self.config)
        return AnomalyBenchmarkReportOut(
            total_movements=report.total_movements,
            normal_count=report.normal_count,
            injected_count=report.injected_count,
            true_positives=report.true_positives,
            false_positives=report.false_positives,
            false_negatives=report.false_negatives,
            recall=report.recall,
            precision=report.precision,
            f1_score=report.f1_score,
            by_category={
                key: CategoryRecallOut(injected=val.injected, detected=val.detected, recall=val.recall)
                for key, val in report.by_category.items()
            },
        )
