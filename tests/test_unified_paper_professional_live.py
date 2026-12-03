import json
import tempfile
import unittest

from research.unified_paper_simulator import professional_live as live
from research.unified_paper_simulator import professional_runner as source


class ProfessionalLiveTests(unittest.TestCase):
    @staticmethod
    def candles(count, timeframe):
        step = source.TFS[timeframe]
        rows = []
        for i in range(count):
            price = 100.0 + i * 0.01
            rows.append({
                "ts": i * step, "open": price, "high": price + 0.2,
                "low": price - 0.2, "close": price,
                "volume": 10.0, "volume_currency": 10.0,
                "volume_quote": price * 10.0, "confirm": True,
            })
        return rows

    def test_first_cycle_initializes_30_accounts_without_replaying_history(self):
        with tempfile.TemporaryDirectory() as folder:
            path = folder + "/professional.json"
            report = live.run_live_cycle(
                path,
                candle_fetcher=lambda inst, tf, **kw: self.candles(260, tf),
                funding_fetcher=lambda *a: [],
                ticker_fetcher=lambda *a, **kw: {"price": 105.0, "ts": 123456},
            )
            self.assertEqual(report["status"], "WARMUP_ONLY")
            self.assertEqual(report["account_count"], 30)
            self.assertEqual(report["closed_trades"], 0)
            self.assertEqual(report["new_closed_candles_processed"], 0)
            restored = live.load_live_state(path)
            self.assertEqual(len(restored["accounts"]), 30)
            self.assertTrue(all(x["last_processed_candle"] is not None
                                for x in restored["accounts"].values()))
            self.assertTrue(all(not x["trades"] for x in restored["accounts"].values()))

    def test_second_cycle_processes_one_new_candle_and_duplicate_cycle_is_idempotent(self):
        with tempfile.TemporaryDirectory() as folder:
            path = folder + "/professional.json"
            live.run_live_cycle(
                path,
                candle_fetcher=lambda inst, tf, **kw: self.candles(260, tf),
                funding_fetcher=lambda *a: [],
                ticker_fetcher=lambda *a, **kw: {"price": 105.0, "ts": 123456},
            )
            def extended(inst, tf, **kw):
                return self.candles(261, tf)
            args = {
                "candle_fetcher": extended,
                "funding_fetcher": lambda *a: [],
                "ticker_fetcher": lambda *a, **kw: {"price": 105.0, "ts": 123456},
            }
            first = live.run_live_cycle(path, **args)
            second = live.run_live_cycle(path, **args)
            # 5 symbols x 2 timeframes, each one new bar; each has 3 isolated strategies.
            self.assertEqual(first["new_closed_candles_processed"], 30)
            self.assertEqual(second["new_closed_candles_processed"], 0)
            self.assertEqual(second["closed_trades"], 0)

    def test_state_registry_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = folder + "/professional.json"
            state = live._fresh_state()
            state["accounts"].pop(next(iter(state["accounts"])))
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(state, handle)
            with self.assertRaisesRegex(ValueError, "mismatch"):
                live.load_live_state(path)


    def test_funding_fetch_covers_entire_age_of_open_position(self):
        state = live._fresh_state()
        account_id = "DONCHIAN_ENSEMBLE_BTC_1H"
        state["accounts"][account_id]["position"] = {
            "entry_ts": 1000, "last_funding_time": 2000,
        }
        seen = {}
        def funding(symbol, start_ms, end_ms):
            seen["start"] = start_ms
            seen["end"] = end_ms
            return []
        now_ms = 10_000_000_000
        live._funding_for_symbol("BTC-USDT-SWAP", state, now_ms, funding)
        self.assertEqual(seen["start"], 1999)
        self.assertEqual(seen["end"], now_ms)


if __name__ == "__main__":
    unittest.main()
