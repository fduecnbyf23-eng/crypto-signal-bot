import json
import os
import tempfile
import unittest

from research.unified_paper_simulator import frozen_indicator_live as live
from research.unified_paper_simulator import frozen_indicator_engine as engine


class FrozenIndicatorLiveTests(unittest.TestCase):
    def test_expected_forward_accounts_and_timeframes(self):
        state = live._fresh_state()
        self.assertEqual(len(state["accounts"]), 320)
        self.assertEqual(set(state["accounts"]), set(live.ACCOUNT_IDS))
        self.assertIn("SWAP|BTC|1Dutc|ema20_bounce|base", state["accounts"])
        self.assertIn("SPOT|XRP|15m|rsi_extreme|rsi_extreme", state["accounts"])

    def test_state_round_trip_and_schema_mismatch_fails_closed(self):
        state = live._fresh_state()
        key = live.ACCOUNT_IDS[0]
        state["accounts"][key]["cursor"] = 123
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "frozen.json")
            live.save_state(path, state)
            loaded = live.load_state(path)
            self.assertEqual(loaded["accounts"][key]["cursor"], 123)
            loaded["accounts"].pop(key)
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(loaded, handle)
            with self.assertRaises(ValueError):
                live.load_state(path)

    def _account(self, market="SWAP", exit_mode="base"):
        return {"market": market, "symbol": "BTC", "timeframe": "15m",
                "strategy": "rsi_extreme", "exit_mode": exit_mode,
                "position": None, "pending_entry": None, "trades": []}

    def test_spot_short_signal_is_not_filled(self):
        account = self._account("SPOT")
        account["pending_entry"] = {"signal_ts": 0, "direction": -1, "atr14": 1}
        row = {"timestamp_ms": 900000, "open": 100, "high": 101,
               "low": 99, "close": 100}
        live._process_candle(account, row, {"rsi14": 50}, ({}, None, True), 900000)
        self.assertIsNone(account["position"])
        self.assertIsNone(account["pending_entry"])

    def test_stop_gap_has_priority_over_pending_rsi_exit(self):
        account = self._account("SPOT", "rsi_extreme")
        account["position"] = {
            "direction": 1, "signal_ts": 0, "entry_ts": 900000,
            "entry_price": 100, "risk_dist": 10, "stop": 90,
            "target": None, "pending_rsi_exit": True,
        }
        row = {"timestamp_ms": 1800000, "open": 85, "high": 95,
               "low": 80, "close": 90}
        live._process_candle(account, row, {"rsi14": 50}, ({}, None, True), 900000)
        self.assertEqual(account["trades"][0]["exit_reason"], "STOP_GAP")
        self.assertEqual(account["trades"][0]["exit_price"], 85)

    def test_pending_rsi_exit_executes_at_next_open(self):
        account = self._account("SPOT", "rsi_extreme")
        account["position"] = {
            "direction": 1, "signal_ts": 0, "entry_ts": 900000,
            "entry_price": 100, "risk_dist": 10, "stop": 85,
            "target": None, "pending_rsi_exit": True,
        }
        row = {"timestamp_ms": 1800000, "open": 108, "high": 110,
               "low": 106, "close": 109}
        live._process_candle(account, row, {"rsi14": 50}, ({}, None, True), 900000)
        self.assertEqual(account["trades"][0]["exit_reason"], "RSI_EXTREME_NEXT_OPEN")
        self.assertEqual(account["trades"][0]["exit_price"], 108)

    def test_funding_gap_marks_trade_invalid_not_fabricated(self):
        account = self._account("SWAP")
        pos = {"direction": 1, "signal_ts": 0, "entry_ts": 100,
               "entry_price": 100, "risk_dist": 10, "stop": 85, "target": 120}
        trade = live._finish(account, pos, 200, 110, "TARGET", ({}, None, False))
        self.assertFalse(trade["funding_valid"])
        self.assertEqual(trade["funding_R"], 0.0)


if __name__ == "__main__":
    unittest.main()
