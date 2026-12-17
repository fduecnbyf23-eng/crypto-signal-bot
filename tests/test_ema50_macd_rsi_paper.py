import unittest
from datetime import datetime, timezone

from ema50_macd_rsi_paper import (\n    _risk_distance, _risk_pause, MIN_STOP_FRACTION,\n    _macd_crossed_up, _macd_crossed_down, _trend_aligned,\n)


class EMA50MACDRSIPaperTests(unittest.TestCase):
    def test_stop_has_minimum_half_percent(self):
        entry = 100.0
        self.assertAlmostEqual(_risk_distance(entry, 0.1), entry * MIN_STOP_FRACTION)

    def test_atr_stop_is_used_when_larger(self):
        self.assertAlmostEqual(_risk_distance(100.0, 1.0), 1.5)

    def test_daily_pause_after_three_consecutive_losses(self):
        day = "2026-12-18"
        base = int(datetime(2026, 12, 18, 1, tzinfo=timezone.utc).timestamp() * 1000)
        history = [
            {"status": "LOSS", "exit_ts": base + i * 60_000, "net_r": -1.2}
            for i in range(3)
        ]
        paused, streak, net_r = _risk_pause(history, day)
        self.assertTrue(paused)
        self.assertEqual(streak, 3)
        self.assertLess(net_r, -3.0)

    def test_daily_pause_at_minus_three_r(self):
        day = "2026-12-18"
        base = int(datetime(2026, 12, 18, 1, tzinfo=timezone.utc).timestamp() * 1000)
        history = [
            {"status": "LOSS", "exit_ts": base, "net_r": -1.5},
            {"status": "WIN", "exit_ts": base + 60_000, "net_r": 1.0},
            {"status": "LOSS", "exit_ts": base + 120_000, "net_r": -2.6},
        ]
        paused, _, net_r = _risk_pause(history, day)
        self.assertTrue(paused)
        self.assertLessEqual(net_r, -3.0)

    def test_macd_requires_actual_upward_cross(self):
        self.assertTrue(_macd_crossed_up(-0.2, -0.1, 0.1, 0.0))
        self.assertFalse(_macd_crossed_up(0.1, 0.0, 0.2, 0.1))

    def test_macd_requires_actual_downward_cross(self):
        self.assertTrue(_macd_crossed_down(0.2, 0.1, -0.1, 0.0))
        self.assertFalse(_macd_crossed_down(-0.1, 0.0, -0.2, -0.1))

    def test_both_timeframes_must_agree_with_direction(self):
        self.assertTrue(_trend_aligned("BUY", 102, 100, 202, 200))
        self.assertFalse(_trend_aligned("BUY", 102, 100, 198, 200))
        self.assertTrue(_trend_aligned("SELL", 98, 100, 198, 200))
        self.assertFalse(_trend_aligned("SELL", 98, 100, 202, 200))

    def test_daily_pause_resets_for_new_utc_day(self):
        old = int(datetime(2026, 12, 17, 23, 55, tzinfo=timezone.utc).timestamp() * 1000)
        history = [{"status": "LOSS", "exit_ts": old, "net_r": -3.5}]
        paused, streak, net_r = _risk_pause(history, "2026-12-18")
        self.assertFalse(paused)
        self.assertEqual(streak, 0)
        self.assertEqual(net_r, 0.0)


if __name__ == "__main__":
    unittest.main()
