import unittest
import pandas as pd
from experiments.forecast.inventory_sim import (
    compute_interval_coverage,
    conformal_calibrate_intervals,
    critical_quantile,
    evaluate_raw_vs_conformal_coverage,
    simulate_order_up_to,
    validate_prices,
)


class TestInventorySimPBI43Complete(unittest.TestCase):
    def test_critical_quantile(self):
        self.assertAlmostEqual(critical_quantile(2.0, 8.0), 0.8)
        with self.assertRaises(ValueError):
            critical_quantile(-0.5, 5.0)
        with self.assertRaises(ValueError):
            critical_quantile(2.0, 0.0)

    def test_strict_price_validation_never_100(self):
        with self.assertRaises(RuntimeError):
            validate_prices(None)
        with self.assertRaises(ValueError):
            validate_prices([])
        with self.assertRaises(ValueError):
            validate_prices([100.0, -5.0])
        res = simulate_order_up_to([10, 10], [10, 10], [25.0], review_period=1, lead_time=1)
        self.assertGreater(res.total_cost, 0.0)

    def test_raw_vs_conformal_coverage_report(self):
        df = pd.DataFrame(
            {
                "model": ["lgbm"] * 8,
                "split": ["cal", "cal", "cal", "cal", "test", "test", "test", "test"],
                "y_true": [10.0, 12.0, 11.0, 10.0, 10.0, 12.0, 20.0, 11.0],
                "q10": [9.0, 10.0, 9.5, 9.0, 9.0, 10.0, 9.0, 10.0],
                "q90": [11.0, 13.0, 12.5, 11.0, 11.0, 13.0, 12.0, 12.0],
            }
        )
        rep = evaluate_raw_vs_conformal_coverage(df)
        self.assertEqual(len(rep), 1)
        self.assertLess(rep.loc[0, "raw_coverage"], rep.loc[0, "conformal_coverage"])

    def test_rl_simulation_and_fixed_min_stock_baseline(self):
        r1 = simulate_order_up_to([10, 12, 9, 11], [10, 10, 10, 10], [30.0], review_period=1, lead_time=1)
        r2 = simulate_order_up_to(
            [10, 12, 9, 11], [10, 10, 10, 10], [30.0], review_period=1, lead_time=1, min_stock_baseline=12.0
        )
        self.assertNotEqual(r1.total_cost, r2.total_cost)
        self.assertGreater(r1.fill_rate, 0.0)
        self.assertGreater(r2.fill_rate, 0.0)


if __name__ == "__main__":
    unittest.main()
