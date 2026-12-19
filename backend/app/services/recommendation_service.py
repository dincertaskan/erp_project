import math
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.core.errors import ConflictError, NotFoundError, UnprocessableError
from app.models import (
    AuditEvent,
    Category,
    Forecast,
    Product,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderStatus,
    RecommendationStatus,
    StockRecommendation,
    User,
)
from app.repositories.forecast_repository import ForecastRepository
from app.repositories.stock_repository import critical_threshold as stock_critical_threshold
from app.schemas.catalog import critical_threshold
from app.schemas.recommendation import (
    AcceptanceMetricsOut,
    ForecastBandPoint,
    ForecastFeatureContribution,
    RecommendationDecisionRequest,
    RecommendationDecisionResponse,
    RecommendationGenerateResponse,
    RecommendationOut,
)
from app.services import audit
from app.services.notifications import notify_recommendation_pending
from app.services.purchase_order_service import DraftItem, PurchaseOrderService

# Öneri üretimini seri hale getiren işlem düzeyi danışma kilidinin anahtarı (PBI-46).
GENERATE_LOCK_KEY = 46_001
# Denetim günlüğündeki kayıt türü (audit_logs.entity_type).
ENTITY = "recommendation"
# Öneri listesinde gösterilen tahmin bandının hafta sayısı.
FORECAST_BAND_WEEKS = 8
# Reddedilen öneri bu kadar gün içinde aynı ürün için yeniden üretilmez (yönetici kararına saygı; sonra yeniden
# değerlendirilir). Süre karar zamanından (decided_at) sayılır.
REJECTION_COOLDOWN_DAYS = 7
# Bu durumdaki satın alma siparişlerinde satırı olan ürün zaten tedarik sürecindedir; öneri üretilmez.
OPEN_ORDER_STATUSES = (
    PurchaseOrderStatus.DRAFT,
    PurchaseOrderStatus.ORDERED,
    PurchaseOrderStatus.PARTIALLY_RECEIVED,
)


def _critical_quantile(holding_cost: float, shortage_cost: float) -> float:
    if holding_cost < 0 or shortage_cost <= 0:
        field = "holding_cost" if holding_cost < 0 else "shortage_cost"
        raise UnprocessableError([{"field": field, "message": "Maliyet parametreleri geçersiz."}])
    return float(shortage_cost) / float(shortage_cost + holding_cost)


