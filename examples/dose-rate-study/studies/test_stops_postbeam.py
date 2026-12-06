"""Unit tests of the pure functions of stops_postbeam.py.

Run: python -m unittest discover -s examples/dose-rate-study/studies -p "test_stops_postbeam.py" -v
"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stops_postbeam as sp  # noqa: E402


class ActiveTracksTest(unittest.TestCase):
    def test_low_rate_is_last_track_only(self):
        e, idx = sp.active_tracks([0.0, 2e6, 4e6], [100.0, 200.0, 300.0], 4e6)
        self.assertEqual(idx, {2})
        self.assertEqual(e, 300.0)

    def test_high_rate_sums_last_microsecond(self):
        e, idx = sp.active_tracks([0.0, 500.0, 1500.0, 1999.0], [1.0, 2.0, 4.0, 8.0], 1999.0)
        self.assertEqual(idx, {2, 3})          # 999 ns <= t <= 1999 ns
        self.assertEqual(e, 12.0)

    def test_window_edge_is_inclusive(self):
        _, idx = sp.active_tracks([1000.0, 2000.0], [1.0, 1.0], 2000.0)
        self.assertEqual(idx, {0, 1})


class IntegralTest(unittest.TestCase):
    def test_trapezoid_linear_time(self):
        self.assertAlmostEqual(sp.trapezoid([0.0, 1.0, 3.0], [2.0, 2.0, 0.0]), 2.0 + 2.0)

    def test_nearest_index(self):
        ages = [1e-3 * 10 ** (k / 50) for k in range(301)]
        self.assertEqual(sp.nearest_index(ages, 10.0), 200)
        self.assertEqual(sp.nearest_index(ages, 1000.0), 300)
        self.assertIsNone(sp.nearest_index([1.0, 2.0], 1.5))


class ReactionClassTest(unittest.TestCase):
    recent = {5, 6}

    def test_classes(self):
        c = lambda a, b: sp.reaction_class(a, b, self.recent)  # noqa: E731
        self.assertEqual(c(5, 6), "recent-recent")
        self.assertEqual(c(5, 1), "recent-older")
        self.assertEqual(c(1, 5), "recent-older")
        self.assertEqual(c(1, 2), "older-older")
        self.assertEqual(c(-2, 5), "recent-bulk")
        self.assertEqual(c(1, -2), "older-bulk")
        self.assertEqual(c(-1, 5), "unknown")
        self.assertEqual(c(-2, -2), "unknown")


class SlopeTestTest(unittest.TestCase):
    def test_slope(self):
        self.assertAlmostEqual(sp.slope([0, 1, 2], [1, 3, 5]), 2.0)
        self.assertTrue(math.isnan(sp.slope([1, 1], [0, 2])))

    def test_flat_series_is_none(self):
        series = {r: [(d, 10.0 + 0.01 * ((r + i) % 2)) for i, d in enumerate((0.05, 0.5, 1.0))]
                  for r in range(5)}
        self.assertEqual(sp.paired_slope_test(series)["verdict"], "none")

    def test_clear_trend_is_change(self):
        series = {r: [(d, 10.0 * (1 + 0.5 * d) + 0.01 * r) for d in (0.05, 0.5, 1.0)] for r in range(5)}
        res = sp.paired_slope_test(series)
        self.assertEqual(res["verdict"], "change")
        self.assertAlmostEqual(res["slope"], 5.0, places=6)

    def test_significant_but_small_is_none(self):
        # slope consistent across realizations but the change is 1 % < 5 %
        series = {r: [(d, 100.0 + 1.0 * d + 1e-3 * r * d) for d in (0.05, 0.5, 1.0)] for r in range(5)}
        res = sp.paired_slope_test(series)
        self.assertGreater(abs(res["t"]), 2.776)
        self.assertEqual(res["verdict"], "none")

    def test_too_few_realizations(self):
        self.assertEqual(sp.paired_slope_test({0: [(0.1, 1), (0.2, 2), (0.3, 3)]})["verdict"], "n/a")


if __name__ == "__main__":
    unittest.main()
