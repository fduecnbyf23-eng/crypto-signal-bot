import unittest

from research.utbot_ema200_paper import (
    calculate_ema,
    calculate_atr,
    trend_filter,
    classify_expiry,
)


class UTBotPaperTests(unittest.TestCase):
    def test_ema_returns_one_value_per_close(self):
        values = calculate_ema([10.0, 11.0, 12.0], 2)
        self.assertEqual(len(values), 3)
        self.assertAlmostEqual(values[0], 10.0)
        self.assertAlmostEqual(values[1], 10.6666666667)

    def test_atr_uses_wilder_smoothing(self):
        candles = [
            {"high": 11.0, "low": 9.0, "close": 10.0},
            {"high": 12.0, "low": 10.0, "close": 11.0},
            {"high": 13.0, "low": 11.0, "close": 12.0},
            {"high": 14.0, "low": 12.0, "close": 13.0},
        ]
        values = calculate_atr(candles, 3)
        self.assertIsNone(values[0])
        self.assertIsNone(values[1])
        self.assertAlmostEqual(values[2], 2.0)
        self.assertAlmostEqual(values[3], 2.0)

    def test_ema200_filter_only_allows_matching_direction(self):
        self.assertEqual(trend_filter("BUY", 101, 100), "BUY")
        self.assertIsNone(trend_filter("BUY", 99, 100))
        self.assertEqual(trend_filter("SELL", 99, 100), "SELL")
        self.assertIsNone(trend_filter("SELL", 101, 100))

    def test_ten_minute_expiry_outcome(self):
        self.assertEqual(classify_expiry("BUY", 100, 101), "WIN")
        self.assertEqual(classify_expiry("BUY", 100, 99), "LOSS")
        self.assertEqual(classify_expiry("SELL", 100, 99), "WIN")
        self.assertEqual(classify_expiry("SELL", 100, 101), "LOSS")
        self.assertEqual(classify_expiry("BUY", 100, 100), "DRAW")


if __name__ == "__main__":
    unittest.main()
