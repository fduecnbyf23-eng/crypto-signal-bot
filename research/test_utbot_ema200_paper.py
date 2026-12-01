import unittest

from research.utbot_ema200_paper import (
    calculate_ema, calculate_atr, calculate_rsi, trend_filter,
    passes_entry_filters, candidate_sort_key, classify_expiry, expiry_is_due,
    MAX_ACTIVE_TRADES, UT_KEY_VALUE, UT_ATR_PERIOD,
)


class UTBotPaperTests(unittest.TestCase):
    def test_strategy_parameters(self):
        self.assertEqual(UT_KEY_VALUE, 2.5)
        self.assertEqual(UT_ATR_PERIOD, 14)
        self.assertEqual(MAX_ACTIVE_TRADES, 1)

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

    def test_rsi_wilder_range(self):
        values = calculate_rsi([float(x) for x in range(1, 25)], 14)
        self.assertEqual(len(values), 24)
        self.assertAlmostEqual(values[14], 100.0)

    def test_ema200_filter_only_allows_matching_direction(self):
        self.assertEqual(trend_filter("BUY", 101, 100), "BUY")
        self.assertIsNone(trend_filter("BUY", 99, 100))
        self.assertEqual(trend_filter("SELL", 99, 100), "SELL")
        self.assertIsNone(trend_filter("SELL", 101, 100))

    def test_all_four_entry_filters_for_buy_and_sell(self):
        candle = {"open": 100.0, "close": 100.5}
        self.assertTrue(passes_entry_filters("BTC-USDT", "BUY", candle, 1.0, 100.0, 99.0, 55.0))
        self.assertTrue(passes_entry_filters("BTC-USDT", "SELL", candle, 1.0, 100.0, 101.0, 45.0))
        self.assertFalse(passes_entry_filters("BTC-USDT", "BUY", candle, 0.1, 100.0, 99.0, 55.0))
        self.assertFalse(passes_entry_filters("BTC-USDT", "BUY", candle, 1.0, 100.0, 99.0, 69.0))
        self.assertFalse(passes_entry_filters("SOL-USDT", "BUY", candle, 1.0, 100.0, 100.0, 55.0))

    def test_candidate_sort_prefers_lowest_body_atr_then_priority(self):
        candidates = [
            {"body_atr": 0.4, "priority_index": 0},
            {"body_atr": 0.2, "priority_index": 4},
            {"body_atr": 0.2, "priority_index": 1},
        ]
        self.assertEqual(sorted(candidates, key=candidate_sort_key)[0]["priority_index"], 1)

    def test_expiry_unlocks_at_or_after_exact_timestamp(self):
        self.assertFalse(expiry_is_due(119999, 120000))
        self.assertTrue(expiry_is_due(120000, 120000))
        self.assertTrue(expiry_is_due(120001, 120000))

    def test_ten_minute_expiry_outcome(self):
        self.assertEqual(classify_expiry("BUY", 100, 101), "WIN")
        self.assertEqual(classify_expiry("BUY", 100, 99), "LOSS")
        self.assertEqual(classify_expiry("SELL", 100, 99), "WIN")
        self.assertEqual(classify_expiry("SELL", 100, 101), "LOSS")
        self.assertEqual(classify_expiry("BUY", 100, 100), "DRAW")


if __name__ == "__main__":
    unittest.main()
