import unittest

import pandas as pd

from build_series import build_series, largest_gap_weeks


class BuildSeriesTest(unittest.TestCase):

    def setUp(self):
        self.sales = pd.DataFrame({
            "category_id": [1, 1, 2],
            "category_name": ["Elektronik", "Elektronik", "Mobilya"],
            "week": ["2026-01-05", "2026-01-19", "2026-01-12"],
            "quantity": [10, 20, 5],
        })

    def test_missing_weeks_are_zero(self):
        result = build_series(self.sales)
        electronic = result[result["category_id"] == 1]

        self.assertEqual(
            electronic["quantity"].tolist(),
            [10, 0, 20],
        )

    def test_total_quantity_is_preserved(self):
        result = build_series(self.sales)

        self.assertEqual(result["quantity"].sum(), 35)

    def test_all_categories_have_equal_weeks(self):
        result = build_series(self.sales)

        self.assertEqual(len(result), 6)
        self.assertEqual(result["category_id"].nunique(), 2)
        self.assertEqual(result["week"].nunique(), 3)

    def test_no_duplicate_category_week(self):
        result = build_series(self.sales)

        self.assertFalse(
            result.duplicated(["category_id", "week"]).any()
        )

    def test_largest_gap_counts_weeks_without_any_sale(self):
        sales = pd.DataFrame({
            "category_id": [1, 2],
            "category_name": ["Elektronik", "Mobilya"],
            "week": ["2026-01-05", "2026-02-09"],
            "quantity": [3, 4],
        })

        self.assertEqual(largest_gap_weeks(build_series(sales)), 4)
        self.assertEqual(largest_gap_weeks(build_series(self.sales)), 0)

    def test_empty_data_raises_error(self):
        with self.assertRaises(ValueError):
            build_series(pd.DataFrame())


if __name__ == "__main__":
    unittest.main()
