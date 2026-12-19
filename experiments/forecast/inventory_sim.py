"""PBI-43 ve PBI-44: tahmin aralıklarının kapsamı, kritik kantil ve envanter politikası simülasyonu.

Girdiler `build_series.py` (series.parquet), `experiment.py` (predictions.parquet) ve bu betiğin
`--build-costs` adımıyla (category_costs.parquet) üretilir.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

from build_series import _query

FORECAST_DIR = Path(__file__).resolve().parent
SERIES_PATH = FORECAST_DIR / "series.parquet"
PREDICTIONS_PATH = FORECAST_DIR / "predictions.parquet"
COSTS_PATH = FORECAST_DIR / "category_costs.parquet"
RESULTS_DIR = FORECAST_DIR.parent / "results"
COVERAGE_CSV = RESULTS_DIR / "deney4-kapsam.csv"
POLICY_CSV = RESULTS_DIR / "deney4-politika.csv"
SENSITIVITY_CSV = RESULTS_DIR / "deney4-duyarlilik.csv"

REVIEW_PERIOD = 1
LEAD_TIMES = (1, 2)
# Haftalık elde tutma maliyeti: birim alış maliyetinin %2'si (depolama, sermaye, eskime).
WEEKLY_HOLDING_RATE = 0.02
# Stoksuz kalma maliyeti = kaybedilen kâr marjı (satış - alış) x çarpan. Duyarlılık için farklı çarpanlar denenir.
STOCKOUT_MULTIPLIERS = (0.5, 1.0, 2.0, 4.0)
# Sabit min_stock kuralı: test öncesi son 26 haftanın ortalama talebi; envanter pozisyonu 2 haftalık
# talebin altına düşünce 4 haftalık talebe tamamlanır.
BASELINE_WINDOW = 26
BASELINE_REORDER_WEEKS = 2
BASELINE_ORDER_UP_TO_WEEKS = 4
BASELINE_NAME = "Sabit min_stock kuralı"
LEAD_TIME_BASELINE_NAME = "Tedarik süresine uyarlanmış sabit kural"

_NORMAL = NormalDist()
_Z90 = _NORMAL.inv_cdf(0.9)

COSTS_SQL = """
SELECT
    c.id AS category_id,
    c.name AS category_name,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY p.sale_price) AS sale_price,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY p.cost_price) AS cost_price,
    COUNT(*) AS product_count
