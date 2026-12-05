"""PBI-42: Talep tahmini deneyi (Referanslar, LightGBM Kantil, Chronos-2 Zero-Shot)."""

from __future__ import annotations

import os
import random
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import torch
from chronos import Chronos2Pipeline

SEED = 42
HORIZON = 4
TEST_WEEKS = 12
CALIB_WEEKS = 12
QUANTILES = [0.1, 0.5, 0.9]
CHRONOS_MODEL = "amazon/chronos-2"
# Model sürümü sabitlenir; Hugging Face deposu güncellense de sonuçlar değişmez.
CHRONOS_REVISION = "29ec3766d36d6f73f0696f85560a422f50e8498c"

FORECAST_DIR = Path(__file__).resolve().parent
SERIES_PATH = FORECAST_DIR / "series.parquet"
PREDICTIONS_PATH = FORECAST_DIR / "predictions.parquet"
METRICS_PATH = FORECAST_DIR / "metrics_summary.csv"


def set_seed(seed: int = SEED) -> None:
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(y_true - y_pred)))


def smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    denom = np.abs(y_true) + np.abs(y_pred)
    diff = np.abs(y_true - y_pred)
    ratio = np.divide(2.0 * diff, denom, out=np.zeros_like(denom, dtype=float), where=denom != 0)
    return float(np.mean(ratio) * 100.0)


def pinball_loss(y_true: np.ndarray, y_pred: np.ndarray, q: float) -> float:
    err = y_true - y_pred
    return float(np.mean(np.maximum(q * err, (q - 1.0) * err)))


