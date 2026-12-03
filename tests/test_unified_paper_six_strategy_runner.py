import unittest
from datetime import datetime, timezone

from research.unified_paper_simulator.six_strategy_runner import (
    _portfolio_report, run_six_strategy_batch,
)


class SixStrategyRunnerTests(unittest.TestCase):
    def test_portfolio_report_keeps_source_portfolio_scope(self):
        result = {
            "starting_balance_usdt": 1000.0, "balance_usdt": 1001.0,
            "trades": [{"net_pnl_usdt": 1.0, "balance_after_usdt": 1001.0}],
            "open_positions": [{"mark_to_market_net_usdt": -0.25}],
        }
        report = _portfolio_report("TURTLE_DONCHIAN", result)
        self.assertEqual(report["account_scope"], "SOURCE_PORTFOLIO_5_SYMBOLS_X_1H_4H")
        self.assertEqual(report["balance_usdt"], 1001.0)
        self.assertEqual(report["equity_estimate_usdt"], 1000.75)
        self.assertEqual(report["wins"], 1)

    def test_batch_runner_requires_exact_cross_sectional_universe(self):
        with self.assertRaises(ValueError):
            run_six_strategy_batch(
                "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z",
                symbols=("BTC-USDT-SWAP",),
            )

    def test_batch_runner_fetches_aligned_universe_and_creates_portfolio_account(self):
        start = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
        end = int(datetime(2026, 1, 3, tzinfo=timezone.utc).timestamp() * 1000)
        base = start - 45 * 86_400_000

        def fake_candles(instrument, tf, from_ms, to_ms, price_type="trade"):
            step = 3_600_000 if tf == "1H" else 14_400_000
            rows = []
            ts = base
            while ts < end:
                if from_ms <= ts < to_ms:
                    rows.append({
                        "ts": ts, "open": 100.0, "high": 101.0, "low": 99.0,
                        "close": 100.0, "volume": 1.0, "volume_currency": 1.0,
                        "volume_quote": 100.0, "confirm": True,
                    })
                ts += step
            return rows

        def fake_funding(instrument, from_ms, to_ms):
            return [{"ts": ts, "rate": 0.0, "instrument": instrument}
                    for ts in range(max(0, base - 8 * 3_600_000), to_ms, 8 * 3_600_000)
                    if from_ms < ts <= to_ms]

        report = run_six_strategy_batch(
            "2026-01-01T00:00:00Z", "2026-01-03T00:00:00Z",
            strategies=("TURTLE_DONCHIAN",),
            candle_fetcher=fake_candles, funding_fetcher=fake_funding,
        )
        self.assertEqual(len(report["accounts"]), 1)
        self.assertEqual(report["accounts"][0]["strategy_id"], "TURTLE_DONCHIAN")
        self.assertEqual(report["accounts"][0]["starting_balance_usdt"], 1000.0)
        self.assertEqual(report["accounts"][0]["account_scope"], "SOURCE_PORTFOLIO_5_SYMBOLS_X_1H_4H")


if __name__ == "__main__":
    unittest.main()
