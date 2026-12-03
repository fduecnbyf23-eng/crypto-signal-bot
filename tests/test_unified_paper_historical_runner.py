import json
import os
import tempfile
import unittest

from research.unified_paper_simulator.historical_runner import (
    _account_report, _trade_pnl_usdt, run_frozen_indicator_batch, save_report,
)


class HistoricalRunnerTests(unittest.TestCase):
    def test_r_to_usdt_conversion_uses_fixed_notional(self):
        trade = {"risk_distance": 2.0, "entry_price": 100.0, "net_R": 1.5}
        self.assertAlmostEqual(_trade_pnl_usdt(trade), 0.3)

    def test_account_report_separates_closed_and_open_pnl(self):
        trades = [
            {"entry_time_utc": "2026-01-01T00:00:00+00:00", "exit_time_utc": "2026-01-01T01:00:00+00:00",
             "risk_distance": 2.0, "entry_price": 100.0, "net_R": 1.0, "closed": True},
            {"entry_time_utc": "2026-01-02T00:00:00+00:00", "exit_time_utc": "",
             "risk_distance": 2.0, "entry_price": 100.0, "net_R": -0.5, "closed": False},
        ]
        report = _account_report("x", "SPOT", "BTC", "15m", "base", "test", trades, 0)
        self.assertAlmostEqual(report["balance_usdt"], 1000.2)
        self.assertAlmostEqual(report["unrealized_pnl_usdt_estimate"], -0.1)
        self.assertAlmostEqual(report["equity_estimate_usdt"], 1000.1)
        self.assertEqual(report["closed_trades"], 1)
        self.assertEqual(report["open_trades"], 1)

    def test_batch_runner_fetches_and_builds_isolated_account(self):
        interval = 900_000
        candles = []
        for i in range(300):
            close = 100.0
            candles.append({
                "ts": i * interval, "open": close, "high": close + 1,
                "low": close - 1, "close": close, "volume": 100,
                "volume_currency": 1, "volume_quote": 100,
                "confirm": True,
            })
        calls = []
        def fake_fetcher(inst, tf, start, end, price_type="trade"):
            calls.append((inst, tf, start, end, price_type))
            return [x for x in candles if start <= x["ts"] < end]
        report = run_frozen_indicator_batch(
            "1970-01-03T17:00:00+00:00",
            "1970-01-04T03:00:00+00:00",
            symbols=("BTC",), markets=("SPOT",), timeframes=("15m",),
            strategies=("rsi_extreme",), candle_fetcher=fake_fetcher,
        )
        self.assertEqual(report["mode"], "PAPER_ONLY_NO_ORDERS")
        self.assertEqual(report["account_count"], 2)  # base and source-defined RSI exit variants
        self.assertEqual({x["exit_mode"] for x in report["accounts"]}, {"base", "rsi_extreme"})
        self.assertTrue(all(x["strategy_id"] == "rsi_extreme" for x in report["accounts"]))
        self.assertTrue(all(x["starting_balance_usdt"] == 1000 for x in report["accounts"]))
        self.assertEqual(calls[0][0], "BTC-USDT")

    def test_report_save_is_atomic_json(self):
        report = {"mode": "PAPER_ONLY_NO_ORDERS", "accounts": []}
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "report.json")
            save_report(path, report)
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle), report)
            self.assertFalse(os.path.exists(path + ".tmp"))

    def test_account_rejects_non_paper_report(self):
        with self.assertRaises(ValueError):
            save_report("unused.json", {"mode": "LIVE"})


if __name__ == "__main__":
    unittest.main()
