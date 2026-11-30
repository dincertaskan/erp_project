import unittest
from experiments.forecast.inventory_sim import (
    compute_interval_coverage,
    conformal_calibrate_intervals,
    critical_quantile,
    simulate_order_up_to,
    validate_prices,
)


class TestInventorySimPBI43(unittest.TestCase):
    def test_critical_quantile_valid_and_invalid(self):
        q = critical_quantile(holding_cost=2.0, shortage_cost=8.0)
        self.assertAlmostEqual(q, 0.8)
        with self.assertRaises(ValueError):
            critical_quantile(holding_cost=-1.0, shortage_cost=5.0)
        with self.assertRaises(ValueError):
            critical_quantile(holding_cost=1.0, shortage_cost=0.0)

    def test_validate_prices_no_silent_100_fallback(self):
        with self.assertRaises(RuntimeError):
            validate_prices(None)
        with self.assertRaises(ValueError):
            validate_prices([])
        prices = validate_prices([50.0, 75.0])
        self.assertEqual(list(prices), [50.0, 75.0])

    def test_raw_vs_conformal_coverage_and_rl_sim(self):
        raw_cov = compute_interval_coverage([10, 12, 50, 11], [9, 10, 9, 10], [11, 13, 12, 12])
        self.assertAlmostEqual(raw_cov, 0.75)

        adj_lo, adj_hi, q_hat = conformal_calibrate_intervals(
            cal_actuals=[10, 11, 12, 10],
            cal_lower=[9, 10, 11, 9],
            cal_upper=[11, 12, 13, 11],
            test_lower=[9, 10, 11],
            test_upper=[11, 12, 13],
            alpha=0.10,
        )
        self.assertGreaterEqual(q_hat, 0.0)
        self.assertEqual(len(adj_lo), 3)
        self.assertEqual(len(adj_hi), 3)

        res = simulate_order_up_to(
            weekly_demand=[10, 12, 11, 9],
            forecast_per_period=[10, 10, 10, 10],
            prices=[40.0],
            review_period=1,
            lead_time=1,
            min_stock_baseline=15.0,
        )
        self.assertGreater(res.total_cost, 0.0)
        self.assertGreater(res.fill_rate, 0.0)


if __name__ == "__main__":
    unittest.main()
