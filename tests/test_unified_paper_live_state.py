import json
import tempfile
import unittest
from pathlib import Path

from research.unified_paper_simulator.live_state import (
    MODE, confirmed_new_candles, load_state, save_state, update_account_state,
)

class LiveStateTests(unittest.TestCase):
    def setUp(self):
        self.registry = {"strategy-a": {"mode": MODE, "starting_balance_usdt": 1000.0}}

    def test_only_confirmed_and_new_candles_are_returned(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "state.json")
            state = load_state(path, self.registry)
            rows = [
                {"ts": 1000, "confirm": True},
                {"ts": 2000, "confirm": False},
                {"ts": 3000, "confirm": True},
            ]
            first = confirmed_new_candles(state, "strategy-a", "BTC-USDT-SWAP", "1m", rows)
            self.assertEqual([x["ts"] for x in first], [1000, 3000])
            second = confirmed_new_candles(state, "strategy-a", "BTC-USDT-SWAP", "1m", rows)
            self.assertEqual(second, [])

    def test_state_survives_restart_without_reset(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "state.json")
            state = load_state(path, self.registry)
            update_account_state(state, "strategy-a", {"balance_usdt": 987.5, "position": {"side": "LONG"}})
            confirmed_new_candles(state, "strategy-a", "ETH-USDT-SWAP", "5m", [{"ts": 5000, "confirm": True}])
            save_state(path, state, self.registry)
            restored = load_state(path, self.registry)
            self.assertEqual(restored["accounts"]["strategy-a"]["account_state"]["balance_usdt"], 987.5)
            self.assertEqual(restored["accounts"]["strategy-a"]["last_processed"]["ETH-USDT-SWAP|5m"], 5000)

    def test_registry_change_refuses_to_reset(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "state.json")
            state = load_state(path, self.registry)
            save_state(path, state, self.registry)
            with self.assertRaises(ValueError):
                load_state(path, {"strategy-b": {"mode": MODE}})

if __name__ == "__main__":
    unittest.main()
