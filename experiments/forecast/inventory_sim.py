"""PBI-43: Maliyet tabanli envanter politikasi simulasyonu ve stoksuz kalma analizi."""

from __future__ import annotations

import sys
from pathlib import Path

import kagglehub
import numpy as np
import pandas as pd

FORECAST_DIR = Path(__file__).resolve().parent
SERIES_PATH = FORECAST_DIR / "series.parquet"
PREDICTIONS_PATH = FORECAST_DIR / "predictions.parquet"
COSTS_PATH = FORECAST_DIR / "category_costs.parquet"
POLICY_CSV_PATH = FORECAST_DIR / "policy_comparison.csv"
SENSITIVITY_CSV_PATH = FORECAST_DIR / "sensitivity_summary.csv"

COST_RATIO = 0.60
MARGIN_RATIO = 0.40
WEEKLY_HOLDING_RATE = 0.02  # Haftalik elde tutma maliyeti = birim maliyetin %2'si
COVER_WEEKS = 4


def load_category_costs(series: pd.DataFrame, costs_path: Path = COSTS_PATH) -> pd.DataFrame:
    """Olist urun fiyatlarindan kategori bazli satis fiyati, birim maliyet ve stoksuz kalma maliyetini hesaplar."""
    if costs_path.exists():
        return pd.read_parquet(costs_path)

    cats = series[["category_id", "category_name"]].drop_duplicates().sort_values("category_id")
    try:
        data_dir = Path(kagglehub.dataset_download("olistbr/brazilian-ecommerce"))
        items = pd.read_csv(data_dir / "olist_order_items_dataset.csv", usecols=["product_id", "price"])
        products = pd.read_csv(data_dir / "olist_products_dataset.csv", usecols=["product_id", "product_category_name"])
        trans_path = data_dir / "product_category_name_translation.csv"
        tdf = pd.read_csv(trans_path) if trans_path.exists() else pd.DataFrame()
        trans = dict(zip(tdf.iloc[:, 0], tdf.iloc[:, 1])) if not tdf.empty else {}

        sys.path.insert(0, str(FORECAST_DIR.parents[1] / "backend"))
        from app.olist.categories import category_name

        merged = items.merge(products, on="product_id", how="left")
        merged["category_name"] = merged["product_category_name"].fillna("").map(lambda c: category_name(c or None, trans))
        med = merged.groupby("category_name", as_index=False)["price"].median().rename(columns={"price": "sale_price"})
        df = cats.merge(med, on="category_name", how="left")
        df["sale_price"] = df["sale_price"].fillna(df["sale_price"].median())
    except Exception:
        df = cats.copy()
        df["sale_price"] = 100.0

    df["cost_price"] = (df["sale_price"] * COST_RATIO).round(2)
    df["unit_stockout_cost"] = (df["sale_price"] * MARGIN_RATIO).round(2)
    df["unit_holding_cost"] = (df["cost_price"] * WEEKLY_HOLDING_RATE).round(4)
    df.to_parquet(costs_path, index=False)
    return df


def compute_conformal_offsets(preds: pd.DataFrame, model_name: str, alpha: float = 0.90) -> dict[int, float]:
    """Kalibrasyon kumesindeki (split=='calibration') pozitif artik hatalardan kategori bazli konformal tampon uretir."""
    cal = preds[(preds["split"] == "calibration") & (preds["model"] == model_name)].copy()
    if cal.empty:
        return {}

    # 4 haftalik pencere toplami uzerinden kalibrasyon hatasi
    win = (
        cal.groupby(["category_id", "origin_idx"], as_index=False)
        .agg(y_sum=("y_true", "sum"), q50_sum=("q50", "sum"))
    )
    win["pos_err"] = np.maximum(0.0, win["y_sum"] - win["q50_sum"])

    offsets: dict[int, float] = {}
    for cid, grp in win.groupby("category_id"):
        errs = grp["pos_err"].to_numpy(dtype=float)
        n = len(errs)
        # Sonlu orneklem konformal duzeltmesi: ceil((n + 1) * alpha) / n
        q_level = min(1.0, np.ceil((n + 1) * alpha) / n)
        offsets[int(cid)] = float(np.quantile(errs, q_level))
    return offsets
