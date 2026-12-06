from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from random import Random
from statistics import median

from app.core.clock import BUSINESS_TZ, as_business_time
from app.models.enums import StockMovementType

OUTGOING_MOVEMENT_TYPES: frozenset[StockMovementType] = frozenset(
    {
        StockMovementType.OUT,
        StockMovementType.ORDER_OUT,
        StockMovementType.COUNT_OUT,
    }
)

MANUAL_OUTGOING_TYPES: frozenset[StockMovementType] = frozenset(
    {
        StockMovementType.OUT,
        StockMovementType.COUNT_OUT,
    }
)


@dataclass(frozen=True)
class MovementSample:
    id: int
    product_id: int
    movement_type: StockMovementType
    quantity: int
    previous_stock: int
    created_at: datetime


@dataclass(frozen=True)
class AnomalyConfig:
    business_hour_start: int = 8
    business_hour_end: int = 20
    z_threshold: float = 3.0
    min_history: int = 5
    # Taban çizgisi: ürünün bu hareketten önceki en fazla bu kadar çıkışı
    history_window: int = 60
    stock_ratio_threshold: float = 0.70
    min_ratio_quantity: int = 10
    anomaly_threshold: float = 0.50


@dataclass(frozen=True)
class MovementAnomalyScore:
    movement_id: int
    score: float
    quantity_score: float
    time_score: float
    z_score: float | None
    local_hour: int
    is_anomaly: bool
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class CategoryRecall:
    injected: int
    detected: int
    recall: float


@dataclass(frozen=True)
class AnomalyDetectionReport:
    total_movements: int
    normal_count: int
    injected_count: int
    true_positives: int
    false_positives: int
    false_negatives: int
    recall: float
    precision: float
    f1_score: float
    by_category: dict[str, CategoryRecall]


