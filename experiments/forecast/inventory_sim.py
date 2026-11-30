from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence
import numpy as np
import pandas as pd


def critical_quantile(holding_cost: float, shortage_cost: float) -> float:
    if holding_cost < 0 or shortage_cost <= 0:
        raise ValueError("Maliyetler gecersiz: holding_cost>=0 ve shortage_cost>0 olmali")
    return float(shortage_cost) / float(shortage_cost + holding_cost)


def validate_prices(prices: Sequence[float] | pd.Series | np.ndarray | None) -> np.ndarray:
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
    y = np.asarray(list(actuals), dtype=float)
    lo = np.asarray(list(lower), dtype=float)
    hi = np.asarray(list(upper), dtype=float)
    if not (y.shape == lo.shape == hi.shape) or y.size == 0:
        raise ValueError("Gercek ve aralik dizileri ayni pozitif boyutta olmalidir.")
    if np.any(lo > hi):
        raise ValueError("Alt sinir ust sinirdan buyuk olamaz.")
    return float(np.mean((y >= lo) & (y <= hi)))


def conformal_calibrate_intervals(
    cal_actuals: Iterable[float],
    cal_lower: Iterable[float],
    cal_upper: Iterable[float],
    test_lower: Iterable[float],
    test_upper: Iterable[float],
    alpha: float = 0.10,
) -> tuple[np.ndarray, np.ndarray, float]:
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


def evaluate_raw_vs_conformal_coverage(
    df: pd.DataFrame,
    actual_col: str = "y_true",
    lower_col: str = "q10",
    upper_col: str = "q90",
    split_col: str = "split",
    alpha: float = 0.10,
) -> pd.DataFrame:
    if not {actual_col, lower_col, upper_col}.issubset(df.columns):
        return pd.DataFrame(columns=["model", "raw_coverage", "conformal_coverage", "q_hat"])

    rows: list[dict[str, object]] = []
    group_cols = ["model"] if "model" in df.columns else []
    grouped = df.groupby(group_cols, dropna=False) if group_cols else [(("all",), df)]

    for key, g in grouped:
        model_name = key[0] if isinstance(key, tuple) else key
        if split_col in g.columns:
            cal_df = g[g[split_col] != "test"]
            test_df = g[g[split_col] == "test"]
        else:
            split_idx = max(1, int(len(g) * 0.7))
            cal_df = g.iloc[:split_idx]
            test_df = g.iloc[split_idx:]

        if cal_df.empty or test_df.empty:
            continue

        raw_cov = compute_interval_coverage(test_df[actual_col], test_df[lower_col], test_df[upper_col])
        adj_lo, adj_hi, q_hat = conformal_calibrate_intervals(
            cal_actuals=cal_df[actual_col],
            cal_lower=cal_df[lower_col],
            cal_upper=cal_df[upper_col],
            test_lower=test_df[lower_col],
            test_upper=test_df[upper_col],
            alpha=alpha,
        )
        cal_cov = compute_interval_coverage(test_df[actual_col], adj_lo, adj_hi)
        rows.append(
            {
                "model": model_name,
                "raw_coverage": round(raw_cov, 4),
                "conformal_coverage": round(cal_cov, 4),
                "q_hat": round(q_hat, 4),
            }
        )
    return pd.DataFrame(rows)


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
    prices: Sequence[float] | None,
    review_period: int = 1,
    lead_time: int = 1,
    holding_rate: float = 0.05,
    shortage_multiplier: float = 2.0,
    min_stock_baseline: float | None = None,
    initial_stock: float | None = None,
) -> PolicyResult:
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
    pipeline: list[tuple[int, float]] = []

    total_holding = 0.0
    total_shortage = 0.0
    total_demand = 0.0
    total_served = 0.0

    for t in range(demands.size):
        arrivals = sum(qty for arr_t, qty in pipeline if arr_t == t)
        pipeline = [(arr_t, qty) for arr_t, qty in pipeline if arr_t > t]
        on_hand += arrivals

        d_t = max(0.0, float(demands[t]))
        served = min(on_hand, d_t)
        shortage = max(0.0, d_t - on_hand)
        on_hand = max(0.0, on_hand - d_t)

        total_holding += on_hand * unit_prices[t] * holding_rate
        total_shortage += shortage * unit_prices[t] * shortage_multiplier
        total_demand += d_t
        total_served += served

        if t % review_period == 0:
            inv_position = on_hand + sum(qty for _, qty in pipeline)
            base_target = float(preds[t]) * cover_weeks
            target = max(float(min_stock_baseline), base_target) if min_stock_baseline is not None else base_target
            order_qty = max(0.0, target - inv_position)
            if order_qty > 0 and lead_time > 0:
                pipeline.append((t + lead_time, order_qty))
            elif order_qty > 0 and lead_time == 0:
                on_hand += order_qty

    fill_rate = (total_served / total_demand) if total_demand > 0 else 1.0
    name = (
        f"order_up_to(R={review_period},L={lead_time})"
        if min_stock_baseline is None
        else f"fixed_min_stock({min_stock_baseline})+RL(R={review_period},L={lead_time})"
    )
    return PolicyResult(
        policy_name=name,
        total_cost=round(total_holding + total_shortage, 4),
        holding_cost_total=round(total_holding, 4),
        shortage_cost_total=round(total_shortage, 4),
        fill_rate=round(fill_rate, 6),
    )


