import unittest

from research.backtest_engine_v2 import (
    FundingEvent,
    apply_slippage,
    funding_for_holding,
    mark_to_market_pnl,
    max_drawdown,
    risk_sized_quantity,
    stop_fill_price,
)


class BacktestEngineV2PrimitiveTests(unittest.TestCase):
    def test_adverse_slippage_all_sides(self):
        self.assertAlmostEqual(apply_slippage(100, "LONG", "ENTRY", 0.01), 101)
        self.assertAlmostEqual(apply_slippage(100, "LONG", "EXIT", 0.01), 99)
        self.assertAlmostEqual(apply_slippage(100, "SHORT", "ENTRY", 0.01), 99)
        self.assertAlmostEqual(apply_slippage(100, "SHORT", "EXIT", 0.01), 101)

    def test_gap_through_stop_uses_worse_open(self):
        self.assertEqual(stop_fill_price(90, 95, "LONG"), 90)
        self.assertEqual(stop_fill_price(110, 105, "SHORT"), 110)
        self.assertEqual(stop_fill_price(98, 95, "LONG"), 95)
        self.assertEqual(stop_fill_price(102, 105, "SHORT"), 105)

    def test_funding_only_for_interior_settlements(self):
        events = [
            FundingEvent(100, 0.001), FundingEvent(150, 0.002),
            FundingEvent(200, 0.003),
        ]
        result = funding_for_holding(events, 100, 200, "LONG", 1000)
        self.assertAlmostEqual(result.cashflow_usdt, -2.0)
        self.assertEqual(result.ambiguous_boundary_timestamps, (100, 200))

    def test_short_receives_positive_funding(self):
        result = funding_for_holding([FundingEvent(150, 0.001)], 100, 200, "SHORT", 500)
        self.assertAlmostEqual(result.cashflow_usdt, 0.5)

    def test_duplicate_funding_timestamp_fails_closed(self):
        with self.assertRaises(ValueError):
            funding_for_holding(
                [FundingEvent(150, 0.001), FundingEvent(150, 0.002)],
                100, 200, "LONG", 1000,
            )

    def test_mark_to_market_long_and_short(self):
        self.assertAlmostEqual(mark_to_market_pnl(100, 110, 2, "LONG"), 20)
        self.assertAlmostEqual(mark_to_market_pnl(100, 90, 2, "SHORT"), 20)
        self.assertAlmostEqual(mark_to_market_pnl(100, 90, 2, "LONG"), -20)

    def test_drawdown_uses_intratrade_equity_points(self):
        self.assertAlmostEqual(max_drawdown([1000, 1100, 900, 950]), 200 / 1100)

    def test_risk_sizing_normalizes_stop_distance(self):
        qty = risk_sized_quantity(1000, 0.01, 100, 95)
        self.assertAlmostEqual(qty, 2)
        self.assertAlmostEqual(qty * abs(100 - 95), 10)

    def test_invalid_inputs_fail_closed(self):
        with self.assertRaises(ValueError):
            apply_slippage(100, "LONG", "ENTRY", 1.0)
        with self.assertRaises(ValueError):
            stop_fill_price(100, 95, "BUY")
        with self.assertRaises(ValueError):
            risk_sized_quantity(1000, 0.01, 100, 100)


if __name__ == "__main__":
    unittest.main()
