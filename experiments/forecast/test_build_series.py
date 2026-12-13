import unittest

import pandas as pd

from build_series import add_demand, build_series, data_end, drop_incomplete_weeks, largest_gap_weeks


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

    def test_demand_is_added_as_separate_column(self):
        demand = pd.DataFrame({
            "category_id": [1, 2, 3],
            "week": ["2026-01-12", "2026-01-12", "2026-01-12"],
            "requested_quantity": [4, 1, 7],
        })

        result, dropped = add_demand(build_series(self.sales), demand)
        electronic = result[result["category_id"] == 1]

        self.assertEqual(electronic["quantity"].tolist(), [10, 0, 20])
        self.assertEqual(electronic["requested_quantity"].tolist(), [0, 4, 0])
        self.assertEqual(result["requested_quantity"].sum(), 5)
        self.assertEqual(dropped, 7)

    def test_no_demand_gives_zero_column(self):
        empty = pd.DataFrame(columns=["category_id", "week", "requested_quantity"])

        result, dropped = add_demand(build_series(self.sales), empty)

        self.assertTrue((result["requested_quantity"] == 0).all())
        self.assertEqual(dropped, 0)

    def _weekly(self, totals, start="2018-06-04"):
        weeks = pd.date_range(start, periods=len(totals), freq="W-MON")
        return pd.DataFrame({
            "category_id": 1,
            "category_name": "Elektronik",
            "week": weeks,
            "quantity": totals,
        })

    def test_trailing_weeks_far_below_median_are_dropped(self):
        # Olist verisinin son 11 haftası: oran kuralı yalnızca son iki haftayı yakalar.
        series = self._weekly([1620, 1349, 1085, 1842, 1904, 2254, 2263, 2043, 1218, 149, 1], start="2018-06-25")

        result, dropped = drop_incomplete_weeks(series)

        self.assertEqual([str(w.date()) for w in dropped], ["2018-08-27", "2018-09-03"])
        self.assertEqual(result["quantity"].iloc[-1], 1218)

    def test_week_after_data_end_is_dropped(self):
        series = self._weekly([1620, 1349, 1085, 1842, 1904, 2254, 2263, 2043, 1218, 149, 1], start="2018-06-25")

        result, dropped = drop_incomplete_weeks(series, end=pd.Timestamp("2018-08-24"))

        self.assertEqual([str(w.date()) for w in dropped], ["2018-08-20", "2018-08-27", "2018-09-03"])
        self.assertEqual(result["quantity"].iloc[-1], 2043)

    def test_data_end_skips_tapering_days(self):
        days = pd.date_range("2018-07-01", "2018-08-23", freq="D")
        normal = pd.DataFrame({"day": days, "orders": 250})
        tail = pd.DataFrame({
            "day": pd.to_datetime(["2018-08-24", "2018-08-25", "2018-08-28", "2018-09-03"]),
            "orders": [106, 67, 45, 1],
        })

        end = data_end(pd.concat([normal, tail], ignore_index=True))

        self.assertEqual(end, pd.Timestamp("2018-08-24"))

    def test_data_end_keeps_normal_last_day(self):
        days = pd.date_range("2018-07-01", "2018-08-23", freq="D")

        end = data_end(pd.DataFrame({"day": days, "orders": 250}))

        self.assertEqual(end, pd.Timestamp("2018-08-24"))

    def test_week_not_closed_by_data_end_is_dropped(self):
        series = self._weekly([100] * 10)
        end = series["week"].max() + pd.Timedelta(days=3)

        result, dropped = drop_incomplete_weeks(series, end=end)

        self.assertEqual(dropped, [series["week"].max()])
        self.assertEqual(result["week"].nunique(), 9)

    def test_week_closed_by_data_end_is_kept(self):
        series = self._weekly([100] * 10)
        end = series["week"].max() + pd.Timedelta(days=7)

        result, dropped = drop_incomplete_weeks(series, end=end)

        self.assertEqual(dropped, [])
        self.assertEqual(len(result), len(series))

    def test_dip_in_the_middle_is_kept(self):
        series = self._weekly([100] * 9 + [10] + [100] * 3)

        result, dropped = drop_incomplete_weeks(series)

        self.assertEqual(dropped, [])
        self.assertEqual(len(result), len(series))

    def test_trailing_week_above_threshold_is_kept(self):
        series = self._weekly([100] * 9 + [50])

        _, dropped = drop_incomplete_weeks(series)

        self.assertEqual(dropped, [])

    def test_too_many_incomplete_weeks_raise_error(self):
        series = self._weekly([100] * 9 + [1] * 5)

        with self.assertRaises(ValueError):
            drop_incomplete_weeks(series)

    def test_empty_data_raises_error(self):
        with self.assertRaises(ValueError):
            build_series(pd.DataFrame())


if __name__ == "__main__":
    unittest.main()
