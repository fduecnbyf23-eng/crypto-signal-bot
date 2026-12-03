import tempfile
import unittest
from unittest.mock import patch

from research.unified_paper_simulator import ema_macd_live as live
from research.unified_paper_simulator import ema_macd_runner as batch


class EmaMacdLiveTests(unittest.TestCase):
    def _candles(self, count):
        rows = []
        for i in range(count):
            ts = i * batch.INTERVAL_MS
            rows.append({"ts": ts, "open": 100.0, "high": 101.0,
                         "low": 99.0, "close": 100.0})
        return rows

    def test_first_cycle_warms_up_without_historical_trades(self):
        with tempfile.TemporaryDirectory() as folder:
            path = folder + "/state.json"
            rows = self._candles(220)
            report = live.run_live_cycle(
                path,
                candle_fetcher=lambda *a, **k: rows,
                funding_fetcher=lambda *a, **k: [],
                ticker_fetcher=lambda *a, **k: {"price": 100.0, "ts": 1},
            )
            self.assertEqual(report["status"], "WARMUP_ONLY")
            self.assertEqual(report["new_closed_candles_processed"], 0)
            self.assertEqual(report["closed_trades"], 0)
            restored = live.load_live_state(path)
            for symbol in batch.SYMBOLS:
                self.assertEqual(restored["symbols"][symbol]["last_processed_candle_ts"],
                                 rows[-1]["ts"])

    def test_second_cycle_processes_only_new_confirmed_candle_once(self):
        with tempfile.TemporaryDirectory() as folder:
            path = folder + "/state.json"
            rows = self._candles(220)
            common = {
                "funding_fetcher": lambda *a, **k: [],
                "ticker_fetcher": lambda *a, **k: {"price": 100.0, "ts": 1},
            }
            live.run_live_cycle(path, candle_fetcher=lambda *a, **k: rows, **common)
            extended = self._candles(221)
            with patch.object(live, "ema_macd_short_4h_signal", return_value=None):
                report = live.run_live_cycle(
                    path, candle_fetcher=lambda *a, **k: extended, **common
                )
                self.assertEqual(report["new_closed_candles_processed"], len(batch.SYMBOLS))
                again = live.run_live_cycle(
                    path, candle_fetcher=lambda *a, **k: extended, **common
                )
            self.assertEqual(again["new_closed_candles_processed"], 0)
            self.assertEqual(again["closed_trades"], 0)
            restored = live.load_live_state(path)
            for symbol in batch.SYMBOLS:
                self.assertEqual(restored["symbols"][symbol]["last_processed_candle_ts"],
                                 extended[-1]["ts"])

    def test_state_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = folder + "/state.json"
            state = live._fresh_state()
            state["symbols"].pop(batch.SYMBOLS[0])
            live.save_live_state = lambda *a, **k: None
            import json
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(state, handle)
            with self.assertRaisesRegex(ValueError, "mismatch"):
                live.load_live_state(path)


if __name__ == "__main__":
    unittest.main()