def _robust_z_score(value: float, population: list[int]) -> float | None:
    if len(population) < 2:
        return None
    med = float(median(population))
    abs_devs = [abs(x - med) for x in population]
    mad = float(median(abs_devs))
    if mad > 0:
        return 0.6745 * (value - med) / mad

    sorted_vals = sorted(population)
    q1 = sorted_vals[len(sorted_vals) // 4]
    q3 = sorted_vals[(3 * len(sorted_vals)) // 4]
    iqr = float(q3 - q1)
    scale = iqr / 1.349 if iqr > 0 else max(med * 0.25, 1.0)
    return (value - med) / scale


def _quantity_score_from_z(z_score: float | None, z_threshold: float) -> float:
    if z_score is None or z_score <= 1.5:
        return 0.0
    if z_score < z_threshold:
        return 0.5 * (z_score - 1.5) / max(z_threshold - 1.5, 0.1)
    return min(1.0, 0.5 + 0.5 * (z_score - z_threshold) / max(z_threshold, 0.1))


def _time_anomaly_score(
    local_hour: int,
    movement_type: StockMovementType,
    config: AnomalyConfig,
) -> float:
    if config.business_hour_start <= local_hour < config.business_hour_end:
        return 0.0
    if local_hour >= 22 or local_hour < 7:
        base = 0.85
    else:
        base = 0.55
    if movement_type == StockMovementType.ORDER_OUT:
        return round(base * 0.6, 4)
    return base


def score_movements(
    samples: list[MovementSample],
    config: AnomalyConfig | None = None,
) -> dict[int, MovementAnomalyScore]:
    """Her çıkış, aynı ürünün kendisinden önceki çıkışlarına göre skorlanır.

    Hareketin kendisi ve sonraki hareketler taban çizgisine girmez (sızıntı olmaz); geçmişi
    min_history'den kısa olan üründe miktar sinyali üretilmez. Ölçekleri farklı ürünler
    birbirinin taban çizgisi olarak kullanılmaz.
    """
    cfg = config or AnomalyConfig()
    ordered = sorted(samples, key=lambda s: (as_business_time(s.created_at), s.id))
    history: dict[int, deque[int]] = defaultdict(lambda: deque(maxlen=cfg.history_window))

    results: dict[int, MovementAnomalyScore] = {}
    for sample in ordered:
        local_dt = as_business_time(sample.created_at).astimezone(BUSINESS_TZ)
        local_hour = local_dt.hour

        if sample.movement_type not in OUTGOING_MOVEMENT_TYPES:
            results[sample.id] = MovementAnomalyScore(
                movement_id=sample.id,
                score=0.0,
                quantity_score=0.0,
                time_score=0.0,
                z_score=None,
                local_hour=local_hour,
                is_anomaly=False,
                reasons=(),
            )
            continue

        product_history = history[sample.product_id]
        z_score = (
            _robust_z_score(float(sample.quantity), list(product_history))
            if len(product_history) >= cfg.min_history
            else None
        )
        product_history.append(sample.quantity)
        qty_score = _quantity_score_from_z(z_score, cfg.z_threshold)

        reasons: list[str] = []
        if z_score is not None and z_score >= cfg.z_threshold:
            reasons.append("unexpected_quantity")

        depletion_ratio = sample.quantity / sample.previous_stock if sample.previous_stock > 0 else 0.0
        if (
            sample.quantity >= cfg.min_ratio_quantity
            and depletion_ratio >= cfg.stock_ratio_threshold
            and (sample.movement_type in MANUAL_OUTGOING_TYPES or (z_score is not None and z_score >= 2.0))
        ):
            qty_score = max(qty_score, 0.65)
            reasons.append("high_stock_depletion")

        time_score = _time_anomaly_score(local_hour, sample.movement_type, cfg)
        if time_score >= cfg.anomaly_threshold:
            reasons.append("off_hours")

        combined_score = 1.0 - (1.0 - qty_score) * (1.0 - time_score)
        combined_score = round(min(1.0, max(0.0, combined_score)), 4)
        is_anomaly = combined_score >= cfg.anomaly_threshold
        if is_anomaly and not reasons:
            reasons.append("combined_signal")

        results[sample.id] = MovementAnomalyScore(
            movement_id=sample.id,
            score=combined_score,
            quantity_score=round(qty_score, 4),
            time_score=round(time_score, 4),
            z_score=round(z_score, 2) if z_score is not None else None,
            local_hour=local_hour,
            is_anomaly=is_anomaly,
            reasons=tuple(reasons),
        )

    return results


def evaluate_detection(
    scores: dict[int, MovementAnomalyScore],
    injected_labels: dict[int, str],
) -> AnomalyDetectionReport:
    injected_ids = set(injected_labels)
    predicted_ids = {mid for mid, item in scores.items() if item.is_anomaly}

    tp = len(injected_ids & predicted_ids)
    fp = len(predicted_ids - injected_ids)
    fn = len(injected_ids - predicted_ids)

    recall = tp / len(injected_ids) if injected_ids else 0.0
    precision = tp / len(predicted_ids) if predicted_ids else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    grouped: dict[str, list[int]] = defaultdict(list)
    for mid, label in injected_labels.items():
        grouped[label].append(mid)

    by_category: dict[str, CategoryRecall] = {}
    for label, mids in sorted(grouped.items()):
        detected = sum(1 for mid in mids if mid in predicted_ids)
        by_category[label] = CategoryRecall(
            injected=len(mids),
            detected=detected,
            recall=round(detected / len(mids), 4),
        )

    total = len(scores)
    return AnomalyDetectionReport(
        total_movements=total,
        normal_count=total - len(injected_ids),
        injected_count=len(injected_ids),
        true_positives=tp,
        false_positives=fp,
        false_negatives=fn,
        recall=round(recall, 4),
        precision=round(precision, 4),
        f1_score=round(f1, 4),
        by_category=by_category,
    )


def run_synthetic_benchmark(
    seed: int = 42,
    normal_per_product: int = 40,
    anomalies_per_type: int = 10,
    config: AnomalyConfig | None = None,
) -> AnomalyDetectionReport:
    """Normal stok hareketlerine yapay hatalar ekleyip yakalama oranini raporlar."""
    rng = Random(seed)
    base_day = datetime(2026, 11, 1, 0, 0)
    product_profiles = [
        (1, 2, 6),
        (2, 5, 12),
        (3, 10, 20),
        (4, 1, 4),
        (5, 8, 15),
    ]

    samples: list[MovementSample] = []
    injected_labels: dict[int, str] = {}
    next_id = 1

    # Normal mesai ici stok cikislari
    for product_id, low, high in product_profiles:
        for _ in range(normal_per_product):
            day_offset = rng.randint(0, 29)
            hour = rng.randint(9, 18)
            minute = rng.randint(0, 59)
            qty = rng.randint(low, high)
            mtype = rng.choice([StockMovementType.ORDER_OUT, StockMovementType.OUT])
            samples.append(
                MovementSample(
                    id=next_id,
                    product_id=product_id,
                    movement_type=mtype,
                    quantity=qty,
                    previous_stock=qty * 5 + 25,
                    created_at=as_business_time(base_day + timedelta(days=day_offset, hours=hour, minutes=minute)),
                )
            )
            next_id += 1

    # 1) Yapay asiri miktar cikisi (yanlis giris / kayip)
    for idx in range(anomalies_per_type):
        product_id, _, high = product_profiles[idx % len(product_profiles)]
        qty = high * rng.randint(5, 8)
        samples.append(
            MovementSample(
                id=next_id,
                product_id=product_id,
                movement_type=StockMovementType.OUT,
                quantity=qty,
                previous_stock=qty + 15,
                created_at=as_business_time(base_day + timedelta(days=rng.randint(0, 29), hours=rng.randint(10, 17))),
            )
        )
        injected_labels[next_id] = "unexpected_quantity"
        next_id += 1

    # 2) Yapay gece / mesai disi cikis
    night_hours = [0, 1, 2, 3, 4, 5, 22, 23]
    for idx in range(anomalies_per_type):
        product_id, low, high = product_profiles[idx % len(product_profiles)]
        qty = rng.randint(low, high)
        samples.append(
            MovementSample(
                id=next_id,
                product_id=product_id,
                movement_type=rng.choice([StockMovementType.OUT, StockMovementType.COUNT_OUT]),
                quantity=qty,
                previous_stock=qty * 5 + 25,
                created_at=as_business_time(
                    base_day + timedelta(days=rng.randint(0, 29), hours=rng.choice(night_hours))
                ),
            )
        )
        injected_labels[next_id] = "off_hours"
        next_id += 1

    # 3) Yapay birlesik anomali (gece + asiri miktar)
    for idx in range(anomalies_per_type):
        product_id, _, high = product_profiles[idx % len(product_profiles)]
        qty = high * rng.randint(4, 7)
        samples.append(
            MovementSample(
                id=next_id,
                product_id=product_id,
                movement_type=StockMovementType.OUT,
                quantity=qty,
                previous_stock=qty + 10,
                created_at=as_business_time(
                    base_day + timedelta(days=rng.randint(0, 29), hours=rng.choice(night_hours))
                ),
            )
        )
        injected_labels[next_id] = "combined"
        next_id += 1

    scores = score_movements(samples, config=config)
    return evaluate_detection(scores, injected_labels)


if __name__ == "__main__":
    report = run_synthetic_benchmark()
    print("=== PBI-50 Stok Hareketi Anomali Tespiti - Yapay Hata Raporu ===")
    print(
        f"Toplam hareket   : {report.total_movements} "
        f"(Normal: {report.normal_count}, Yapay hata: {report.injected_count})"
    )
    print(
        f"Yakalanan (TP)   : {report.true_positives} | "
        f"Kacirilan (FN): {report.false_negatives} | "
        f"Yanlis alarm (FP): {report.false_positives}"
    )
    print(f"Yakalama (Recall): {report.recall * 100:.2f}%")
    print(f"Kesinlik (Prec.) : {report.precision * 100:.2f}%")
    print(f"F1 Skoru         : {report.f1_score * 100:.2f}%")
    for name, cat in report.by_category.items():
        print(f"  - {name:20s}: {cat.detected}/{cat.injected} ({cat.recall * 100:.2f}%)")
