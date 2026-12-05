import unittest
import numpy as np
import pandas as pd
from experiment import build_rolling_targets, enforce_quantile_order, evaluate_predictions, mae, pinball_loss, predict_baselines, smape

class TestForecastExperiment(unittest.TestCase):
    def test_metrics_values(self):
        y_true = np.array([10.0, 0.0, 20.0])
        y_pred = np.array([12.0, 0.0, 16.0])
        self.assertAlmostEqual(mae(y_true, y_pred), 2.0)
        self.assertAlmostEqual(smape(y_true, y_pred), ((2.0 / 11.0 + 0.0 + 4.0 / 18.0) / 3.0) * 100.0)
        self.assertAlmostEqual(pinball_loss(y_true, y_pred, 0.5), 1.0)

    def test_quantile_monotonicity_and_non_negative(self):
        q10, q50, q90 = enforce_quantile_order(np.array([-5.0, 15.0]), np.array([4.0, 10.0]), np.array([2.0, 12.0]))
        self.assertTrue(np.all(q10 >= 0.0) and np.all(q10 <= q50) and np.all(q50 <= q90))

    def test_temporal_split_no_leakage_and_baselines(self):
        weeks = pd.date_range("2020-01-06", periods=20, freq="W-MON")
        rows = [{"category_id": cid, "category_name": f"Kat {cid}", "week": w, "quantity": float(idx + cid), "requested_quantity": 0} for cid in [1, 2] for idx, w in enumerate(weeks)]
        df = pd.DataFrame(rows)
        targets = build_rolling_targets(df, start_idx=12, end_idx=19, split_name="test")
        self.assertTrue((targets["origin_idx"] < targets["target_idx"]).all())
        preds = predict_baselines(df, targets)
        self.assertTrue((preds["q10"] <= preds["q50"]).all() and (preds["q50"] <= preds["q90"]).all())
        self.assertEqual(len(evaluate_predictions(preds)), 2)

if __name__ == "__main__":
    unittest.main()
