"""Independent hand-calculated ledger checks for portfolio simulator v2.

These expected values are calculated directly from the stated fills, quantities,
fees and funding cashflows rather than by reusing simulator accounting helpers.
"""
import unittest

from research.backtest_engine_v2 import FundingEvent
from research.portfolio_simulator_v2 import Candle, Signal, SimConfig, simulate_portfolio


class IndependentLedgerV2Tests(unittest.TestCase):
    def config(self, **kwargs):
        values = dict(
            risk_fraction=0.01, max_notional_usdt=1000,
            max_gross_notional_usdt=300, fee_rate=0.001,
            slippage_rate=0, max_entries_per_utc_day=10,
            max_concurrent_positions=2,
        )
        values.update(kwargs)
        return SimConfig(**values)

    def test_long_round_trip_exact_ledger(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
            Candle("BTC", 1800000, 102, 112, 101, 110),
        ]
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 110)], {}, 1000, self.config()
        )
        # Qty=1; entry fee=.10; gross=10; exit fee=.11; net=9.79.
        self.assertAlmostEqual(result.trades[0].quantity, 1.0)
        self.assertAlmostEqual(result.trades[0].gross_pnl, 10.0)
        self.assertAlmostEqual(result.trades[0].fees, 0.21)
        self.assertAlmostEqual(result.trades[0].net_pnl, 9.79)
        self.assertAlmostEqual(result.cash, 1009.79)

    def test_short_round_trip_exact_ledger(self):
        bars = [
            Candle("ETH", 0, 100, 101, 99, 100),
            Candle("ETH", 900000, 100, 101, 89, 95),
        ]
        result = simulate_portfolio(
            bars, [Signal("ETH", 0, "SHORT", 110, 90)], {}, 1000, self.config()
        )
        # Qty=1; entry fee=.10; gross=10; exit fee=.09; net=9.81.
        self.assertAlmostEqual(result.trades[0].quantity, 1.0)
        self.assertAlmostEqual(result.trades[0].gross_pnl, 10.0)
        self.assertAlmostEqual(result.trades[0].fees, 0.19)
        self.assertAlmostEqual(result.trades[0].net_pnl, 9.81)
        self.assertAlmostEqual(result.cash, 1009.81)

    def test_gap_stop_exact_ledger(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 95, 102),
            Candle("BTC", 1800000, 85, 90, 80, 86),
        ]
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], {}, 1000, self.config()
        )
        # Gap stop fills at 85; gross=-15; fees=.10+.085=.185.
        self.assertAlmostEqual(result.trades[0].exit_price, 85.0)
        self.assertAlmostEqual(result.trades[0].gross_pnl, -15.0)
        self.assertAlmostEqual(result.trades[0].fees, 0.185)
        self.assertAlmostEqual(result.trades[0].net_pnl, -15.185)
        self.assertAlmostEqual(result.cash, 984.815)

    def test_funding_uses_settlement_mark_price(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
            Candle("BTC", 1800000, 102, 105, 100, 104),
        ]
        funding = {"BTC": [FundingEvent(1350000, 0.001, mark_price=110)]}
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], funding, 1000, self.config()
        )
        # Qty=1; long pays 110 * .001 = .11; close mark unrealized PnL=4.
        self.assertAlmostEqual(result.funding_cashflow, -0.11)
        self.assertAlmostEqual(result.cash, 999.79)
        self.assertAlmostEqual(result.equity_curve[-1][1], 1003.79)

    def test_open_position_end_of_window_exact_ledger(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 104),
        ]
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], {}, 1000, self.config()
        )
        # Entry fee=.10; cash=999.90; unrealized=(104-100)*1=4; equity=1003.90.
        self.assertEqual(len(result.trades), 0)
        self.assertEqual(len(result.open_positions), 1)
        self.assertAlmostEqual(result.cash, 999.90)
        self.assertAlmostEqual(result.equity_curve[-1][1], 1003.90)

    def test_funding_before_exit_candle_open_is_charged(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
            Candle("BTC", 1800000, 89, 95, 85, 90),
        ]
        funding = {"BTC": [FundingEvent(1350000, 0.001, mark_price=110)]}
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], funding, 1000, self.config()
        )
        # Settlement is before the exit candle's open, so the position was still open.
        self.assertNotIn(("BTC", 1350000), result.ambiguous_funding)
        self.assertAlmostEqual(result.funding_cashflow, -0.11)

    def test_missing_expected_candle_fails_closed_by_default(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 1800000, 100, 101, 99, 100),
        ]
        with self.assertRaisesRegex(ValueError, "missing candle interval"):
            simulate_portfolio(
                bars, [], {}, 1000,
                self.config(expected_interval_ms=900000),
            )

    def test_missing_expected_candle_can_be_recorded_in_explicit_permissive_mode(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 1800000, 100, 101, 99, 100),
        ]
        result = simulate_portfolio(
            bars, [], {}, 1000,
            self.config(expected_interval_ms=900000, strict_missing_intervals=False),
        )
        self.assertEqual(result.missing_candle_intervals, [("BTC", 0, 1800000)])


    def test_initial_margin_and_available_collateral_exact_ledger(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
        ]
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], {}, 1000, self.config()
        )
        # Qty=1; notional=100; 1x initial margin=100; entry fee=.10.
        # Margin is reserved, not spent: cash=999.90, free cash=899.90.
        self.assertAlmostEqual(result.open_positions[0].initial_margin_usdt, 100.0)
        self.assertAlmostEqual(result.reserved_margin_usdt, 100.0)
        self.assertAlmostEqual(result.cash, 999.90)
        self.assertAlmostEqual(result.available_cash_usdt, 899.90)
        self.assertAlmostEqual(result.available_collateral_usdt, 899.90)
        self.assertAlmostEqual(result.equity_curve[-1][1], 999.90)



if __name__ == "__main__":
    unittest.main()
