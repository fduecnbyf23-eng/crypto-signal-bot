import unittest
from unittest.mock import patch

from research.unified_paper_simulator import indicator_futures as adapter


class IndicatorFuturesAdapterTests(unittest.TestCase):
    def candles(self, count=220, close=110.0):
        return [
            {"ts": i * 900000, "open": close, "high": close + 1,
             "low": close - 1, "close": close}
            for i in range(count)
        ]

    def test_bullish_macd_cross_with_all_filters_emits_long(self):
        bars15 = self.candles()
        bars1h = self.candles(close=110.0)
        n15, n1h = len(bars15), len(bars1h)
        ema15 = [100.0] * n15
        ema1h = [100.0] * n1h
        rsi = [55.0] * n15
        atr = [2.0] * n15
        adx = [25.0] * n15
        macd = [0.0] * n15
        signal = [0.1] * n15
        macd[-1] = 0.2
        with patch.object(adapter, "_ema", side_effect=[ema15, ema1h]), \
             patch.object(adapter, "_rsi", return_value=rsi), \
             patch.object(adapter, "_atr", return_value=atr), \
             patch.object(adapter, "_adx", return_value=adx), \
             patch.object(adapter, "_macd", return_value=(macd, signal)):
            result = adapter.indicator_futures_signal(bars15, bars1h)
        self.assertIsNotNone(result)
        self.assertEqual(result["direction"], "LONG")
        self.assertEqual(result["entry_rule"], "NEXT_15M_OPEN_WITHIN_60_SECONDS")

    def test_entry_levels_use_1_5_atr_and_two_r_target(self):
        signal = {"direction": "SHORT", "atr14": 2.0}
        levels = adapter.indicator_futures_entry_levels(signal, 100.0)
        self.assertEqual(levels["stop"], 103.0)
        self.assertEqual(levels["target"], 94.0)
        self.assertEqual(levels["risk_distance"], 3.0)

    def test_minimum_risk_fraction_is_enforced(self):
        signal = {"direction": "LONG", "atr14": 0.1}
        self.assertIsNone(adapter.indicator_futures_entry_levels(signal, 100.0))

    def test_rejects_insufficient_history(self):
        self.assertIsNone(adapter.indicator_futures_signal(self.candles(30), self.candles(220)))


if __name__ == "__main__":
    unittest.main()
