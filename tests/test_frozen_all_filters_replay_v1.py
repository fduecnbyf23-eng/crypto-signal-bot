import unittest

from research.frozen_all_filters_dual_price_replay_v1 import (
    adx_series, ema, rsi14,
)


class FrozenAllFiltersReplayTests(unittest.TestCase):
    def test_ema_uses_first_close_as_seed(self):
        values = ema([10.0, 20.0, 30.0], 3)
        self.assertEqual(values[0], 10.0)
        self.assertAlmostEqual(values[1], 15.0)
        self.assertAlmostEqual(values[2], 22.5)

    def test_rsi14_is_100_for_strictly_rising_closes(self):
        closes = [float(i) for i in range(30)]
        self.assertEqual(rsi14(closes, 20), 100.0)

    def test_adx_series_is_none_before_warmup_and_then_finite(self):
        bars = []
        price = 100.0
        for i in range(80):
            price += 0.2
            bars.append({
                "ts": i * 900000,
                "open": price - 0.1,
                "high": price + 0.5,
                "low": price - 0.5,
                "close": price,
                "v": 100.0,
            })
        result = adx_series(bars, 14)
        self.assertIsNone(result[20])
        self.assertIsNotNone(result[30])
        self.assertTrue(0 <= result[30] <= 100)


if __name__ == "__main__":
    unittest.main()