def _build_weekly_targets(
    series: pd.DataFrame,
    preds: pd.DataFrame,
    costs: pd.DataFrame,
    model_name: str | None,
    policy_type: str,
    conformal_offsets: dict[int, float] | None = None,
    stockout_mult: float = 1.0,
) -> pd.DataFrame:
    """Test donemindeki tum 12 hafta (target_idx 93..104) icin kategori bazli hedef stok seviyelerini olusturur."""
    weeks = sorted(series["week"].unique())
    test_preds = preds[preds["split"] == "test"].copy()
    test_target_indices = sorted(test_preds["target_idx"].unique())
    piv = series.pivot(index="week", columns="category_id", values="quantity").loc[weeks]
    cat_ids = sorted(piv.columns.astype(int).tolist())

    cost_map = costs.set_index("category_id").to_dict("index")
    conformal_offsets = conformal_offsets or {}

    if model_name is not None:
        mp = test_preds[test_preds["model"] == model_name].copy()
        max_origin = int(mp["origin_idx"].max())
    else:
        mp = pd.DataFrame()
        max_origin = max(test_target_indices) - 1

    rows = []
    for t_idx in test_target_indices:
        origin_idx = min(t_idx - 1, max_origin)
        min_h = t_idx - origin_idx  # origin_idx=100 icin t_idx=102 -> h=2..4

        if policy_type == "erp_4w":
            hist_4w = piv.iloc[max(0, t_idx - 4) : t_idx].mean(axis=0) * COVER_WEEKS
            for cid in cat_ids:
                rows.append({"target_idx": t_idx, "category_id": cid, "target_stock": float(np.ceil(hist_4w[cid]))})
            continue

        sub = mp[(mp["origin_idx"] == origin_idx) & (mp["horizon"] >= min_h)]
        agg = sub.groupby("category_id", as_index=False).agg(
            q10_sum=("q10", "sum"),
            q50_sum=("q50", "sum"),
            q90_sum=("q90", "sum"),
        )
        # Son 3 haftada ufuk kisaldigi icin kalan hafta sayisiyla orantila
        rem_weeks = 4 - min_h + 1
        scale = 4.0 / rem_weeks

        for r in agg.itertuples(index=False):
            cid = int(r.category_id)
            q10_4w = r.q10_sum * scale
            q50_4w = r.q50_sum * scale
            q90_4w = r.q90_sum * scale

            if policy_type == "q50":
                raw_s = q50_4w
            elif policy_type == "q90":
                raw_s = q90_4w
            elif policy_type == "conformal":
                raw_s = q50_4w + conformal_offsets.get(cid, 0.0)
            elif policy_type == "newsvendor":
                c_u = cost_map[cid]["unit_stockout_cost"] * stockout_mult
                c_o = cost_map[cid]["unit_holding_cost"] * 2.0  # Ortalama 2 haftalik elde tutma ufku
                tau = c_u / (c_u + c_o) if (c_u + c_o) > 0 else 0.5
                if tau <= 0.5:
                    w = tau / 0.5
                    raw_s = (1.0 - w) * q10_4w + w * q50_4w
                elif tau <= 0.9:
                    w = (tau - 0.5) / 0.4
                    raw_s = (1.0 - w) * q50_4w + w * q90_4w
                else:
                    # 0.90 uzerindeki kritik oranlar icin ust kuyruk genislemesi
                    tail_step = max(0.0, q90_4w - q50_4w)
                    raw_s = q90_4w + ((tau - 0.9) / 0.1) * 0.5 * tail_step
            else:
                raise ValueError(f"Bilinmeyen politika: {policy_type}")

            rows.append({"target_idx": t_idx, "category_id": cid, "target_stock": float(np.ceil(max(0.0, raw_s)))})

    return pd.DataFrame(rows)
def simulate_policy(
    series: pd.DataFrame,
    targets_df: pd.DataFrame,
    costs: pd.DataFrame,
    policy_label: str,
    stockout_mult: float = 1.0,
    holding_mult: float = 1.0,
) -> dict:
    """12 haftalik sirali envanter simulasyonu (devreden stok + haftalik ikmal)."""
    weeks = sorted(series["week"].unique())
    piv = series.pivot(index="week", columns="category_id", values="quantity").loc[weeks]
    test_indices = sorted(targets_df["target_idx"].unique())
    cat_ids = sorted(piv.columns.astype(int).tolist())

    cost_map = costs.set_index("category_id").to_dict("index")
    target_lookup = {(int(r.target_idx), int(r.category_id)): r.target_stock for r in targets_df.itertuples(index=False)}

    # Baslangic stogu: ilk test haftasi hedef stogu ile baslar (tum politikalar esit kosulda baslar)
    inventory = {cid: target_lookup[(test_indices[0], cid)] for cid in cat_ids}

    total_demand = 0.0
    total_sold = 0.0
    total_shortage = 0.0
    total_holding_cost = 0.0
    total_stockout_cost = 0.0
    total_ending_inv = 0.0
    stockout_weeks = 0
    total_cat_weeks = 0

    for step, t_idx in enumerate(test_indices):
        demands = piv.iloc[t_idx]
        for cid in cat_ids:
            if step > 0:
                desired = target_lookup[(t_idx, cid)]
                if inventory[cid] < desired:
                    inventory[cid] = desired

            start_inv = inventory[cid]
            d = float(demands[cid])
            sold = min(start_inv, d)
            shortage = max(0.0, d - start_inv)
            end_inv = start_inv - sold
            inventory[cid] = end_inv

            c_short = cost_map[cid]["unit_stockout_cost"] * stockout_mult
            c_hold = cost_map[cid]["unit_holding_cost"] * holding_mult

            total_demand += d
            total_sold += sold
            total_shortage += shortage
            total_stockout_cost += shortage * c_short
            total_holding_cost += end_inv * c_hold
            total_ending_inv += end_inv
            total_cat_weeks += 1
            if shortage > 0:
                stockout_weeks += 1

    total_cost = total_stockout_cost + total_holding_cost
    fill_rate = (total_sold / total_demand * 100.0) if total_demand > 0 else 100.0
    stockout_rate = (stockout_weeks / total_cat_weeks * 100.0) if total_cat_weeks > 0 else 0.0
    avg_ending_inv = total_ending_inv / total_cat_weeks

    return {
        "Politika": policy_label,
        "Toplam Maliyet (BRL)": round(total_cost, 2),
        "Stoksuz Kalma Maliyeti (BRL)": round(total_stockout_cost, 2),
        "Elde Tutma Maliyeti (BRL)": round(total_holding_cost, 2),
        "Karsilanan Talep / Fill Rate (%)": round(fill_rate, 2),
        "Stoksuz Hafta Orani (%)": round(stockout_rate, 2),
        "Karsilanamayan Talep (Adet)": int(round(total_shortage)),
        "Ort. Haftalik Kalan Stok (Adet)": round(avg_ending_inv, 2),
    }


