import unittest
from unittest.mock import patch

from research.unified_paper_simulator import ema_macd_runner as runner


class EmaMacdRunnerTests(unittest.TestCase):
    def test_entry_uses_next_open_and_signal_close_anchored_stop(self):
        pending = {"signal_ts": 1, "signal_close": 100.0, "atr": 2.0}
        candle = {"ts": 2, "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0}
        pos = runner._entry(pending, candle)
        self.assertAlmostEqual(pos["entry_fill"], 99.98)
        self.assertAlmostEqual(pos["stop"], 103.0)
        self.assertAlmostEqual(pos["target"], 93.94)
        self.assertAlmostEqual(pos["quantity"], 10.0 / 99.98)

    def test_short_funding_is_received_on_positive_rate(self):
        pos = {"entry_ts": 0, "last_funding_time": 0, "funding_usdt": 0.0}
        runner._apply_funding(pos, [{"ts": 0, "rate": 0.0}, {"ts": 8 * 60 * 60 * 1000, "rate": 0.001}],
                              8 * 60 * 60 * 1000, "BTC-USDT-SWAP")
        self.assertAlmostEqual(pos["funding_usdt"], 0.01)

    def test_missing_expected_funding_fails_closed(self):
        pos = {"entry_ts": 0, "last_funding_time": 0, "funding_usdt": 0.0}
        with self.assertRaisesRegex(RuntimeError, "Missing expected"):
            runner._apply_funding(pos, [{"ts": 0, "rate": 0.0}], 8 * 60 * 60 * 1000, "BTC-USDT-SWAP")

    def test_exit_uses_source_fixed_notional_fee(self):
        state = {"balance_usdt": 1000.0, "realized_pnl_usdt": 0.0}
        book = {"trades": [], "position": None}
        pos = {
            "entry_time_utc": "2026-11-01T00:00:00+00:00",
            "entry_fill": 100.0, "quantity": 0.1, "stop": 103.0,
            "target": 94.0, "entry_fee": 0.005, "funding_usdt": 0.0,
        }
        trade = runner._close(state, book, "BTC-USDT-SWAP", pos, 94.0,
                              "TARGET_2R", 10_000)
        self.assertAlmostEqual(trade["fees_usdt"], 0.01)
        self.assertEqual(book["position"], None)
        self.assertAlmostEqual(state["balance_usdt"], 1000.0 + trade["net_pnl_usdt"])

    def test_signal_enters_next_candle_and_stop_wins_ambiguous_bar(self):
        interval = runner.INTERVAL_MS
        candles = [
            {"ts": 0, "open": 100, "high": 101, "low": 99, "close": 100},
            {"ts": interval, "open": 100, "high": 101, "low": 99, "close": 100},
            {"ts": 2 * interval, "open": 100, "high": 104, "low": 90, "close": 99},
        ]
        signal = {
            "signal_ts": interval, "signal_close": 100.0, "atr14": 2.0,
        }
        state = {"balance_usdt": 1000.0, "realized_pnl_usdt": 0.0,
                 "symbols": {"BTC-USDT-SWAP": {"position": None,
                 "pending_signal": None, "trades": []}}}
        with patch.object(runner, "ema_macd_short_4h_signal",
                          side_effect=[signal, None]):
            runner._process_symbol(state, "BTC-USDT-SWAP", candles, [],
                                   interval, 3 * interval)
        trades = state["symbols"]["BTC-USDT-SWAP"]["trades"]
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0]["exit_reason"], "STOP")
        self.assertEqual(trades[0]["entry_time_utc"], "1970-01-01T08:00:00+00:00")

    def test_date_range_requires_timezone(self):
        with self.assertRaisesRegex(ValueError, "timezone"):
            runner.run_ema_macd_batch("2026-11-01", "2026-12-01T00:00:00Z")


if __name__ == "__main__":
    unittest.main()
