import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from inventory_sim import (
    BASELINE_NAME,
    LEAD_TIME_BASELINE_NAME,
    compute_interval_coverage,
    conformal_offset,
    coverage_table,
    critical_quantile,
    load_category_costs,
    quantile_at,
    run_simulation,
    simulate_inventory,
    simulation_window,
    summarize_simulation,
)


class CriticalQuantileTest(unittest.TestCase):

    def test_ratio_of_shortage_to_total_cost(self):
        self.assertAlmostEqual(critical_quantile(2.0, 8.0), 0.8)
        self.assertAlmostEqual(critical_quantile(1.0, 1.0), 0.5)

    def test_zero_holding_cost_gives_one(self):
        self.assertEqual(critical_quantile(0.0, 5.0), 1.0)

    def test_invalid_costs_raise_error(self):
        for holding, shortage in [(-0.5, 5.0), (2.0, 0.0), (2.0, -1.0), (float("nan"), 1.0), (1.0, float("inf"))]:
            with self.assertRaises(ValueError):
                critical_quantile(holding, shortage)


class QuantileAtTest(unittest.TestCase):

    def test_known_levels_are_returned(self):
        q10, q50, q90 = np.array([2.0]), np.array([5.0]), np.array([11.0])
        self.assertAlmostEqual(quantile_at(q10, q50, q90, 0.1)[0], 2.0)
        self.assertAlmostEqual(quantile_at(q10, q50, q90, 0.5)[0], 5.0)
        self.assertAlmostEqual(quantile_at(q10, q50, q90, 0.9)[0], 11.0)

    def test_monotone_and_extrapolated_above_q90(self):
        values = [quantile_at(2.0, 5.0, 11.0, p) for p in (0.05, 0.3, 0.5, 0.7, 0.95, 0.99)]
        self.assertTrue(all(a <= b for a, b in zip(values, values[1:])))
        self.assertGreater(quantile_at(2.0, 5.0, 11.0, 0.97), 11.0)

    def test_never_negative(self):
        self.assertEqual(quantile_at(0.0, 1.0, 3.0, 0.01), 0.0)

    def test_invalid_level_raises_error(self):
        with self.assertRaises(ValueError):
            quantile_at(1.0, 2.0, 3.0, 1.0)


class CoverageTest(unittest.TestCase):

    def test_interval_coverage(self):
        self.assertAlmostEqual(compute_interval_coverage([1, 5, 10, 3], [0, 0, 0, 4], [2, 6, 8, 5]), 0.5)
        with self.assertRaises(ValueError):
            compute_interval_coverage([1], [2], [1])

    def test_conformal_offset_reaches_target_on_calibration(self):
        rng = np.random.default_rng(0)
        y = rng.normal(size=999)
        offset = conformal_offset(y, np.full(999, -0.5), np.full(999, 0.5), alpha=0.1)
        self.assertGreaterEqual(compute_interval_coverage(y, -0.5 - np.full(999, offset), 0.5 + np.full(999, offset)), 0.9)

    def test_conformal_offset_is_negative_for_too_wide_intervals(self):
        y = np.linspace(-1, 1, 99)
        self.assertLess(conformal_offset(y, np.full(99, -10.0), np.full(99, 10.0), alpha=0.1), 0)

    def test_coverage_table_uses_calibration_only(self):
        rows = []
        for split, y in (("calibration", [10, 20, 30, 40]), ("test", [10, 20, 30, 40])):
            for i, value in enumerate(y):
                rows.append({"model": "M", "split": split, "horizon": 1, "y_true": float(value),
                             "q10": 18.0, "q90": 22.0})
        table = coverage_table(pd.DataFrame(rows))
        overall = table[table["ufuk"] == "Tümü"].iloc[0]
        self.assertAlmostEqual(overall["ham_kapsam_80"], 0.25)
        self.assertGreater(overall["conformal_kapsam_90"], overall["ham_kapsam_80"])
        self.assertEqual(overall["gozlem"], 4)


class SimulateInventoryTest(unittest.TestCase):

    def test_inventory_is_conserved(self):
        demand = [5, 8, 0, 12, 7, 3]
        levels = [10, 10, 12, 12, 9, 9]
        sim = simulate_inventory(demand, levels, levels, lead_time=1, initial_on_hand=6)
        self.assertTrue(np.allclose(sim["sold"] + sim["lost"], sim["demand"]))
        self.assertAlmostEqual(6 + sim["received"].sum() - sim["sold"].sum(), sim["ending_on_hand"].iloc[-1])
        self.assertTrue((sim["ending_on_hand"] >= 0).all())

    def test_order_arrives_after_lead_time(self):
        nan = np.nan
        for lead_time in (0, 1, 2):
            sim = simulate_inventory([0, 0, 0, 0], [10, nan, nan, nan], [10, nan, nan, nan], lead_time, 0)
            self.assertEqual(sim["order"].tolist(), [10, 0, 0, 0])
            expected = [0.0] * 4
            expected[lead_time] = 10.0
            self.assertEqual(sim["received"].tolist(), expected)

    def test_lost_sales_are_not_backordered(self):
        sim = simulate_inventory([10, 0], [np.nan, np.nan], [np.nan, np.nan], lead_time=1, initial_on_hand=4)
        self.assertEqual(sim["lost"].tolist(), [6, 0])
        self.assertEqual(sim["ending_on_hand"].tolist(), [0, 0])

    def test_inventory_position_counts_pipeline(self):
        sim = simulate_inventory([0, 0, 0], [10, 10, 10], [10, 10, 10], lead_time=2, initial_on_hand=0)
        self.assertEqual(sim["order"].tolist(), [10, 0, 0])

    def test_reorder_point_below_order_up_to(self):
        sim = simulate_inventory([3, 3, 3], [5, 5, 5], [12, 12, 12], lead_time=0, initial_on_hand=7)
        self.assertEqual(sim["order"].tolist(), [0, 8, 0])


