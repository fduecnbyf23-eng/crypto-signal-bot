import unittest

from research.chart_pattern_detectors import Candle
from research.pattern_quality import evaluate_quality, MIN_QUALITY_SCORE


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

    def test_score_threshold_is_explicit(self):
        self.assertEqual(MIN_QUALITY_SCORE, 70)


if __name__ == "__main__":
    unittest.main()
