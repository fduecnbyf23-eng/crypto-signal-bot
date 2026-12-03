import json
import os
import tempfile
import time
import unittest

from research.unified_paper_simulator import mfi_obv_live as live
from research.unified_paper_simulator import mfi_obv_source as source


class MfiObvLiveTests(unittest.TestCase):
    def test_fresh_state_contains_90_isolated_accounts(self):
        state = live._fresh_state()
        self.assertEqual(len(state["accounts"]), 90)
        self.assertEqual(set(state["accounts"]), {
            live._account_id(market, symbol, timeframe, variant)
            for market in live.MARKETS for symbol in source.SYMBOLS
            for timeframe in source.TIMEFRAMES for variant in live.VARIANTS
        })

    def test_state_round_trip_and_fail_closed(self):
        state = live._fresh_state()
        key = live._account_id("SWAP", source.SYMBOLS[0], "1H", "MFI")
        state["accounts"][key]["cursor"] = 12345
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "mfi.json")
            live.save_state(path, state)
            loaded = live.load_state(path)
            self.assertEqual(loaded["accounts"][key]["cursor"], 12345)
            loaded["accounts"].pop(key)
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(loaded, handle)
            with self.assertRaises(ValueError):
                live.load_state(path)

    def test_spot_uses_base_volume_and_swap_uses_underlying_volume(self):
        rows = [{"ts": i * 900000, "open": 100, "high": 101, "low": 99,
                 "close": 100, "volume": 2, "volume_currency": 3}
                for i in range(120)]
        self.assertEqual(live._bars(rows, "SPOT")[0]["v"], 2)
        self.assertEqual(live._bars(rows, "SWAP")[0]["v"], 3)

    def test_next_candle_entry_and_stop_first_ambiguous_exit(self):
        account = {
            "market": "SPOT", "symbol": "BTC-USDT", "timeframe": "15m",
            "variant": "BASELINE", "balance": 1000.0, "trades": [],
            "position": None, "daily_entries": {},
        }
        bars = [
            {"ts": 0, "o": 100, "h": 101, "l": 99, "c": 100, "v": 1},
            {"ts": 900000, "o": 100, "h": 104, "l": 98, "c": 101, "v": 1},
        ]
        signals = [{
            "direction": "LONG", "atr": 1.0, "mfi_ok": True, "obv_ok": True,
        }]
        live._process_candle(account, bars, signals, 1, [], 900000)
        self.assertIsNone(account["position"])
        self.assertEqual(len(account["trades"]), 1)
        self.assertEqual(account["trades"][0]["exit_reason"], "STOP_FIRST")

    def test_mfi_variant_rejects_signal_without_mfi_confirmation(self):
        account = {
            "market": "SPOT", "symbol": "BTC-USDT", "timeframe": "15m",
            "variant": "MFI", "balance": 1000.0, "trades": [],
            "position": None, "daily_entries": {},
        }
        bars = [
            {"ts": 0, "o": 100, "h": 101, "l": 99, "c": 100, "v": 1},
            {"ts": 900000, "o": 100, "h": 101, "l": 99, "c": 100, "v": 1},
        ]
        signals = [{
            "direction": "LONG", "atr": 1.0, "mfi_ok": False, "obv_ok": True,
        }]
        live._process_candle(account, bars, signals, 1, [], 900000)
        self.assertIsNone(account["position"])
        self.assertEqual(account["trades"], [])


if __name__ == "__main__":
    unittest.main()
