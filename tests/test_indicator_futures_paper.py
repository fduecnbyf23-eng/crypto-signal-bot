import unittest

from indicator_futures_paper import (
    _ema_series, _rsi_series, _macd_series, _net_r, _net_pnl_usdt,
    _is_within_entry_window,
)


class IndicatorMathTests(unittest.TestCase):
    def test_ema_sma_seed(self):
        values = [1.0, 2.0, 3.0, 4.0, 5.0]
        result = _ema_series(values, 3)
        self.assertIsNone(result[1])
        self.assertAlmostEqual(result[2], 2.0)
        self.assertAlmostEqual(result[3], 3.0)
        self.assertAlmostEqual(result[4], 4.0)

    def test_rsi_all_gains(self):
        result = _rsi_series([float(i) for i in range(20)], 14)
        self.assertAlmostEqual(result[-1], 100.0)

    def test_macd_returns_aligned_series(self):
        closes = [100.0 + i for i in range(80)]
        macd, signal = _macd_series(closes)
        self.assertEqual(len(macd), len(closes))
        self.assertEqual(len(signal), len(closes))
        self.assertIsNotNone(macd[-1])
        self.assertIsNotNone(signal[-1])

    def test_user_approved_net_r_formula(self):
        trade = {
            "direction": "BUY", "entry_price": 100.0,
            "risk_distance": 0.5,
        }
        self.assertAlmostEqual(_net_r(trade, 101.0), (1.0 - 0.14) / 0.5)

    def test_ten_usdt_is_position_notional(self):
        trade = {
            "direction": "BUY", "entry_price": 100.0,
            "position_notional": 10.0,
        }
        self.assertAlmostEqual(_net_pnl_usdt(trade, 101.0), 0.086)


class EntryTimingTests(unittest.TestCase):
    def test_entry_allowed_at_exact_candle_open(self):
        self.assertTrue(_is_within_entry_window(1_000_000, 1_000_000))

    def test_entry_allowed_at_60_second_boundary(self):
        self.assertTrue(_is_within_entry_window(1_000_000, 1_060_000))

    def test_entry_rejected_after_60_seconds(self):
        self.assertFalse(_is_within_entry_window(1_000_000, 1_060_001))

    def test_entry_rejected_before_candle_open(self):
        self.assertFalse(_is_within_entry_window(1_000_000, 999_999))


if __name__ == "__main__":
    unittest.main()
