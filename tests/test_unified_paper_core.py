import unittest

from research.unified_paper_simulator.core import (
    MODE, apply_funding, build_metrics, create_account, mark_to_market,
    open_position, settle_candle,
)


class UnifiedPaperCoreTests(unittest.TestCase):
    def account(self, strategy="S1", symbol="BTC-USDT-SWAP"):
        return create_account(strategy, symbol, "1H", 1000, 10, 0.0005, 0.0002)

    def test_account_isolated_and_paper_only(self):
        a = self.account("A")
        b = self.account("B")
        open_position(a, "LONG", 1000, 100, 95, 110)
        self.assertIsNone(b["position"])
        self.assertEqual(a["mode"], MODE)
        self.assertEqual(b["balance_usdt"], 1000)

    def test_long_target_closes_with_costs(self):
        a = self.account()
        open_position(a, "LONG", 1000, 100, 95, 110)
        trade = settle_candle(a, {"ts": 2000, "open": 100, "high": 111, "low": 99, "close": 109})
        self.assertEqual(trade["exit_reason"], "TARGET")
        self.assertGreater(trade["net_pnl_usdt"], 0)
        self.assertIsNone(a["position"])

    def test_stop_wins_if_stop_and_target_both_touched(self):
        a = self.account()
        open_position(a, "LONG", 1000, 100, 95, 110)
        trade = settle_candle(a, {"ts": 2000, "open": 100, "high": 111, "low": 94, "close": 105})
        self.assertEqual(trade["exit_reason"], "STOP")
        self.assertLess(trade["net_pnl_usdt"], 0)

    def test_gap_stop_fills_at_open_before_adverse_slippage(self):
        a = self.account()
        open_position(a, "SHORT", 1000, 100, 105, 90)
        trade = settle_candle(a, {"ts": 2000, "open": 107, "high": 108, "low": 106, "close": 107})
        self.assertEqual(trade["exit_reason"], "STOP_GAP")
        self.assertGreater(trade["exit_price"], 107)

    def test_short_target(self):
        a = self.account()
        open_position(a, "SHORT", 1000, 100, 105, 90)
        trade = settle_candle(a, {"ts": 2000, "open": 100, "high": 101, "low": 89, "close": 91})
        self.assertEqual(trade["exit_reason"], "TARGET")
        self.assertGreater(trade["net_pnl_usdt"], 0)

    def test_funding_direction(self):
        long = self.account("L")
        short = self.account("S")
        open_position(long, "LONG", 1000, 100, 95, 110)
        open_position(short, "SHORT", 1000, 100, 105, 90)
        self.assertLess(apply_funding(long, 2000, 0.001), 0)
        self.assertGreater(apply_funding(short, 2000, 0.001), 0)

    def test_mark_to_market_includes_entry_and_estimated_exit_costs(self):
        a = self.account()
        open_position(a, "LONG", 1000, 100, 95, 110)
        mtm = mark_to_market(a, 102)
        self.assertEqual(mtm["open_positions"], 1)
        self.assertAlmostEqual(mtm["equity_usdt"], mtm["balance_usdt"] + mtm["unrealized_pnl_usdt"])
        self.assertLess(mtm["unrealized_pnl_usdt"], 0.2)

    def test_metrics_keep_open_trade_out_of_win_rate(self):
        a = self.account()
        open_position(a, "LONG", 1000, 100, 95, 110)
        metrics = build_metrics(a, 101)
        self.assertEqual(metrics["closed_trades"], 0)
        self.assertIsNone(metrics["win_rate_pct"])
        self.assertEqual(metrics["open_positions"], 1)

    def test_candles_must_be_strictly_chronological(self):
        a = self.account()
        settle_candle(a, {"ts": 1000, "open": 100, "high": 101, "low": 99, "close": 100})
        with self.assertRaises(ValueError):
            settle_candle(a, {"ts": 1000, "open": 100, "high": 101, "low": 99, "close": 100})


if __name__ == "__main__":
    unittest.main()
