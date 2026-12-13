"""Kategori bazlı haftalık talep tahmini (PBI-45).

Arka uçta ağır makine öğrenmesi bağımlılığı (LightGBM, Chronos, torch) yoktur; bunlar API imajını büyütür ve
açılışı yavaşlatır. Tahmini hafif bir temel model üretir: medyan (q50) son 4 tamamlanmış haftanın ortalamasıdır;
%10 ve %90 kantilleri, aynı yöntemin son 8 haftadaki hatalarının (gerçekleşen − 4 haftalık ortalama) kantilleri
eklenerek bulunur. Tahmin tüm ufuklar için aynıdır. Deneydeki modeller (experiments/forecast) daha sonra aynı
tabloya farklı model_name ile yazılabilir.
"""

import logging
from collections.abc import Sequence
from datetime import date, datetime, time, timedelta
from statistics import fmean, quantiles

from sqlalchemy.orm import Session

from app.core import clock
from app.repositories.forecast_repository import ForecastRepository
from app.schemas.common import Page, PageParams
from app.schemas.forecast import ForecastOut, ForecastRunResult

logger = logging.getLogger(__name__)

MODEL_NAME = "moving_average_4w"
MOVING_AVERAGE_WEEKS = 4
# Ortalama için 4 hafta, hata kantilleri için 8 hata: 4 + 8 tamamlanmış hafta okunur.
LOOKBACK_WEEKS = 12
MAX_WEEKS_AHEAD = 12


def baseline_quantiles(history: Sequence[float]) -> tuple[float, float, float]:
    """Eskiden yeniye haftalık satışlardan (q10, q50, q90)."""
    q50 = fmean(history[-MOVING_AVERAGE_WEEKS:])
    errors = [
        history[i] - fmean(history[i - MOVING_AVERAGE_WEEKS : i]) for i in range(MOVING_AVERAGE_WEEKS, len(history))
    ]
    low = high = 0.0
    if len(errors) >= 2:
        cuts = quantiles(errors, n=10, method="inclusive")
        low, high = cuts[0], cuts[-1]
    q10 = min(q50, max(0.0, q50 + low))
    q90 = max(q50, q50 + high)
    return round(q10, 2), round(q50, 2), round(q90, 2)


class ForecastService:
    def __init__(self, db: Session):
        self.db = db
        self.forecasts = ForecastRepository(db)

    def generate(self, *, weeks_ahead: int = 4, today: date | None = None) -> ForecastRunResult:
        """Bu hafta (ufuk 1) ve sonraki haftalar için tahmin yazar; geçmiş yalnızca tamamlanmış haftalardır."""
        now = clock.now() if today is None else datetime.combine(today, time(12), tzinfo=clock.BUSINESS_TZ)
        week_start = clock.start_of_week(now)
        lookback_start = week_start - timedelta(weeks=LOOKBACK_WEEKS)
        weeks = [(lookback_start + timedelta(weeks=i)).date() for i in range(LOOKBACK_WEEKS)]

        sales = self.forecasts.weekly_sales(lookback_start, week_start)
        category_ids = self.forecasts.active_category_ids()
        rows = []
        for category_id in category_ids:
            q10, q50, q90 = baseline_quantiles([sales.get((category_id, week), 0) for week in weeks])
            rows.extend(
                {
                    "category_id": category_id,
                    "forecast_week": week_start.date() + timedelta(weeks=horizon - 1),
                    "horizon": horizon,
                    "model_name": MODEL_NAME,
                    "q10": q10,
                    "q50": q50,
                    "q90": q90,
                }
                for horizon in range(1, weeks_ahead + 1)
            )
        self.forecasts.upsert(rows)
        self.db.commit()
        logger.info(
            "Haftalık tahmin üretildi: hafta=%s, kategori=%d, kayıt=%d", week_start.date(), len(category_ids), len(rows)
        )
        return ForecastRunResult(
            model_name=MODEL_NAME,
            week=week_start.date(),
            weeks_ahead=weeks_ahead,
            categories=len(category_ids),
            rows=len(rows),
        )

    def list(
        self, page: PageParams, *, category_id: int | None, week_from: date | None, week_to: date | None
    ) -> Page[ForecastOut]:
        forecasts, total = self.forecasts.list(
            category_id=category_id, week_from=week_from, week_to=week_to, offset=page.offset, limit=page.page_size
        )
        items = [
            ForecastOut(
                id=f.id,
                category_id=f.category_id,
                category_name=f.category.name,
                forecast_week=f.forecast_week,
                horizon=f.horizon,
                model_name=f.model_name,
                q10=f.q10,
                q50=f.q50,
                q90=f.q90,
                generated_at=f.generated_at,
            )
            for f in forecasts
        ]
        return Page[ForecastOut](items=items, total=total, page=page.page, page_size=page.page_size)
