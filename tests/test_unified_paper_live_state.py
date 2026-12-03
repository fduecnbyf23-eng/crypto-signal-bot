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



    def test_transaction_does_not_advance_cursor_when_processor_fails(self):
        state = load_state("/nonexistent/unified-live-state-test.json", self.registry)
        rows = [{"ts": 1000, "confirm": True}, {"ts": 2000, "confirm": True}]
        def broken_processor(candles, account_state):
            account_state["balance_usdt"] = 900
            raise RuntimeError("strategy error")
        from research.unified_paper_simulator.live_state import process_new_candles_transactionally
        with self.assertRaises(RuntimeError):
            process_new_candles_transactionally(state, "strategy-a", "BTC-USDT-SWAP", "1m", rows, broken_processor)
        account = state["accounts"]["strategy-a"]
        self.assertEqual(account["last_processed"], {})
        self.assertEqual(account["account_state"], {})
        self.assertEqual(account["processed_candles"], 0)

    def test_transaction_commits_account_and_cursor_once(self):
        state = load_state("/nonexistent/unified-live-state-test.json", self.registry)
        rows = [{"ts": 1000, "confirm": True}, {"ts": 2000, "confirm": False}, {"ts": 3000, "confirm": True}]
        from research.unified_paper_simulator.live_state import process_new_candles_transactionally
        def processor(candles, account_state):
            account_state["balance_usdt"] = 1001
            account_state["processed"] = len(candles)
            return account_state
        accepted = process_new_candles_transactionally(state, "strategy-a", "BTC-USDT-SWAP", "1m", rows, processor)
        self.assertEqual([x["ts"] for x in accepted], [1000, 3000])
        account = state["accounts"]["strategy-a"]
        self.assertEqual(account["last_processed"]["BTC-USDT-SWAP|1m"], 3000)
        self.assertEqual(account["account_state"]["balance_usdt"], 1001)
        self.assertEqual(account["processed_candles"], 2)
        self.assertEqual(process_new_candles_transactionally(state, "strategy-a", "BTC-USDT-SWAP", "1m", rows, processor), [])

if __name__ == "__main__":
    unittest.main()
