import unittest

from research.backtest_engine_v2 import FundingEvent
from research.portfolio_simulator_v2 import (
    Candle, Signal, SimConfig, simulate_portfolio,
)


class PortfolioSimulatorV2Tests(unittest.TestCase):
    def config(self, **kwargs):
        values = dict(risk_fraction=0.01, max_notional_usdt=1000,
                      fee_rate=0.001, slippage_rate=0,
                      max_entries_per_utc_day=10,
                      max_concurrent_positions=2)
        values.update(kwargs)
        return SimConfig(**values)

    def test_signal_fills_only_at_next_candle_open(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 110, 112, 109, 111),
        ]
        sig = Signal("BTC", 0, "LONG", 95, 120)
        result = simulate_portfolio(bars, [sig], {}, 1000, self.config())
        self.assertEqual(len(result.open_positions), 1)
        p = result.open_positions[0]
        self.assertEqual(p.entry_timestamp_ms, 900000)
        self.assertEqual(p.entry_price, 110)

    def test_same_candle_stop_and_target_uses_stop(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 125, 90, 110),
        ]
        sig = Signal("BTC", 0, "LONG", 95, 120)
        result = simulate_portfolio(bars, [sig], {}, 1000, self.config())
        self.assertEqual(len(result.trades), 1)
        self.assertEqual(result.trades[0].exit_reason, "STOP")
        self.assertLess(result.trades[0].net_pnl, 0)

    def test_end_position_is_marked_not_force_closed(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 104),
        ]
        sig = Signal("BTC", 0, "LONG", 90, 120)
        result = simulate_portfolio(bars, [sig], {}, 1000, self.config())
        self.assertEqual(len(result.trades), 0)
        self.assertEqual(len(result.open_positions), 1)
        self.assertGreater(result.equity_curve[-1][1], result.initial_cash)

    def test_fees_reduce_cash_and_equity(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
        ]
        sig = Signal("BTC", 0, "LONG", 90, 120)
        result = simulate_portfolio(bars, [sig], {}, 1000, self.config())
        self.assertLess(result.cash, 1000)
        self.assertGreater(result.fees_paid, 0)

    def test_duplicate_candle_timestamps_rejected(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 0, 100, 101, 99, 100),
        ]
        with self.assertRaises(ValueError):
            simulate_portfolio(bars, [], {}, 1000, self.config())

    def test_daily_entry_cap_is_portfolio_wide(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
            Candle("ETH", 0, 50, 51, 49, 50),
            Candle("ETH", 900000, 50, 51, 49, 50),
        ]
        signals = [
            Signal("BTC", 0, "LONG", 90, 120),
            Signal("ETH", 0, "LONG", 45, 60),
        ]
        result = simulate_portfolio(
            bars, signals, {}, 1000,
            self.config(max_entries_per_utc_day=1),
        )
        self.assertEqual(len(result.open_positions), 1)
        self.assertEqual(len(result.rejected_signals), 1)
        self.assertEqual(result.rejected_signals[0][1], "DAILY_ENTRY_LIMIT")


if __name__ == "__main__":
    unittest.main()
