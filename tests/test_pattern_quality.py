import unittest
from unittest.mock import patch

from research.chart_pattern_detectors import Candle, Pivot, confirmed_pivots
from research.pattern_quality import (evaluate_quality, MIN_QUALITY_SCORE,
                                      _select_pivots, _pivot_spacing_ok)


def market(length=100):
    bars = []
    for i in range(length):
        close = 100.0 + 0.03 * i + 0.2 * ((i % 5) - 2)
        bars.append(Candle(i, close, close + 0.4, close - 0.4, close, 100.0))
    return bars


class PatternQualityTests(unittest.TestCase):
    def test_unknown_pattern_is_rejected(self):
        result = evaluate_quality("not_a_pattern", "SHORT", market(), 80, (), 100.0)
        self.assertFalse(result["accepted"])
        self.assertEqual(result["score"], 0)

    def test_weak_breakout_is_rejected(self):
        bars = market()
        # A tiny body and close only marginally beyond the boundary.
        bars[80] = Candle(80, 100.0, 100.5, 99.5, 99.99, 150.0)
        result = evaluate_quality("double_top", "SHORT", bars, 80, (), 100.0)
        self.assertFalse(result["accepted"])
        self.assertTrue(any("Пробой слабый" in x for x in result["reasons"]))

    def test_low_volume_breakout_is_hard_rejected(self):
        bars = market()
        bars[80] = Candle(80, 100.5, 101.0, 98.0, 98.0, 10.0)
        result = evaluate_quality("double_top", "SHORT", bars, 80, (), 100.0)
        self.assertFalse(result["accepted"])
        self.assertTrue(any("низкий объём" in x for x in result["reasons"]))

    def test_same_candle_high_and_low_pivots_are_preserved(self):
        bars = market()
        bars[50] = Candle(50, 100.0, 120.0, 80.0, 100.0, 100.0)
        kinds = [p.kind for p in confirmed_pivots(bars) if p.index == 50]
        self.assertEqual(kinds, ["H", "L"])
        selected = _select_pivots(bars, (50, 50))
        self.assertEqual([p.kind for p in selected], ["H", "L"])

    def test_rounding_top_does_not_use_pivot_spacing_gate(self):
        pivots = [Pivot(10, 13, "H", 100), Pivot(11, 14, "L", 95),
                  Pivot(12, 15, "H", 99), Pivot(13, 16, "L", 94)]
        self.assertTrue(_pivot_spacing_ok("rounding_top", pivots))

    def test_pivot_patterns_allow_two_bar_adjacent_swings(self):
        pivots = [Pivot(10, 13, "H", 100), Pivot(12, 15, "L", 95),
                  Pivot(16, 19, "H", 101)]
        self.assertTrue(_pivot_spacing_ok("double_top", pivots))

    def test_pivot_patterns_reject_compressed_peak_spacing(self):
        pivots = [Pivot(10, 13, "H", 100), Pivot(11, 14, "L", 95),
                  Pivot(14, 17, "H", 101)]
        self.assertFalse(_pivot_spacing_ok("double_top", pivots))

    def test_double_top_is_rejected_without_a_real_prior_uptrend_even_at_high_score(self):
        bars = market()
        # Flatten the 18-bar context immediately before the breakout.
        for i in range(61, 80):
            close = 100.0 + (0.01 if i % 2 else -0.01)
            bars[i] = Candle(i, close, close + 0.4, close - 0.4, close, 100.0)
        bars[80] = Candle(80, 100.0, 100.2, 97.8, 98.0, 300.0)
        pivots = [Pivot(40, 43, "H", 105.0),
                  Pivot(55, 58, "L", 98.0),
                  Pivot(70, 73, "H", 105.0)]
        with patch("research.pattern_quality._select_pivots", return_value=pivots):
            result = evaluate_quality("double_top", "SHORT", bars, 80, (40, 55, 70), 100.0)
        self.assertGreaterEqual(result["score"], MIN_QUALITY_SCORE)
        self.assertFalse(result["accepted"])
        self.assertTrue(any("не подтверждён предшествующий восходящий тренд" in x
                            for x in result["reasons"]))

    def test_score_threshold_is_explicit(self):
        self.assertEqual(MIN_QUALITY_SCORE, 70)


if __name__ == "__main__":
    unittest.main()
