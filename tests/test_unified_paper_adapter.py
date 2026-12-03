import unittest

from research.unified_paper_simulator.adapters import (
    ema_macd_short_4h_entry_levels,
    ema_macd_short_4h_signal,
)


class EmaMacdShortAdapterTests(unittest.TestCase):
    @staticmethod
    def candles():
        closes = [500.0 - i * 0.5 for i in range(250)]
        for _ in range(15):
            closes.append(closes[-1] + 4.0 / 15.0)
        for _ in range(15):
            closes.append(closes[-1] - 1.5)
        return [
            {"ts": i * 14_400_000, "open": c, "high": c + 0.4,
             "low": c - 0.4, "close": c}
            for i, c in enumerate(closes)
        ]

    def test_emits_only_on_exact_bearish_stack_and_macd_cross(self):
        bars = self.candles()
        signals = [ema_macd_short_4h_signal(bars, i) for i in range(len(bars))]
        found = [x for x in signals if x is not None]
        self.assertTrue(found)
        signal = found[0]
        self.assertEqual(signal["direction"], "SHORT")
        self.assertLess(signal["signal_close"], signal["ema20"])
        self.assertLess(signal["ema20"], signal["ema50"])
        self.assertLess(signal["ema50"], signal["ema200"])
        self.assertLess(signal["macd"], signal["macd_signal"])

    def test_entry_levels_match_signal_close_stop_anchor(self):
        signal = {
            "signal_close": 100.0,
            "atr14": 2.0,
        }
        levels = ema_macd_short_4h_entry_levels(signal, 99.0, 0.0002)
        self.assertAlmostEqual(levels["entry_fill_reference"], 99.0 * 0.9998)
        self.assertAlmostEqual(levels["stop"], 103.0)
        self.assertAlmostEqual(
            levels["target"],
            levels["entry_fill_reference"] - 2.0 * (103.0 - levels["entry_fill_reference"]),
        )

    def test_rejects_wrong_side_risk(self):
        signal = {"signal_close": 90.0, "atr14": 1.0}
        self.assertIsNone(ema_macd_short_4h_entry_levels(signal, 100.0))


if __name__ == "__main__":
    unittest.main()
