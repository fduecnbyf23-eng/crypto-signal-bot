import unittest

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


if __name__ == "__main__":
    unittest.main()