def run_inventory_simulation() -> tuple[pd.DataFrame, pd.DataFrame]:
    series = pd.read_parquet(SERIES_PATH)
    series["week"] = pd.to_datetime(series["week"])
    preds = pd.read_parquet(PREDICTIONS_PATH)
    costs = load_category_costs(series)

    chronos_conf = compute_conformal_offsets(preds, "Chronos-2 (Zero-Shot)", alpha=0.90)
    lgb_conf = compute_conformal_offsets(preds, "LightGBM (Kantil)", alpha=0.90)

    policies = [
        ("Mevcut ERP Kurali (4H Ort.)", None, "erp_4w", None),
        ("Gecen Haftanin Aynisi (q50)", "Gecen Haftanin Aynisi", "q50", None),
        ("LightGBM - Nokta (q50)", "LightGBM (Kantil)", "q50", None),
        ("LightGBM - Ust Kantil (q90)", "LightGBM (Kantil)", "q90", None),
        ("LightGBM - Konformal (%90)", "LightGBM (Kantil)", "conformal", lgb_conf),
        ("Chronos-2 - Nokta (q50)", "Chronos-2 (Zero-Shot)", "q50", None),
        ("Chronos-2 - Ust Kantil (q90)", "Chronos-2 (Zero-Shot)", "q90", None),
        ("Chronos-2 - Konformal (%90)", "Chronos-2 (Zero-Shot)", "conformal", chronos_conf),
        ("Chronos-2 - Newsvendor Optimal", "Chronos-2 (Zero-Shot)", "newsvendor", None),
    ]

    results = []
    cached_targets = {}
    for label, model_name, ptype, conf in policies:
        tdf = _build_weekly_targets(series, preds, costs, model_name, ptype, conf)
        cached_targets[label] = (tdf, model_name, ptype, conf)
        results.append(simulate_policy(series, tdf, costs, label))

    summary_df = pd.DataFrame(results).sort_values("Toplam Maliyet (BRL)").reset_index(drop=True)
    summary_df.to_csv(POLICY_CSV_PATH, index=False)

    # Maliyet duyarlilik analizi (stoksuz kalma cezasi carpani: 0.5x, 1.0x, 2.0x, 3.0x)
    sens_rows = []
    for mult in [0.5, 1.0, 2.0, 3.0]:
        for label, model_name, ptype, conf in policies:
            tdf = _build_weekly_targets(series, preds, costs, model_name, ptype, conf, stockout_mult=mult)
            res = simulate_policy(series, tdf, costs, label, stockout_mult=mult)
            sens_rows.append(
                {
                    "Stoksuz Kalma Carpani": f"{mult:.1f}x",
                    "Politika": label,
                    "Toplam Maliyet (BRL)": res["Toplam Maliyet (BRL)"],
                    "Fill Rate (%)": res["Karsilanan Talep / Fill Rate (%)"],
                }
            )
    sens_df = pd.DataFrame(sens_rows)
    sens_df.to_csv(SENSITIVITY_CSV_PATH, index=False)
    return summary_df, sens_df


if __name__ == "__main__":
    summary, _ = run_inventory_simulation()
    print("=== PBI-43: ENVANTER POLITIKASI MALIYET KARSILASTIRMASI (SON 12 HAFTA) ===")
    print(summary.to_string(index=False))


def critical_quantile(holding_cost: float, shortage_cost: float) -> float:
    if holding_cost < 0 or shortage_cost <= 0:
        raise ValueError('Maliyetler gecersiz: holding_cost>=0 ve shortage_cost>0 olmali')
    return shortage_cost / (shortage_cost + holding_cost)