class RunSimulationTest(unittest.TestCase):

    def setUp(self):
        weeks = pd.date_range("2020-01-06", periods=40, freq="W-MON")
        self.series = pd.DataFrame([
            {"category_id": cid, "category_name": f"K{cid}", "week": w, "quantity": 10 * cid}
            for cid in (1, 2) for w in weeks
        ])
        rows = []
        for origin in range(31, 36):
            for h in range(1, 5):
                for cid in (1, 2):
                    rows.append({"split": "test", "model": "Mükemmel", "category_id": cid, "origin_idx": origin,
                                 "horizon": h, "target_idx": origin + h, "y_true": 10.0 * cid,
                                 "q10": 10.0 * cid, "q50": 10.0 * cid, "q90": 10.0 * cid})
        self.preds = pd.DataFrame(rows)
        self.costs = pd.DataFrame({"unit_holding_cost": [1.0, 2.0], "unit_stockout_cost": [10.0, 20.0]},
                                  index=pd.Index([1, 2], name="category_id"))

    def test_window_is_common_to_lead_times(self):
        self.assertEqual(simulation_window(32, 35, (1, 2)), (34, 37))

    def test_costs_are_accounted_per_unit(self):
        detail = run_simulation(self.series, self.preds, self.costs)
        unit_holding = detail["category_id"].map({1: 1.0, 2: 2.0})
        self.assertTrue(np.allclose(detail["holding_cost"], detail["ending_on_hand"] * unit_holding))
        unit_stockout = detail["category_id"].map({1: 10.0, 2: 20.0})
        self.assertTrue(np.allclose(detail["stockout_cost"], detail["lost"] * unit_stockout))
        summary = summarize_simulation(detail)
        self.assertTrue(np.allclose(summary["toplam_maliyet"],
                                    summary["elde_tutma_maliyeti"] + summary["stoksuz_kalma_maliyeti"]))

    def test_perfect_forecast_never_stocks_out(self):
        summary = summarize_simulation(run_simulation(self.series, self.preds, self.costs))
        perfect = summary[summary["policy"] == "Mükemmel"]
        self.assertEqual(len(perfect), 2)
        self.assertTrue((perfect["fill_rate"] == 1.0).all())
        self.assertIn(BASELINE_NAME, set(summary["policy"]))

    def test_adaptive_policy_supports_both_lead_times(self):
        detail = run_simulation(self.series, self.preds, self.costs)
        adaptive = detail[detail["policy"] == LEAD_TIME_BASELINE_NAME]
        self.assertEqual(set(adaptive["lead_time"]), {1, 2})

    def test_adaptive_matches_fixed_at_lead_time_one(self):
        detail = run_simulation(self.series, self.preds, self.costs)
        group = detail[detail["lead_time"] == 1]
        fixed = group[group["policy"] == BASELINE_NAME]
        adaptive = group[group["policy"] == LEAD_TIME_BASELINE_NAME]

        pd.testing.assert_frame_equal(
            fixed.drop(columns="policy").reset_index(drop=True),
            adaptive.drop(columns="policy").reset_index(drop=True),
        )

    def test_adaptive_reduces_lost_sales_at_lead_time_two(self):
        detail = run_simulation(self.series, self.preds, self.costs)
        group = detail[detail["lead_time"] == 2]
        fixed = group[group["policy"] == BASELINE_NAME]
        adaptive = group[group["policy"] == LEAD_TIME_BASELINE_NAME]
        self.assertLess(adaptive["lost"].sum(), fixed["lost"].sum())

    def test_policies_see_the_same_demand(self):
        summary = summarize_simulation(run_simulation(self.series, self.preds, self.costs))
        for _, group in summary.groupby("lead_time"):
            self.assertEqual(group["talep"].nunique(), 1)


class CategoryCostsTest(unittest.TestCase):

    def test_missing_file_raises_error(self):
        with self.assertRaises(FileNotFoundError):
            load_category_costs([1], Path(tempfile.gettempdir()) / "yok_category_costs.parquet")

    def test_missing_category_and_bad_margin_raise_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "costs.parquet"
            pd.DataFrame({"category_id": [1, 2], "category_name": ["A", "B"],
                          "sale_price": [100.0, 50.0], "cost_price": [60.0, 60.0]}).to_parquet(path)
            with self.assertRaises(ValueError):
                load_category_costs([1, 3], path)
            with self.assertRaises(ValueError):
                load_category_costs([1, 2], path)
            costs = load_category_costs([1], path, holding_rate=0.02)
            self.assertAlmostEqual(costs.loc[1, "unit_holding_cost"], 1.2)
            self.assertAlmostEqual(costs.loc[1, "unit_stockout_cost"], 40.0)


if __name__ == "__main__":
    unittest.main()
