from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence
import numpy as np
import pandas as pd


def critical_quantile(holding_cost: float, shortage_cost: float) -> float:
    """Compute critical fractile q* = shortage_cost / (shortage_cost + holding_cost)."""
    if holding_cost < 0 or shortage_cost <= 0:
        raise ValueError("Maliyetler gecersiz: holding_cost>=0 ve shortage_cost>0 olmali")
    return float(shortage_cost) / float(shortage_cost + holding_cost)


def validate_prices(prices: Sequence[float] | pd.Series | np.ndarray) -> np.ndarray:
    """Validate price data without silent fallback (never defaults missing prices to 100)."""
    if prices is None:
        raise RuntimeError("Fiyat verisi bulunamadi veya indirilemedi.")
    arr = np.asarray(prices, dtype=float)
    if arr.size == 0 or np.any(~np.isfinite(arr)) or np.any(arr <= 0):
        raise ValueError("Fiyat serisi bos, NaN veya pozitif olmayan deger iceremez.")
    return arr


def compute_interval_coverage(
    actuals: Iterable[float],
    lower: Iterable[float],
    upper: Iterable[float],
) -> float:
    """Empirical coverage of prediction intervals [lower, upper] on test data."""
    y = np.asarray(list(actuals), dtype=float)
    lo = np.asarray(list(lower), dtype=float)
    hi = np.asarray(list(upper), dtype=float)
    if not (y.shape == lo.shape == hi.shape) or y.size == 0:
        raise ValueError("Gercek ve aralik dizileri ayni pozitif boyutta olmalidir.")
    if np.any(lo > hi):
        raise ValueError("Alt sinir ust sinirdan buyuk olamaz.")
    covered = (y >= lo) & (y <= hi)
    return float(np.mean(covered))


def conformal_calibrate_intervals(
    cal_actuals: Iterable[float],
    cal_lower: Iterable[float],
    cal_upper: Iterable[float],
    test_lower: Iterable[float],
    test_upper: Iterable[float],
    alpha: float = 0.10,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Split-conformal adjustment for [lower, upper] intervals at miscoverage level alpha."""
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha (0, 1) araliginda olmalidir.")
    y_cal = np.asarray(list(cal_actuals), dtype=float)
    lo_cal = np.asarray(list(cal_lower), dtype=float)
    hi_cal = np.asarray(list(cal_upper), dtype=float)
    if not (y_cal.shape == lo_cal.shape == hi_cal.shape) or y_cal.size == 0:
        raise ValueError("Kalibrasyon dizileri esit ve bos olmayan boyutta olmalidir.")

    scores = np.maximum(lo_cal - y_cal, y_cal - hi_cal)
    n = scores.size
    q_level = min(1.0, (n + 1) * (1.0 - alpha) / n)
    q_hat = max(0.0, float(np.quantile(scores, q_level, method="higher")))

    adj_lo = np.asarray(list(test_lower), dtype=float) - q_hat
    adj_hi = np.asarray(list(test_upper), dtype=float) + q_hat
    return adj_lo, adj_hi, q_hat


@dataclass(frozen=True)
class PolicyResult:
    policy_name: str
    total_cost: float
    holding_cost_total: float
    shortage_cost_total: float
    fill_rate: float


def simulate_order_up_to(
    weekly_demand: Sequence[float],
    forecast_per_period: Sequence[float],
    prices: Sequence[float],
    review_period: int = 1,
    lead_time: int = 1,
    holding_rate: float = 0.05,
    shortage_multiplier: float = 2.0,
    min_stock_baseline: float | None = None,
    initial_stock: float | None = None,
) -> PolicyResult:
    """Simulate order-up-to target over review_period + lead_time weeks (R + L)."""
    if review_period < 1 or lead_time < 0:
        raise ValueError("review_period >= 1 ve lead_time >= 0 olmalidir.")
    unit_prices = validate_prices(prices)
    demands = np.asarray(list(weekly_demand), dtype=float)
    preds = np.asarray(list(forecast_per_period), dtype=float)
    if demands.size == 0 or demands.shape != preds.shape:
        raise ValueError("Talep ve tahmin dizileri esit ve bos olmayan boyutta olmalidir.")
    if unit_prices.size == 1 and demands.size > 1:
        unit_prices = np.repeat(unit_prices[0], demands.size)
    elif unit_prices.size != demands.size:
        raise ValueError("Fiyat dizisi uzunlugu talep dizisi ile eslesmelidir.")

    cover_weeks = review_period + lead_time
    on_hand = float(preds[0] * cover_weeks if initial_stock is None else initial_stock)
    pipeline: list[tuple[int, float]] = []  # (arrival_step, qty)

    total_holding = 0.0
    total_shortage = 0.0
    total_demand = 0.0
    total_served = 0.0

    for t in range(demands.size):
        # Gelen tedarikleri teslim al
        arrivals = sum(qty for arr_t, qty in pipeline if arr_t == t)
        pipeline = [(arr_t, qty) for arr_t, qty in pipeline if arr_t > t]
        on_hand += arrivals

        # Talep karsilama
        d_t = max(0.0, float(demands[t]))
        served = min(on_hand, d_t)
        shortage = max(0.0, d_t - on_hand)
        on_hand = max(0.0, on_hand - d_t)

        h_cost = on_hand * unit_prices[t] * holding_rate
        s_cost = shortage * unit_prices[t] * shortage_multiplier
        total_holding += h_cost
        total_shortage += s_cost

        total_demand += d_t
        total_served += served

        # Yenileme doneminde hedef stok (R + L hafta talebi) icin siparis ver
        if t % review_period == 0:
            inv_position = on_hand + sum(qty for _, qty in pipeline)
            if min_stock_baseline is not None:
                target = max(float(min_stock_baseline), float(preds[t]) * cover_weeks)
            else:
                target = float(preds[t]) * cover_weeks
            order_qty = max(0.0, target - inv_position)
            if order_qty > 0 and lead_time > 0:
                pipeline.append((t + lead_time, order_qty))
            elif order_qty > 0 and lead_time == 0:
                on_hand += order_qty

    fill_rate = (total_served / total_demand) if total_demand > 0 else 1.0
    name = f"order_up_to(R={review_period},L={lead_time})" if min_stock_baseline is None else f"min_stock({min_stock_baseline})+RL(R={review_period},L={lead_time})"
    return PolicyResult(
        policy_name=name,
        total_cost=round(total_holding + total_shortage, 4),
        holding_cost_total=round(total_holding, 4),
        shortage_cost_total=round(total_shortage, 4),
        fill_rate=round(fill_rate, 6),
    )