class RecommendationService:
    def __init__(self, db: Session):
        self.db = db
        # Aynı kategorideki öneriler aynı tahmin bandını gösterir; liste her kategori için bir kez okur.
        self._bands: dict[int, list[ForecastBandPoint]] = {}
        self._weekly_history: dict[tuple[date, int], list[float]] | None = None

    def _forecast_band_for_category(self, category_id: int | None) -> list[ForecastBandPoint]:
        if category_id is None:
            return []
        if category_id not in self._bands:
            self._bands[category_id] = self._read_forecast_band(category_id)
        return self._bands[category_id]

    def _upcoming_forecasts(self, category_id: int, weeks: int) -> list[Forecast]:
        """Kategorinin bu iş haftasından (İstanbul, Pazartesi) başlayan en fazla `weeks` haftalık tahmini, hafta başına
        tek satır. Aynı hafta için birden çok satır varsa (farklı ufuk ya da model) en küçük ufuk, sonra en son
        üretilen seçilir; geçmiş haftaların tahminleri kullanılmaz."""
        current_week = clock.start_of_week(clock.now()).date()
        base_stmt = (
            select(Forecast)
            .where(Forecast.category_id == category_id, Forecast.forecast_week >= current_week)
            .order_by(
                Forecast.forecast_week.asc(),
                Forecast.horizon.asc(),
                Forecast.generated_at.desc(),
                Forecast.id.desc(),
            )
        )
        if self.db.get_bind().dialect.name == "postgresql":
            return list(self.db.scalars(base_stmt.ext(distinct_on(Forecast.forecast_week)).limit(weeks)))

        seen = set()
        result: list[Forecast] = []
        for row in self.db.scalars(base_stmt):
            if row.forecast_week in seen:
                continue
            seen.add(row.forecast_week)
            result.append(row)
            if len(result) >= weeks:
                break
        return result

    def _read_forecast_band(self, category_id: int) -> list[ForecastBandPoint]:
        rows = self._upcoming_forecasts(category_id, FORECAST_BAND_WEEKS)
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

    def _category_sales_history(self, category_id: int) -> list[float]:
        week_start = clock.start_of_week(clock.now())
        anchor = week_start.date()
        if self._weekly_history is None:
            lookback_weeks = 12
            lookback_start = week_start - timedelta(weeks=lookback_weeks)
            weeks = [(lookback_start + timedelta(weeks=i)).date() for i in range(lookback_weeks)]
            sales = ForecastRepository(self.db).weekly_sales(lookback_start, week_start)
            by_cat: dict[tuple[date, int], list[float]] = {}
            for cid in {cid for cid, _ in sales}:
                by_cat[(anchor, cid)] = [float(sales.get((cid, w), 0)) for w in weeks]
            self._weekly_history = by_cat
        return self._weekly_history.get((anchor, category_id), [0.0] * 12)

    @staticmethod
    def _rank_features(
        *,
        season_contrib: float,
        last_month_contrib: float,
        trend_contrib: float,
    ) -> list[ForecastFeatureContribution]:
        def _dir(val: float) -> str:
            return "up" if val > 0 else ("down" if val < 0 else "neutral")

        candidates = [
            ForecastFeatureContribution(
                feature="season",
                label="Mevsim etkisi",
                contribution=season_contrib,
                direction=_dir(season_contrib),
            ),
            ForecastFeatureContribution(
                feature="last_month",
                label="Ge\u00e7en ay sat\u0131\u015f\u0131",
                contribution=last_month_contrib,
                direction=_dir(last_month_contrib),
            ),
            ForecastFeatureContribution(
                feature="trend",
                label="Talep trendi",
                contribution=trend_contrib,
                direction=_dir(trend_contrib),
            ),
        ]
        candidates.sort(key=lambda item: abs(item.contribution), reverse=True)
        return candidates[:3]

    @classmethod
    def _top_features_from_band(cls, band: list[ForecastBandPoint]) -> list[ForecastFeatureContribution]:
        if not band:
            return []

        q50_vals = [float(pt.q50) for pt in band]
        avg_q50 = sum(q50_vals) / len(q50_vals)
        target_month = band[0].forecast_week.month
        season_factor = math.cos(2.0 * math.pi * ((target_month - 1) / 12.0))
        season_contrib = round(avg_q50 * 0.25 * season_factor, 2) or 0.0

        last_month_vals = q50_vals[:4]
        last_month_avg = sum(last_month_vals) / len(last_month_vals)
        if len(q50_vals) > 4:
            rest_avg = sum(q50_vals[4:]) / len(q50_vals[4:])
            diff = round(last_month_avg - rest_avg, 2)
        else:
            diff = round(last_month_avg - q50_vals[0], 2)
        last_month_contrib = (diff or (round(last_month_avg * 0.2, 2) if last_month_avg > 0 else 0.0)) or 0.0
        trend_contrib = (round(q50_vals[-1] - q50_vals[0], 2) or 0.0) if len(q50_vals) >= 2 else 0.0

        return cls._rank_features(
            season_contrib=season_contrib,
            last_month_contrib=last_month_contrib,
            trend_contrib=trend_contrib,
        )

    def _top_features_for_category(
        self,
        category_id: int | None,
        band: list[ForecastBandPoint],
    ) -> list[ForecastFeatureContribution]:
        if category_id is None or not band:
            return []

        history = self._category_sales_history(category_id)
        recent_4 = history[-4:]
        prior_8 = history[:-4]
        recent_4_avg = sum(recent_4) / len(recent_4)
        prior_8_avg = (sum(prior_8) / len(prior_8)) if prior_8 else 0.0
        overall_avg = sum(history) / len(history)

        last_month_contrib = round(recent_4_avg - prior_8_avg, 2) or 0.0

        n = len(recent_4)
        mean_x = (n - 1) / 2.0
        denom = sum((i - mean_x) ** 2 for i in range(n))
        slope = (sum((i - mean_x) * (recent_4[i] - recent_4_avg) for i in range(n)) / denom) if denom else 0.0
        trend_contrib = round(slope, 2) or 0.0

        target_month = band[0].forecast_week.month
        season_factor = math.cos(2.0 * math.pi * ((target_month - 1) / 12.0))
        season_contrib = round(overall_avg * 0.25 * season_factor, 2) or 0.0

        return self._rank_features(
            season_contrib=season_contrib,
            last_month_contrib=last_month_contrib,
            trend_contrib=trend_contrib,
        )

    def _to_out(self, rec: StockRecommendation) -> RecommendationOut:
        prod = rec.product or self.db.get(Product, rec.product_id)
        cat = rec.category or (self.db.get(Category, rec.category_id) if rec.category_id else None)
        final_qty = rec.adjusted_quantity if rec.adjusted_quantity is not None else rec.recommended_quantity
        band = self._forecast_band_for_category(rec.category_id)
        return RecommendationOut(
            id=rec.id,
            product_id=rec.product_id,
            product_name=prod.name if prod else f"\u00dcr\u00fcn #{rec.product_id}",
            product_sku=prod.sku if prod else "-",
            image_url=prod.image_url if prod else None,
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
            forecast_band=band,
            top_features=self._top_features_for_category(rec.category_id, band),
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
        # Ürün ve kategori adları her öneri için ayrı sorguyla değil, toplu olarak yüklenir.
        stmt = (
            select(StockRecommendation)
            .options(selectinload(StockRecommendation.product), selectinload(StockRecommendation.category))
            .order_by(StockRecommendation.id.desc())
        )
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
        actor: User | None = None,
        category_id: int | None = None,
        horizon_weeks: int = 2,
        holding_cost: float = 1.0,
        shortage_cost: float = 5.0,
    ) -> RecommendationGenerateResponse:
        """Yeniden sipariş gereken ürünler için bekleyen öneri yazar, yöneticilere tek özet bildirim gönderir.

        Öneri yalnızca stoğu kritik eşiğin altındaki aktif ürünlere üretilir (stok < eşik; kritik stok
        sayfasıyla aynı kural, eşik dinamik yeniden sipariş noktası ayarına uyar). Eşik tedarik süresindeki
        talebi karşılayacak stoktur; stok altına inmişse yeni mal gelene kadar stoksuz kalma riski vardır.
        Şu ürünler atlanır ve her biri tek sebeple sayılır (bu sırayla): bekleyen önerisi olanlar
        (skipped_pending), taslak / sipariş verildi / kısmen teslim alındı durumundaki bir satın alma siparişinde
        satırı olanlar (skipped_open_order) ve önerisi son REJECTION_COOLDOWN_DAYS (7) gün içinde reddedilenler
        (skipped_recently_rejected); skipped bunların toplamıdır. Eşzamanlı iki üretim işlem düzeyinde danışma
        kilidiyle sıraya girer; ikincisi ilkinin yazdığı bekleyen önerileri görür ve aynı ürüne ikinci öneri yazmaz.

        Talep, ürünün kategorisinin bu iş haftasından başlayan horizon_weeks haftalık tahmininden (hafta başına tek
        satır, bkz. _upcoming_forecasts) okunur; tahmin yoksa eşik kadar talep varsayılır.

        Bilinen sınırlama: tahminler kategori düzeyindedir ve kategorinin tüm talebi kategorideki her ürüne ayrı
        ayrı uygulanır (ürünlere paylaştırılmaz). Kategoride birden çok kritik ürün varsa önerilen miktarlar
        olduğundan yüksek çıkabilir; yönetici miktarı karar verirken düzeltebilir (adjust).
        """
        q_star = _critical_quantile(holding_cost, shortage_cost)
        if self.db.get_bind().dialect.name == "postgresql":
            self.db.execute(select(func.pg_advisory_xact_lock(GENERATE_LOCK_KEY)))

        stmt = (
            select(Product)
            .where(Product.is_active.is_(True), Product.stock < stock_critical_threshold())
            .order_by(Product.id)
        )
        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)
        products = self.db.scalars(stmt).all()
        skip_reason = self._skip_reasons([p.id for p in products])
        skipped = {"skipped_pending": 0, "skipped_open_order": 0, "skipped_recently_rejected": 0}

        target_week = clock.now().date()
        forecasts_by_category: dict[int, list[Forecast]] = {}
        new_recs: list[StockRecommendation] = []

        for prod in products:
            reason_key = skip_reason.get(prod.id)
            if reason_key is not None:
                skipped[reason_key] += 1
                continue
            if prod.category_id not in forecasts_by_category:
                forecasts_by_category[prod.category_id] = self._upcoming_forecasts(prod.category_id, horizon_weeks)
            forecasts = forecasts_by_category[prod.category_id]

            reorder_pt = critical_threshold(prod)
            if forecasts:
                q_vals = [f.q90 if q_star >= 0.75 else (f.q50 if q_star >= 0.4 else f.q10) for f in forecasts]
                projected_demand = sum(q_vals)
                week_ref = forecasts[0].forecast_week
            else:
                projected_demand = float(max(reorder_pt or 10, 5))
                week_ref = target_week

            current_stock = prod.stock
            recommended_qty = max(1, math.ceil(projected_demand - current_stock + max(0, reorder_pt - current_stock)))

            lead_days = prod.lead_time_days or 7
            reason = (
                f"{horizon_weeks} haftalık tahminde {math.ceil(projected_demand)} adet talep ve "
                f"{lead_days} gün tedarik süresiyle {recommended_qty} adet sipariş önerildi."
            )[:255]

            new_recs.append(
                StockRecommendation(
                    product_id=prod.id,
                    category_id=prod.category_id,
                    forecast_week=week_ref,
                    recommended_quantity=recommended_qty,
                    adjusted_quantity=None,
                    reason=reason,
                    status=RecommendationStatus.PENDING.value,
                )
            )

        if new_recs:
            self.db.add_all(new_recs)
            self.db.flush()
        notify_recommendation_pending(
            self.db,
            count=len(new_recs),
            first_recommendation_id=min((r.id for r in new_recs), default=None),
            link="/stock/recommendations",
        )
        audit.record(
            self.db,
            AuditEvent.RECOMMENDATIONS_GENERATED,
            actor=actor,
            entity_type=ENTITY,
            entity_id=None,
            entity_label="Stok önerileri",
            new={
                "created": len(new_recs),
                "skipped": sum(skipped.values()),
                **skipped,
                "category_id": category_id,
                # Denetim ekranı kategori adını ek sorgu yapmadan gösterir; kategori sonradan silinse de okunur.
                "category_name": self._category_name(category_id),
            },
        )
        self.db.commit()
        return RecommendationGenerateResponse(created=len(new_recs), skipped=sum(skipped.values()), **skipped)

    def _category_name(self, category_id: int | None) -> str | None:
        category = self.db.get(Category, category_id) if category_id is not None else None
        return category.name if category else None

    def _skip_reasons(self, product_ids: list[int]) -> dict[int, str]:
        """Atlanacak ürün -> sebep (yanıttaki sayaç adı). Bir ürün birden çok sebebe uyarsa ilk sebep kullanılır."""
        if not product_ids:
            return {}
        cutoff = datetime.now(UTC) - timedelta(days=REJECTION_COOLDOWN_DAYS)
        rec_product = StockRecommendation.product_id
        checks = [
            (
                "skipped_pending",
                select(rec_product).where(
                    rec_product.in_(product_ids), StockRecommendation.status == RecommendationStatus.PENDING.value
                ),
            ),
            (
                "skipped_open_order",
                select(PurchaseOrderLine.product_id)
                .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderLine.purchase_order_id)
                .where(PurchaseOrderLine.product_id.in_(product_ids), PurchaseOrder.status.in_(OPEN_ORDER_STATUSES)),
            ),
            (
                "skipped_recently_rejected",
                select(rec_product).where(
                    rec_product.in_(product_ids),
                    StockRecommendation.status == RecommendationStatus.REJECTED.value,
                    StockRecommendation.decided_at >= cutoff,
                ),
            ),
        ]
        reasons: dict[int, str] = {}
        for key, query in checks:
            for product_id in self.db.scalars(query):
                reasons.setdefault(product_id, key)
        return reasons

    def decide(
        self,
        actor: User,
        recommendation_id: int,
        payload: RecommendationDecisionRequest,
    ) -> RecommendationDecisionResponse:
        """Öneriye karar verir. Durum değişikliği, onay/düzeltmede açılan taslak satın alma siparişi ve
        recommendation_decided denetim kaydı tek işlemde commit edilir; biri başarısız olursa hiçbiri kalmaz."""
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

        old_quantity = rec.recommended_quantity
        now = datetime.now(UTC)
        rec.decided_by_id = actor.id
        rec.decided_at = now
        rec.decision_note = payload.note

        drafts_created = 0
        draft_codes: list[str] = []
        skipped: list[dict] = []
        order_qty: int | None = None
        order_id: int | None = None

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
                commit=False,
            )
            drafts_created = len(draft_res.orders)
            order_id = draft_res.orders[0].id if draft_res.orders else None
            draft_codes = [d.code for d in draft_res.orders if getattr(d, "code", None)]
            skipped = [s.model_dump() if hasattr(s, "model_dump") else dict(s) for s in draft_res.skipped]

        audit.record(
            self.db,
            AuditEvent.RECOMMENDATION_DECIDED,
            actor=actor,
            entity_type=ENTITY,
            entity_id=rec.id,
            entity_label=rec.product.sku if rec.product else None,
            old={"status": RecommendationStatus.PENDING.value, "order_quantity": old_quantity},
            new={
                "action": payload.action,
                "status": rec.status,
                "order_quantity": order_qty,
                "purchase_order_id": order_id,
                "purchase_order_code": draft_codes[0] if draft_codes else None,
            },
        )
        self.db.commit()
        self.db.refresh(rec)

        return RecommendationDecisionResponse(
            recommendation=self._to_out(rec),
            drafts_created=drafts_created,
            draft_codes=draft_codes,
            skipped=skipped,
            metrics=self.metrics(),
        )
