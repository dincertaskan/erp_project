import unittest
import pandas as pd
from inventory_sim import compute_conformal_offsets, simulate_policy

class TestInventorySim(unittest.TestCase):
    def test_inventory_conservation_and_costs(self):
        weeks = pd.date_range("2020-01-06", periods=3, freq="W-MON")
        series = pd.DataFrame([
            {"category_id": 1, "category_name": "Test", "week": weeks[0], "quantity": 4, "requested_quantity": 0},
            {"category_id": 1, "category_name": "Test", "week": weeks[1], "quantity": 8, "requested_quantity": 0},
            {"category_id": 1, "category_name": "Test", "week": weeks[2], "quantity": 2, "requested_quantity": 0},
        ])
        targets = pd.DataFrame([
            {"target_idx": 0, "category_id": 1, "target_stock": 6.0},
            {"target_idx": 1, "category_id": 1, "target_stock": 6.0},
            {"target_idx": 2, "category_id": 1, "target_stock": 6.0},
        ])
        costs = pd.DataFrame([{"category_id": 1, "sale_price": 100.0, "cost_price": 60.0, "unit_stockout_cost": 40.0, "unit_holding_cost": 1.2}])
        res = simulate_policy(series, targets, costs, "Test Politika")
        # Hafta 0: 6-4=2 kalan | Hafta 1: max(2,6)=6, 6-8 -> 2 eksik, 0 kalan | Hafta 2: max(0,6)=6, 6-2=4 kalan
        self.assertEqual(res["Karsilanamayan Talep (Adet)"], 2)
        self.assertAlmostEqual(res["Stoksuz Kalma Maliyeti (BRL)"], 80.0)
        self.assertAlmostEqual(res["Elde Tutma Maliyeti (BRL)"], (2 + 0 + 4) * 1.2)

    def test_conformal_offsets_non_negative(self):
        preds = pd.DataFrame([
            {"split": "calibration", "model": "M", "category_id": 1, "origin_idx": 10, "y_true": 15.0, "q50": 10.0},
            {"split": "calibration", "model": "M", "category_id": 1, "origin_idx": 11, "y_true": 8.0, "q50": 10.0},
        ])
        offsets = compute_conformal_offsets(preds, "M", alpha=0.90)
        self.assertIn(1, offsets)
        self.assertGreaterEqual(offsets[1], 5.0)

if __name__ == "__main__":
    unittest.main()
