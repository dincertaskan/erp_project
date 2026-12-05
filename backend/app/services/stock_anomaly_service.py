from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import AppError
from app.domain.stock_anomaly import (
    OUTGOING_MOVEMENT_TYPES,
    AnomalyConfig,
    MovementSample,
    run_synthetic_benchmark,
    score_movements,
)
from app.repositories.stock_repository import StockRepository
from app.schemas.common import Page, PageParams
from app.schemas.stock import ProductRef
from app.schemas.stock_anomaly import AnomalyBenchmarkReportOut, CategoryRecallOut, StockAnomalyItem

# Tarih verilmezse son 30 gün taranır; aralık en fazla bir yıl olabilir (tüm tablo belleğe alınmaz).
DEFAULT_RANGE = timedelta(days=30)
MAX_RANGE = timedelta(days=366)


class StockAnomalyService:
    def __init__(self, db: Session, config: AnomalyConfig | None = None):
        self.db = db
        self.config = config or AnomalyConfig()
        self.stock = StockRepository(db)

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
        date_to = date_to or clock.now()
        date_from = date_from or date_to - DEFAULT_RANGE
        if date_from > date_to:
            raise AppError("Başlangıç tarihi bitiş tarihinden sonra olamaz.", code="INVALID_RANGE")
        if date_to - date_from > MAX_RANGE:
            raise AppError("Anomali taraması en fazla 1 yıllık aralıkta yapılabilir.", code="INVALID_RANGE")

        rows = self.stock.outgoing_samples(
            list(OUTGOING_MOVEMENT_TYPES),
            date_from=date_from,
            date_to=date_to,
            history_per_product=self.config.history_window,
            product_id=product_id,
        )
        samples = [
            MovementSample(
                id=r.id,
                product_id=r.product_id,
                movement_type=r.movement_type,
                quantity=r.quantity,
                previous_stock=r.previous_stock,
                created_at=r.created_at,
            )
            for r in rows
        ]
        scores = score_movements(samples, config=self.config)

        # Aralıktan önceki hareketler yalnızca taban çizgisidir, listelenmez.
        candidates = [
            (scores[s.id], s.created_at)
            for s in samples
            if date_from <= s.created_at <= date_to
            and (scores[s.id].is_anomaly or not only_anomalies)
            and scores[s.id].score >= min_score
        ]
        candidates.sort(key=lambda c: (c[0].score, c[1], c[0].movement_id), reverse=True)
        page_results = [result for result, _ in candidates[page.offset : page.offset + page.page_size]]
        movements = self.stock.movements_by_ids([r.movement_id for r in page_results])

        items = []
        for result in page_results:
            movement = movements[result.movement_id]
            items.append(
                StockAnomalyItem(
                    movement_id=movement.id,
                    product=ProductRef(id=movement.product.id, sku=movement.product.sku, name=movement.product.name),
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
        return Page(items=items, total=len(candidates), page=page.page, page_size=page.page_size)

    def benchmark_report(self, seed: int = 42) -> AnomalyBenchmarkReportOut:
        # Yalnızca bellekteki sentetik veriyle çalışır; veritabanına okuma/yazma yapmaz.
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
