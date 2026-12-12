import unittest

from research.utbot_ema200_paper import (
    calculate_ema, calculate_atr, calculate_rsi, trend_filter,
    passes_entry_filters, candidate_sort_key, classify_expiry, expiry_is_due,
    calculate_sma, higher_timeframe_trend, MAX_ACTIVE_TRADES, UT_KEY_VALUE, UT_ATR_PERIOD,
    EMA_DEAD_ZONE, RSI_LONG_MIN, RSI_SHORT_MAX,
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

    def test_new_entry_filters_for_buy_and_sell(self):
        buy = {"open": 101.0, "close": 101.0}
        sell = {"open": 99.0, "close": 99.0}
        self.assertTrue(passes_entry_filters("BTC-USDT", "BUY", buy, 1.0, 0.9, 100.0, 50.0))
        self.assertTrue(passes_entry_filters("BTC-USDT", "BUY", buy, 1.0, 0.9, 100.0, 64.5))
        self.assertFalse(passes_entry_filters("BTC-USDT", "BUY", buy, 1.0, 0.9, 100.0, 49.99))
        self.assertFalse(passes_entry_filters("BTC-USDT", "BUY", buy, 1.0, 0.9, 100.0, 64.51))
        self.assertTrue(passes_entry_filters("BTC-USDT", "SELL", sell, 1.0, 0.9, 100.0, 35.5))
        self.assertTrue(passes_entry_filters("BTC-USDT", "SELL", sell, 1.0, 0.9, 100.0, 50.0))
        self.assertFalse(passes_entry_filters("BTC-USDT", "SELL", sell, 1.0, 0.9, 100.0, 35.49))
        self.assertFalse(passes_entry_filters("BTC-USDT", "SELL", sell, 1.0, 0.9, 100.0, 50.01))
        self.assertFalse(passes_entry_filters("BTC-USDT", "BUY", buy, 0.8, 0.9, 100.0, 60.0))
        near_ema = {"open": 100.0, "close": 100.1}
        self.assertFalse(passes_entry_filters("BTC-USDT", "BUY", near_ema, 1.0, 0.9, 100.0, 60.0))

    def test_sma_requires_full_window(self):
        values = calculate_sma([None, 2.0, 4.0, 6.0], 2)
        self.assertIsNone(values[1])
        self.assertEqual(values[2], 3.0)
        self.assertEqual(values[3], 5.0)

    def test_higher_timeframe_uses_closed_hourly_candles(self):
        candles = [{"close": 100.0 + i, "confirmed": True} for i in range(200)]
        candles.append({"close": 100000.0, "confirmed": False})
        self.assertEqual(higher_timeframe_trend(candles), "BUY")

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
