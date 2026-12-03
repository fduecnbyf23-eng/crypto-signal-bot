import json
import os
import tempfile
import unittest

from research.unified_paper_simulator import six_strategy_live as live
from research.unified_paper_simulator import six_strategy_source as source


class SixStrategyLiveStateTests(unittest.TestCase):
    def test_fresh_state_has_six_source_strategies_and_shared_portfolios(self):
        state = live._fresh_state()
        self.assertEqual(set(state["accounts"]), set(source.STRATEGIES))
        for account in state["accounts"].values():
            self.assertEqual(account["balance"], source.START_BALANCE)
            self.assertEqual(account["open"], {})
            self.assertEqual(account["pending_entry"], {})
            self.assertEqual(account["cursors"], {})

    def test_state_round_trip_preserves_cursors_and_positions(self):
        state = live._fresh_state()
        account = state["accounts"][source.STRATEGIES[0]]
        account["cursors"]["BTC-USDT-SWAP|1H"] = 123456
        account["daily_entries"]["2026-12-03"] = 2
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "state.json")
            live.save_state(path, state)
            loaded = live.load_state(path)
        self.assertEqual(loaded["accounts"][source.STRATEGIES[0]]["cursors"],
                         account["cursors"])
        self.assertEqual(loaded["accounts"][source.STRATEGIES[0]]["daily_entries"],
                         account["daily_entries"])

    def test_invalid_state_fails_closed_instead_of_resetting(self):
        state = live._fresh_state()
        state["accounts"].pop(source.STRATEGIES[0])
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "state.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(state, handle)
            with self.assertRaises(ValueError):
                live.load_state(path)

    def test_unknown_cursor_key_fails_closed(self):
        state = live._fresh_state()
        state["accounts"][source.STRATEGIES[0]]["cursors"]["BTC|1m"] = 123
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "state.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(state, handle)
            with self.assertRaises(ValueError):
                live.load_state(path)

    def test_quote_volume_must_be_positive(self):
        rows = [{
            "ts": i * 3600000, "open": 100, "high": 101, "low": 99,
            "close": 100, "volume_quote": 0,
        } for i in range(220)]
        with self.assertRaises(RuntimeError):
            live._bars(rows)


if __name__ == "__main__":
    unittest.main()