def enforce_quantile_order(q10: np.ndarray, q50: np.ndarray, q90: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    stacked = np.vstack([np.maximum(0.0, q10), np.maximum(0.0, q50), np.maximum(0.0, q90)])
    stacked.sort(axis=0)
    return stacked[0], stacked[1], stacked[2]


def evaluate_predictions(pred_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for model_name, grp in pred_df.groupby("model", sort=False):
        y = grp["y_true"].to_numpy(dtype=float)
        q10 = grp["q10"].to_numpy(dtype=float)
        q50 = grp["q50"].to_numpy(dtype=float)
        q90 = grp["q90"].to_numpy(dtype=float)
        pb10 = pinball_loss(y, q10, 0.1)
        pb50 = pinball_loss(y, q50, 0.5)
        pb90 = pinball_loss(y, q90, 0.9)
        rows.append(
            {
                "Model": model_name,
                "MAE": round(mae(y, q50), 4),
                "sMAPE (%)": round(smape(y, q50), 2),
                "Pinball q10": round(pb10, 4),
                "Pinball q50": round(pb50, 4),
                "Pinball q90": round(pb90, 4),
                "Ortalama Pinball": round((pb10 + pb50 + pb90) / 3.0, 4),
            }
        )
    return pd.DataFrame(rows).sort_values("Ortalama Pinball").reset_index(drop=True)


def build_rolling_targets(series: pd.DataFrame, start_idx: int, end_idx: int, split_name: str) -> pd.DataFrame:
    weeks = sorted(series["week"].unique())
    piv = series.pivot(index="week", columns="category_id", values="quantity").loc[weeks]
    cat_names = series.drop_duplicates("category_id").set_index("category_id")["category_name"].to_dict()

    records = []
    for origin_idx in range(start_idx - 1, end_idx - HORIZON + 1):
        origin_week = weeks[origin_idx]
        for h in range(1, HORIZON + 1):
            target_idx = origin_idx + h
            target_week = weeks[target_idx]
            y_vals = piv.iloc[target_idx]
            for cat_id, y_val in y_vals.items():
                records.append(
                    {
                        "split": split_name,
                        "category_id": int(cat_id),
                        "category_name": cat_names[cat_id],
                        "origin_idx": origin_idx,
                        "origin_week": origin_week,
                        "horizon": h,
                        "target_idx": target_idx,
                        "target_week": target_week,
                        "y_true": float(y_val),
                    }
                )
    return pd.DataFrame(records)
def predict_baselines(series: pd.DataFrame, targets: pd.DataFrame) -> pd.DataFrame:
    weeks = sorted(series["week"].unique())
    piv = series.pivot(index="week", columns="category_id", values="quantity").loc[weeks]
    vals = piv.to_numpy(dtype=float)
    cat_ids = list(piv.columns)
    cat_to_col = {c: i for i, c in enumerate(cat_ids)}

    naive_rows, ma_rows = [], []
    for (origin_idx, h), grp in targets.groupby(["origin_idx", "horizon"], sort=True):
        hist = vals[: origin_idx + 1]

        naive_point = hist[-1]
        if len(hist) > h:
            naive_err = hist[h:] - hist[:-h]
            n_q10_off = np.quantile(naive_err, 0.1, axis=0)
            n_q90_off = np.quantile(naive_err, 0.9, axis=0)
        else:
            n_q10_off = np.zeros_like(naive_point)
            n_q90_off = np.zeros_like(naive_point)
        n_q10, n_q50, n_q90 = enforce_quantile_order(naive_point + n_q10_off, naive_point, naive_point + n_q90_off)

        ma_series = pd.DataFrame(hist).rolling(4, min_periods=1).mean().to_numpy()
        ma_point = ma_series[-1]
        if len(hist) > h:
            ma_err = hist[h:] - ma_series[:-h]
            m_q10_off = np.quantile(ma_err, 0.1, axis=0)
            m_q90_off = np.quantile(ma_err, 0.9, axis=0)
        else:
            m_q10_off = np.zeros_like(ma_point)
            m_q90_off = np.zeros_like(ma_point)
        m_q10, m_q50, m_q90 = enforce_quantile_order(ma_point + m_q10_off, ma_point, ma_point + m_q90_off)

        for row in grp.itertuples(index=False):
            c_idx = cat_to_col[row.category_id]
            base = row._asdict()
            naive_rows.append({**base, "model": "Geçen Haftanın Aynısı", "q10": float(n_q10[c_idx]), "q50": float(n_q50[c_idx]), "q90": float(n_q90[c_idx])})
            ma_rows.append({**base, "model": "Hareketli Ortalama (4H)", "q10": float(m_q10[c_idx]), "q50": float(m_q50[c_idx]), "q90": float(m_q90[c_idx])})

    return pd.DataFrame(naive_rows + ma_rows)


def _make_lgb_features(piv: pd.DataFrame, weeks: list[pd.Timestamp], origin_idx: int, h: int) -> pd.DataFrame:
    hist = piv.iloc[: origin_idx + 1]
    target_week = weeks[origin_idx + h]
    woy = target_week.isocalendar().week

    last = hist.iloc[-1].to_numpy(dtype=float)
    lag1 = hist.iloc[-2].to_numpy(dtype=float) if len(hist) >= 2 else last
    lag2 = hist.iloc[-3].to_numpy(dtype=float) if len(hist) >= 3 else lag1
    lag3 = hist.iloc[-4].to_numpy(dtype=float) if len(hist) >= 4 else lag2
    lag4 = hist.iloc[-5].to_numpy(dtype=float) if len(hist) >= 5 else lag3
    lag8 = hist.iloc[-9].to_numpy(dtype=float) if len(hist) >= 9 else lag4
    w4 = hist.iloc[-4:].to_numpy(dtype=float)
    w8 = hist.iloc[-8:].to_numpy(dtype=float)

    return pd.DataFrame(
        {
            "category_id": piv.columns.to_numpy(dtype=int),
            "horizon": h,
            "month": target_week.month,
            "woy_sin": np.sin(2.0 * np.pi * woy / 52.0),
            "woy_cos": np.cos(2.0 * np.pi * woy / 52.0),
            "lag_0": last,
            "lag_1": lag1,
            "lag_2": lag2,
            "lag_3": lag3,
            "lag_4": lag4,
            "lag_8": lag8,
            "roll_mean_4": w4.mean(axis=0),
            "roll_std_4": w4.std(axis=0),
            "roll_mean_8": w8.mean(axis=0),
            "roll_std_8": w8.std(axis=0),
            "roll_max_8": w8.max(axis=0),
            "zero_rate_8": (w8 == 0).mean(axis=0),
        }
    )


def predict_lightgbm(series: pd.DataFrame, targets: pd.DataFrame, max_train_idx: int) -> pd.DataFrame:
    weeks = sorted(series["week"].unique())
    piv = series.pivot(index="week", columns="category_id", values="quantity").loc[weeks]

    train_X_parts, train_y_parts = [], []
    for origin_idx in range(4, max_train_idx - HORIZON + 1):
        for h in range(1, HORIZON + 1):
            train_X_parts.append(_make_lgb_features(piv, weeks, origin_idx, h))
            train_y_parts.append(piv.iloc[origin_idx + h].to_numpy(dtype=float))

    X_train = pd.concat(train_X_parts, ignore_index=True)
    y_train = np.concatenate(train_y_parts)

    models = {}
    for q in QUANTILES:
        model = lgb.LGBMRegressor(
            objective="quantile",
            alpha=q,
            n_estimators=160,
            learning_rate=0.05,
            num_leaves=31,
            min_child_samples=20,
            subsample_for_bin=5000,
            random_state=SEED,
            n_jobs=4,
            verbose=-1,
        )
        model.fit(X_train, y_train, categorical_feature=["category_id"])
        models[q] = model

    out_rows = []
    for (origin_idx, h), grp in targets.groupby(["origin_idx", "horizon"], sort=True):
        X_pred = _make_lgb_features(piv, weeks, origin_idx, h)
        q10, q50, q90 = enforce_quantile_order(
            models[0.1].predict(X_pred),
            models[0.5].predict(X_pred),
            models[0.9].predict(X_pred),
        )
        pred_map = {int(cid): (float(a), float(b), float(c)) for cid, a, b, c in zip(X_pred["category_id"], q10, q50, q90)}
        for row in grp.itertuples(index=False):
            a, b, c = pred_map[row.category_id]
            out_rows.append({**row._asdict(), "model": "LightGBM (Kantil)", "q10": a, "q50": b, "q90": c})

    return pd.DataFrame(out_rows)
def predict_chronos2(series: pd.DataFrame, targets: pd.DataFrame, pipeline: Chronos2Pipeline) -> pd.DataFrame:
    weeks = sorted(series["week"].unique())
    out_rows = []

    for origin_idx, grp in targets.groupby("origin_idx", sort=True):
        origin_week = weeks[origin_idx]
        context_df = series[series["week"] <= origin_week][["category_id", "week", "quantity"]].copy()
        context_df["quantity"] = context_df["quantity"].astype("float32")

        pred_df = pipeline.predict_df(
            context_df,
            prediction_length=HORIZON,
            quantile_levels=QUANTILES,
            id_column="category_id",
            timestamp_column="week",
            target="quantity",
        )
        pred_df = pred_df.sort_values(["category_id", "week"]).copy()
        pred_df["horizon"] = pred_df.groupby("category_id").cumcount() + 1

        q10, q50, q90 = enforce_quantile_order(
            pred_df["0.1"].to_numpy(dtype=float),
            pred_df["0.5"].to_numpy(dtype=float),
            pred_df["0.9"].to_numpy(dtype=float),
        )
        pred_df["q10"], pred_df["q50"], pred_df["q90"] = q10, q50, q90

        pred_lookup = {
            (int(r.category_id), int(r.horizon)): (float(r.q10), float(r.q50), float(r.q90))
            for r in pred_df.itertuples(index=False)
        }
        for row in grp.itertuples(index=False):
            a, b, c = pred_lookup[(row.category_id, row.horizon)]
            out_rows.append({**row._asdict(), "model": "Chronos-2 (Zero-Shot)", "q10": a, "q50": b, "q90": c})

    return pd.DataFrame(out_rows)


def run_experiment(series_path: Path = SERIES_PATH) -> tuple[pd.DataFrame, pd.DataFrame]:
    set_seed(SEED)
    series = pd.read_parquet(series_path)
    series["week"] = pd.to_datetime(series["week"])
    series = series.sort_values(["category_id", "week"]).reset_index(drop=True)

    weeks = sorted(series["week"].unique())
    n_weeks = len(weeks)
    test_start_idx = n_weeks - TEST_WEEKS
    calib_start_idx = test_start_idx - CALIB_WEEKS

    calib_targets = build_rolling_targets(series, calib_start_idx, test_start_idx - 1, "calibration")
    test_targets = build_rolling_targets(series, test_start_idx, n_weeks - 1, "test")
    all_targets = pd.concat([calib_targets, test_targets], ignore_index=True)

    print(f"Toplam hafta: {n_weeks} | Eğitim: 0..{calib_start_idx - 1} | Kalibrasyon: {calib_start_idx}..{test_start_idx - 1} | Test: {test_start_idx}..{n_weeks - 1}")
    print("1/3 Referans modeller çalıştırılıyor...")
    base_preds = predict_baselines(series, all_targets)

    print("2/3 LightGBM kantil modelleri eğitiliyor...")
    lgb_calib = predict_lightgbm(series, calib_targets, max_train_idx=calib_start_idx - 1)
    lgb_test = predict_lightgbm(series, test_targets, max_train_idx=test_start_idx - 1)

    print("3/3 Chronos-2 (amazon/chronos-2) zero-shot modeli yükleniyor...")
    pipeline = Chronos2Pipeline.from_pretrained(CHRONOS_MODEL, revision=CHRONOS_REVISION, device_map="cpu")
    chronos_preds = predict_chronos2(series, all_targets, pipeline)

    all_preds = pd.concat([base_preds, lgb_calib, lgb_test, chronos_preds], ignore_index=True)
    all_preds.to_parquet(PREDICTIONS_PATH, index=False)

    test_summary = evaluate_predictions(all_preds[all_preds["split"] == "test"])
    test_summary.to_csv(METRICS_PATH, index=False)
    return all_preds, test_summary


if __name__ == "__main__":
    _, summary = run_experiment()
    print("\n=== TEST DÖNEMİ (SON 12 HAFTA) KARŞILAŞTIRMA TABLOSU ===")
    print(summary.to_string(index=False))