def run_inventory_simulation() -> tuple[pd.DataFrame, pd.DataFrame]:
    base_dir = Path(__file__).resolve().parent
    pred_path = base_dir / "predictions.parquet"
    cost_path = base_dir / "category_costs.parquet"
    if not pred_path.exists():
        raise RuntimeError(f"Tahmin verisi bulunamadi: {pred_path}")
    if not cost_path.exists():
        raise RuntimeError(f"Kategori maliyet verisi bulunamadi: {cost_path}")

    preds = pd.read_parquet(pred_path)
    costs = pd.read_parquet(cost_path)

    price_col = next((c for c in ["cost_price", "sale_price", "median_price", "unit_price", "price"] if c in costs.columns), None)
    if price_col is None:
        raise RuntimeError("Fiyat sutunu bulunamadi; sessiz 100 varsayimi yapilmayacak.")
    valid_prices = validate_prices(costs[price_col].dropna().tolist())
    default_price = float(np.median(valid_prices))

    holding_rate = 0.05
    shortage_mult = 2.0
    if "unit_holding_cost" in costs.columns and "unit_stockout_cost" in costs.columns:
        h_med = float(pd.to_numeric(costs["unit_holding_cost"], errors="coerce").dropna().median())
        s_med = float(pd.to_numeric(costs["unit_stockout_cost"], errors="coerce").dropna().median())
        if default_price > 0 and h_med > 0:
            holding_rate = min(0.5, max(0.01, h_med / default_price))
        if h_med > 0 and s_med > 0:
            shortage_mult = min(10.0, max(1.0, s_med / h_med))

    cov_df = evaluate_raw_vs_conformal_coverage(preds)

    actual_col = next((c for c in ["y_true", "actual", "quantity"] if c in preds.columns), None)
    pred_col = next((c for c in ["q50", "pred", "forecast"] if c in preds.columns), None)

    summary_rows: list[dict[str, object]] = []
    if actual_col and pred_col:
        sub = preds.dropna(subset=[actual_col, pred_col]).tail(12)
        if not sub.empty:
            demands = sub[actual_col].tolist()
            fcasts = sub[pred_col].tolist()
            fixed_min = float(np.median(demands))
            for r_p, l_t in [(1, 1), (1, 2)]:
                summary_rows.append(
                    simulate_order_up_to(
                        demands, fcasts, [default_price],
                        review_period=r_p, lead_time=l_t,
                        holding_rate=holding_rate, shortage_multiplier=shortage_mult,
                    ).__dict__
                )
                summary_rows.append(
                    simulate_order_up_to(
                        demands, fcasts, [default_price],
                        review_period=r_p, lead_time=l_t,
                        holding_rate=holding_rate, shortage_multiplier=shortage_mult,
                        min_stock_baseline=fixed_min,
                    ).__dict__
                )

    summary_df = pd.DataFrame(summary_rows) if summary_rows else pd.DataFrame(
        columns=["policy_name", "total_cost", "holding_cost_total", "shortage_cost_total", "fill_rate"]
    )
    return summary_df, cov_df