FROM products p
JOIN categories c ON c.id = p.category_id
WHERE p.sale_price > 0 AND p.cost_price > 0
GROUP BY c.id, c.name
ORDER BY c.id
"""


# --- PBI-43: kritik kantil ---------------------------------------------------------------------

def critical_quantile(holding_cost: float, shortage_cost: float) -> float:
    """Kritik kantil q* = c_u / (c_u + c_o).

    c_o: elde kalan bir birimin bir dönemlik maliyeti (holding_cost),
    c_u: karşılanamayan bir birimin maliyeti (shortage_cost).
    """
    if not (math.isfinite(holding_cost) and math.isfinite(shortage_cost)):
        raise ValueError("Maliyetler sonlu sayı olmalıdır.")
    if holding_cost < 0 or shortage_cost <= 0:
        raise ValueError("Geçersiz maliyet: holding_cost >= 0 ve shortage_cost > 0 olmalıdır.")
    return float(shortage_cost) / float(shortage_cost + holding_cost)


def quantile_at(q10, q50, q90, p: float) -> np.ndarray:
    """q10/q50/q90 tahminlerinden p kantilini yaklaşık hesaplar.

    Kantiller normal dağılımın z ölçeğinde parça parça doğrusal kabul edilir: p >= 0,5 için q50-q90,
    p < 0,5 için q10-q50 aralığının eğimi kullanılır. p = 0,1 / 0,5 / 0,9 tam olarak q10 / q50 / q90'ı verir;
    p > 0,9 için aynı eğimle dışa uzatılır (üst yarı normal dağılım varsayımı). Sonuç negatif olamaz.
    """
    if not 0.0 < p < 1.0:
        raise ValueError("p (0, 1) aralığında olmalıdır.")
    q10 = np.asarray(q10, dtype=float)
    q50 = np.asarray(q50, dtype=float)
    q90 = np.asarray(q90, dtype=float)
    z = _NORMAL.inv_cdf(p)
    spread = (q90 - q50) if z >= 0 else (q50 - q10)
    return np.maximum(0.0, q50 + spread * z / _Z90)


# --- PBI-43: aralık kapsamı ve conformal kalibrasyon --------------------------------------------

def compute_interval_coverage(actuals, lower, upper) -> float:
    """Gerçek değerin [lower, upper] aralığına düştüğü gözlem oranı."""
    y = np.asarray(actuals, dtype=float)
    lo = np.asarray(lower, dtype=float)
    hi = np.asarray(upper, dtype=float)
    if not (y.shape == lo.shape == hi.shape) or y.size == 0:
        raise ValueError("Gerçek ve aralık dizileri aynı, boş olmayan boyutta olmalıdır.")
    if np.any(lo > hi):
        raise ValueError("Alt sınır üst sınırdan büyük olamaz.")
    return float(np.mean((y >= lo) & (y <= hi)))


def conformal_offset(cal_actuals, cal_lower, cal_upper, alpha: float) -> float:
    """Split-conformal (CQR) düzeltmesi: aralık her iki yönde bu kadar genişletilince hedef kapsam 1 - alpha olur.

    Uyumsuzluk skoru max(lower - y, y - upper); skorların ceil((n + 1)(1 - alpha)) / n kantili alınır.
    Değer negatifse aralık daraltılır.
    """
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha (0, 1) aralığında olmalıdır.")
    y = np.asarray(cal_actuals, dtype=float)
    lo = np.asarray(cal_lower, dtype=float)
    hi = np.asarray(cal_upper, dtype=float)
    if not (y.shape == lo.shape == hi.shape) or y.size == 0:
        raise ValueError("Kalibrasyon dizileri aynı, boş olmayan boyutta olmalıdır.")
    scores = np.maximum(lo - y, y - hi)
    n = scores.size
    level = min(1.0, math.ceil((n + 1) * (1.0 - alpha)) / n)
    return float(np.quantile(scores, level, method="higher"))


def coverage_table(preds: pd.DataFrame) -> pd.DataFrame:
    """Model ve ufuk bazında test kapsamı: ham %80 (q10-q90) aralık ve conformal kalibre %80 / %90 aralıklar.

    Düzeltme her model ve ufuk için kalibrasyon dönemindeki tahminlerden (split == "calibration") hesaplanır,
    test dönemine uygulanır; test verisi kalibrasyonda kullanılmaz. "Tümü" satırı ufukların birleşimidir.
    """
    required = {"model", "split", "horizon", "y_true", "q10", "q90"}
    missing = required - set(preds.columns)
    if missing:
        raise ValueError(f"Tahmin tablosunda eksik sütunlar: {sorted(missing)}")

    adjusted = []
    for (model, horizon), grp in preds.groupby(["model", "horizon"], sort=True):
        cal = grp[grp["split"] == "calibration"]
        test = grp[grp["split"] == "test"]
        if cal.empty or test.empty:
            raise ValueError(f"{model} / ufuk {horizon}: kalibrasyon ya da test tahmini yok.")
        test = test[["model", "horizon", "y_true", "q10", "q90"]].copy()
        for alpha, label in ((0.2, "80"), (0.1, "90")):
            offset = conformal_offset(cal["y_true"], cal["q10"], cal["q90"], alpha)
            test[f"q_hat_{label}"] = offset
            test[f"lo_{label}"] = np.maximum(0.0, test["q10"] - offset)
            test[f"hi_{label}"] = np.maximum(test[f"lo_{label}"], test["q90"] + offset)
        adjusted.append(test)
    test_all = pd.concat(adjusted, ignore_index=True)

    def summarize(model, horizon, g):
        return {
            "model": model,
            "ufuk": horizon,
            "gozlem": len(g),
            "ham_kapsam_80": compute_interval_coverage(g["y_true"], g["q10"], g["q90"]),
            "ham_genislik_80": float((g["q90"] - g["q10"]).mean()),
            "conformal_kapsam_80": compute_interval_coverage(g["y_true"], g["lo_80"], g["hi_80"]),
            "conformal_kapsam_90": compute_interval_coverage(g["y_true"], g["lo_90"], g["hi_90"]),
            "conformal_genislik_90": float((g["hi_90"] - g["lo_90"]).mean()),
            "q_hat_80": float(g["q_hat_80"].mean()) if horizon != "Tümü" else np.nan,
            "q_hat_90": float(g["q_hat_90"].mean()) if horizon != "Tümü" else np.nan,
        }

    rows = []
    for model, g_model in test_all.groupby("model", sort=False):
        rows.append(summarize(model, "Tümü", g_model))
        for horizon, g in g_model.groupby("horizon", sort=True):
            rows.append(summarize(model, str(horizon), g))
    return pd.DataFrame(rows).round(4)


# --- Kategori maliyetleri ----------------------------------------------------------------------

def build_category_costs(database: str | None = None, output: Path = COSTS_PATH) -> pd.DataFrame:
    """Kategori başına medyan satış ve alış fiyatını `products` tablosundan okur ve kaydeder."""
    costs = _query(COSTS_SQL, database)
    if costs.empty:
        raise RuntimeError("products tablosunda fiyatı olan ürün bulunamadı.")
    costs.to_parquet(output, index=False)
    return costs


def load_category_costs(category_ids, path: Path = COSTS_PATH,
                        holding_rate: float = WEEKLY_HOLDING_RATE) -> pd.DataFrame:
    """Maliyet tablosunu okur, birim elde tutma ve stoksuz kalma maliyetini ekler.

    Dosya yoksa, bir kategorinin fiyatı eksikse ya da marjı pozitif değilse hata verir; varsayılan fiyat kullanılmaz.
    """
    if not Path(path).exists():
        raise FileNotFoundError(
            f"Maliyet dosyası yok: {path}. Önce `python experiments/forecast/inventory_sim.py "
            "--build-costs --database <ad>` çalıştırılmalıdır."
        )
    costs = pd.read_parquet(path).set_index("category_id")
    missing = sorted(set(int(c) for c in category_ids) - set(costs.index.astype(int)))
    if missing:
        raise ValueError(f"Maliyeti olmayan kategoriler: {missing}")
    costs = costs.loc[sorted(set(int(c) for c in category_ids))].copy()
    sale = costs["sale_price"].astype(float)
    cost = costs["cost_price"].astype(float)
    if not (np.isfinite(sale).all() and np.isfinite(cost).all()) or (cost <= 0).any() or (sale <= cost).any():
        raise ValueError("Kategori fiyatları geçersiz: alış > 0 ve satış > alış olmalıdır.")
    costs["unit_holding_cost"] = cost * holding_rate
    costs["unit_stockout_cost"] = sale - cost
    return costs


# --- PBI-44: envanter simülasyonu ---------------------------------------------------------------

def simulate_inventory(demand, reorder_levels, order_up_to_levels, lead_time: int,
                       initial_on_hand: float) -> pd.DataFrame:
    """Tek kategori için haftalık periyodik gözden geçirme (R = 1), kayıp satış.

    Karar k, hafta k başlamadan önce (hafta k - 1'in sonunda) verilir: envanter pozisyonu
    (eldeki + yoldaki) reorder_levels[k]'nın altındaysa order_up_to_levels[k]'ya tamamlanır.
    Sipariş, hafta k + lead_time başında gelir. NaN seviye o hafta karar verilmediği anlamına gelir.
    Her hafta: gelen sipariş eklenir, talep eldeki stoktan karşılanır, karşılanamayan kısım kaybedilir.
    """
    demand = np.asarray(demand, dtype=float)
    reorder_levels = np.asarray(reorder_levels, dtype=float)
    order_up_to_levels = np.asarray(order_up_to_levels, dtype=float)
    if lead_time < 0:
        raise ValueError("lead_time >= 0 olmalıdır.")
    if not (demand.shape == reorder_levels.shape == order_up_to_levels.shape):
        raise ValueError("Talep ve seviye dizileri aynı uzunlukta olmalıdır.")

    weeks = demand.size
    arrivals = np.zeros(weeks + lead_time + 1)
    on_hand = float(initial_on_hand)
    rows = []
    for k in range(weeks):
        order = 0.0
        if not np.isnan(order_up_to_levels[k]):
            position = on_hand + arrivals[k:].sum()
            if position < reorder_levels[k]:
                order = max(0.0, order_up_to_levels[k] - position)
                arrivals[k + lead_time] += order
        received = arrivals[k]
        on_hand += received
        sold = min(on_hand, demand[k])
        lost = demand[k] - sold
        on_hand -= sold
        rows.append({
            "week": k, "order": order, "received": received, "demand": demand[k],
            "sold": sold, "lost": lost, "ending_on_hand": on_hand,
        })
    return pd.DataFrame(rows)


def _forecast_levels(model_preds: pd.DataFrame, category_id: int, decision_origins, lead_time: int,
                     fractile: float) -> np.ndarray:
    """Her karar anı için koruma dönemi (R + L hafta) talebinin kritik kantili, yukarı yuvarlanmış.

    Ufuk kantilleri toplanır (q10, q50, q90 ayrı ayrı); bu, haftalar arası hataların tam bağımlı olduğunu
    varsayar ve aralığı geniş tutar. Ardından toplam kantillerden `quantile_at` ile kritik kantile geçilir.
    """
    protection = REVIEW_PERIOD + lead_time
    cat = model_preds[(model_preds["category_id"] == category_id) & (model_preds["horizon"] <= protection)]
    sums = cat.groupby("origin_idx")[["q10", "q50", "q90"]].sum()
    counts = cat.groupby("origin_idx").size()
    levels = np.full(len(decision_origins), np.nan)
    for i, origin in enumerate(decision_origins):
        if origin is None:
            continue
        if counts.get(origin, 0) != protection:
            raise ValueError(f"Kategori {category_id}, başlangıç {origin}: {protection} ufuk tahmini yok.")
        row = sums.loc[origin]
        levels[i] = math.ceil(float(quantile_at(row["q10"], row["q50"], row["q90"], fractile)))
    return levels


def simulation_window(test_start_idx: int, last_origin_idx: int, lead_times=LEAD_TIMES) -> tuple[int, int]:
    """Bütün teslim süreleri için politikaların kontrol ettiği ortak hafta aralığı (dahil).

    Başlangıç: ilk siparişin en geç geldiği hafta. Bitiş: son tahmin başlangıcından verilen siparişin
    en erken kapsadığı son hafta (başlangıç + R + min L).
    """
    start = test_start_idx + max(lead_times)
    end = last_origin_idx + REVIEW_PERIOD + min(lead_times)
    if end < start:
        raise ValueError("Simülasyon penceresi boş.")
    return start, end


def run_simulation(series: pd.DataFrame, preds: pd.DataFrame, costs: pd.DataFrame,
                   lead_times=LEAD_TIMES, stockout_multiplier: float = 1.0) -> pd.DataFrame:
    """Her politika, teslim süresi ve kategori için test haftalarında simülasyon; kategori-hafta satırları döner.

    Politikalar: her modelin tahminiyle kritik kantilde hedef stok (order-up-to) ve sabit min_stock kuralı.
    Bütün politikalar aynı talebi, aynı maliyetleri ve aynı başlangıç stokunu kullanır.
    """
    weeks = sorted(pd.to_datetime(series["week"]).unique())
    piv = series.assign(week=pd.to_datetime(series["week"])).pivot(
        index="week", columns="category_id", values="quantity").loc[weeks]
    test = preds[preds["split"] == "test"]
    test_start = int(test["target_idx"].min())
    last_origin = int(test["origin_idx"].max())
    window_start, window_end = simulation_window(test_start, last_origin, lead_times)
    sim_weeks = list(range(test_start, window_end + 1))

    history = piv.iloc[test_start - BASELINE_WINDOW:test_start]
    avg_demand = history.mean(axis=0)
    rows = []
    for lead_time in lead_times:
        # Karar k, hafta sim_weeks[k] öncesinde, yani başlangıç sim_weeks[k] - 1'de verilir.
        # Siparişi pencere bitişinden sonra gelecek kararlar alınmaz.
        decision_origins = [
            (w - 1) if w + lead_time <= window_end else None for w in sim_weeks
        ]
        decided = np.array([o is not None for o in decision_origins])
        for category_id in piv.columns:
            demand = piv[category_id].iloc[sim_weeks].to_numpy(dtype=float)
            avg = float(avg_demand[category_id])
            initial = math.ceil((REVIEW_PERIOD + lead_time) * avg)
            unit_holding = float(costs.loc[category_id, "unit_holding_cost"])
            unit_stockout = float(costs.loc[category_id, "unit_stockout_cost"]) * stockout_multiplier
            fractile = critical_quantile(unit_holding, unit_stockout)

            policies = {}
            for model, model_preds in test.groupby("model", sort=False):
                levels = _forecast_levels(model_preds, category_id, decision_origins, lead_time, fractile)
                policies[model] = (levels, levels)
            base_s = np.where(decided, math.ceil(BASELINE_REORDER_WEEKS * avg), np.nan)
            base_S = np.where(decided, math.ceil(BASELINE_ORDER_UP_TO_WEEKS * avg), np.nan)
            policies[BASELINE_NAME] = (base_s, base_S)

            adaptive_s = np.where(
                decided,
                math.ceil((REVIEW_PERIOD + lead_time) * avg),
                np.nan,
            )
            policies[LEAD_TIME_BASELINE_NAME] = (
                adaptive_s, np.maximum(base_S, adaptive_s)
            )


            for policy, (reorder, order_up_to) in policies.items():
                sim = simulate_inventory(demand, reorder, order_up_to, lead_time, initial)
                sim["week_idx"] = sim_weeks
                sim = sim[sim["week_idx"] >= window_start].copy()
                sim["policy"] = policy
                sim["lead_time"] = lead_time
                sim["category_id"] = int(category_id)
                sim["holding_cost"] = sim["ending_on_hand"] * unit_holding
                sim["stockout_cost"] = sim["lost"] * unit_stockout
                rows.append(sim)
    return pd.concat(rows, ignore_index=True)


def summarize_simulation(detail: pd.DataFrame) -> pd.DataFrame:
    """Politika ve teslim süresi bazında toplam maliyet, stoksuz kalınan kategori-hafta, ortalama stok, fill rate."""
    grouped = detail.groupby(["lead_time", "policy"], sort=False)
    summary = grouped.agg(
        elde_tutma_maliyeti=("holding_cost", "sum"),
        stoksuz_kalma_maliyeti=("stockout_cost", "sum"),
        stoksuz_kategori_hafta=("lost", lambda s: int((s > 0).sum())),
        kategori_hafta=("lost", "size"),
        ortalama_stok=("ending_on_hand", "mean"),
        talep=("demand", "sum"),
        satis=("sold", "sum"),
        kayip_satis=("lost", "sum"),
    ).reset_index()
    summary.insert(2, "toplam_maliyet", summary["elde_tutma_maliyeti"] + summary["stoksuz_kalma_maliyeti"])
    summary["fill_rate"] = np.where(summary["talep"] > 0, summary["satis"] / summary["talep"], 1.0)
    summary = summary.sort_values(["lead_time", "toplam_maliyet"]).reset_index(drop=True)
    return summary.round(4)


# --- Uçtan uca çalıştırma -----------------------------------------------------------------------

def load_inputs(series_path: Path = SERIES_PATH, predictions_path: Path = PREDICTIONS_PATH,
                costs_path: Path = COSTS_PATH) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    for path, step in ((series_path, "build_series.py"), (predictions_path, "experiment.py")):
        if not Path(path).exists():
            raise FileNotFoundError(f"{path} yok; önce {step} çalıştırılmalıdır.")
    series = pd.read_parquet(series_path)
    preds = pd.read_parquet(predictions_path)
    costs = load_category_costs(series["category_id"].unique(), costs_path)
    return series, preds, costs


def run_all(write: bool = True) -> dict[str, pd.DataFrame]:
    series, preds, costs = load_inputs()
    coverage = coverage_table(preds)
    detail = run_simulation(series, preds, costs)
    policy = summarize_simulation(detail)

    sensitivity_rows = []
    for multiplier in STOCKOUT_MULTIPLIERS:
        summary = summarize_simulation(run_simulation(series, preds, costs, stockout_multiplier=multiplier))
        summary.insert(0, "stoksuz_kalma_carpani", multiplier)
        sensitivity_rows.append(summary[["stoksuz_kalma_carpani", "lead_time", "policy", "toplam_maliyet",
                                         "stoksuz_kategori_hafta", "ortalama_stok", "fill_rate"]])
    sensitivity = pd.concat(sensitivity_rows, ignore_index=True)

    if write:
        RESULTS_DIR.mkdir(exist_ok=True)
        coverage.to_csv(COVERAGE_CSV, index=False)
        policy.to_csv(POLICY_CSV, index=False)
        sensitivity.to_csv(SENSITIVITY_CSV, index=False)
    return {"costs": costs, "coverage": coverage, "policy": policy, "sensitivity": sensitivity, "detail": detail}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-costs", action="store_true",
                        help="category_costs.parquet dosyasını products tablosundan yeniden üret")
    parser.add_argument("--database", help="Veritabanı adı (varsayılan: db servisinin POSTGRES_DB değeri)")
    args = parser.parse_args()

    if args.build_costs:
        costs = build_category_costs(args.database)
        print(f"Kategori maliyetleri: {len(costs)} kategori -> {COSTS_PATH}")

    results = run_all()
    pd.set_option("display.width", 200)
    print(results["coverage"][results["coverage"]["ufuk"] == "Tümü"].to_string(index=False))
    print()
    print(results["policy"].to_string(index=False))


if __name__ == "__main__":
    main()
