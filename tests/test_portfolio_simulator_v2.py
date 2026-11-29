import unittest

from research.backtest_engine_v2 import FundingEvent
from research.portfolio_simulator_v2 import (
    Candle, MarkPriceCandle, Signal, SimConfig, simulate_portfolio,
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


    def test_gap_through_stop_fills_at_worse_open(self):
        bars = [Candle("BTC", 0, 100, 101, 99, 100),
                Candle("BTC", 900000, 100, 105, 95, 102),
                Candle("BTC", 1800000, 85, 90, 80, 86)]
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], {}, 1000, self.config())
        self.assertEqual(len(result.trades), 1)
        self.assertEqual(result.trades[0].exit_price, 85)

    def test_funding_inside_holding_interval_is_accounted(self):
        bars = [Candle("BTC", 0, 100, 101, 99, 100),
                Candle("BTC", 900000, 100, 105, 95, 102),
                Candle("BTC", 1800000, 102, 105, 100, 103)]
        funding = {"BTC": [FundingEvent(1350000, 0.001, mark_price=100)]}
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], funding, 1000, self.config())
        self.assertAlmostEqual(result.funding_cashflow, -0.1)
        self.assertEqual(len(result.open_positions), 1)

    def test_funding_at_exit_timestamp_is_flagged_not_guessed(self):
        bars = [Candle("BTC", 0, 100, 101, 99, 100),
                Candle("BTC", 900000, 100, 105, 95, 102),
                Candle("BTC", 1800000, 89, 95, 85, 90)]
        funding = {"BTC": [FundingEvent(1800000, 0.001)]}
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], funding, 1000, self.config())
        self.assertIn(("BTC", 1800000), result.ambiguous_funding)
        self.assertAlmostEqual(result.funding_cashflow, 0.0)

    def test_gross_portfolio_exposure_cap_rejects_extra_entry(self):
        bars = [Candle("BTC", 0, 100, 101, 99, 100),
                Candle("ETH", 0, 100, 101, 99, 100),
                Candle("BTC", 900000, 100, 101, 99, 100),
                Candle("ETH", 900000, 100, 101, 99, 100)]
        signals = [Signal("BTC", 0, "LONG", 90, 120),
                   Signal("ETH", 0, "LONG", 90, 120)]
        result = simulate_portfolio(
            bars, signals, {}, 1000,
            self.config(max_gross_notional_usdt=100, max_notional_usdt=1000))
        self.assertEqual(len(result.open_positions), 1)
        self.assertEqual(result.rejected_signals[0][1], "GROSS_EXPOSURE_LIMIT")


    def test_total_portfolio_risk_cap_rejects_second_position(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("ETH", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
            Candle("ETH", 900000, 100, 101, 99, 100),
        ]
        signals = [
            Signal("BTC", 0, "LONG", 90, 120),
            Signal("ETH", 0, "LONG", 90, 120),
        ]
        result = simulate_portfolio(
            bars, signals, {}, 1000,
            self.config(max_total_risk_fraction=0.01),
        )
        self.assertEqual(len(result.open_positions), 1)
        self.assertEqual(result.rejected_signals[0][1], "TOTAL_RISK_LIMIT")

    def test_correlated_group_exposure_cap_rejects_second_position(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("ETH", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
            Candle("ETH", 900000, 100, 101, 99, 100),
        ]
        signals = [
            Signal("BTC", 0, "LONG", 90, 120),
            Signal("ETH", 0, "LONG", 90, 120),
        ]
        result = simulate_portfolio(
            bars, signals, {}, 1000,
            self.config(
                max_group_gross_notional_usdt=100,
                symbol_groups={"BTC": "large-cap", "ETH": "large-cap"},
            ),
        )
        self.assertEqual(len(result.open_positions), 1)
        self.assertEqual(
            result.rejected_signals[0][1], "CORRELATED_GROUP_EXPOSURE_LIMIT"
        )

    def test_unmatched_signal_timestamp_is_reported_not_silently_ignored(self):
        bars = [Candle("BTC", 0, 100, 101, 99, 100)]
        result = simulate_portfolio(
            bars, [Signal("BTC", 123, "LONG", 90, 120)], {}, 1000, self.config()
        )
        self.assertEqual(len(result.rejected_signals), 1)
        self.assertEqual(result.rejected_signals[0][1], "SIGNAL_TIMESTAMP_NOT_FOUND")

    def test_repeated_simulation_is_deterministic(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 104),
            Candle("BTC", 1800000, 104, 112, 101, 110),
        ]
        signals = [Signal("BTC", 0, "LONG", 90, 110)]
        first = simulate_portfolio(bars, signals, {}, 1000, self.config())
        second = simulate_portfolio(bars, signals, {}, 1000, self.config())
        self.assertEqual(first.cash, second.cash)
        self.assertEqual(first.equity_curve, second.equity_curve)
        self.assertEqual(first.trades, second.trades)
        self.assertEqual(first.open_positions, second.open_positions)

    def test_duplicate_funding_timestamps_are_rejected(self):
        bars = [Candle("BTC", 0, 100, 101, 99, 100)]
        funding = {"BTC": [
            FundingEvent(100, 0.001, mark_price=100),
            FundingEvent(100, 0.002, mark_price=101),
        ]}
        with self.assertRaisesRegex(ValueError, "duplicate funding timestamp"):
            simulate_portfolio(bars, [], funding, 1000, self.config())

    def test_funding_without_settlement_mark_is_flagged_and_excluded(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
            Candle("BTC", 1800000, 102, 105, 100, 104),
        ]
        funding = {"BTC": [FundingEvent(1350000, 0.001)]}
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], funding, 1000, self.config()
        )
        self.assertIn(("BTC", 1350000), result.ambiguous_funding)
        self.assertAlmostEqual(result.funding_cashflow, 0.0)



    def test_funding_before_exit_candle_open_is_charged_even_if_bar_stops_out(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
            Candle("BTC", 1800000, 89, 95, 85, 90),
        ]
        funding = {"BTC": [FundingEvent(1350000, 0.001, mark_price=110)]}
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], funding, 1000, self.config()
        )
        self.assertEqual(len(result.trades), 1)
        self.assertAlmostEqual(result.funding_cashflow, -0.11)
        self.assertNotIn(("BTC", 1350000), result.ambiguous_funding)
        self.assertAlmostEqual(result.trades[0].funding, -0.11)

    def test_stop_equal_to_entry_fill_is_rejected_without_crashing(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
        ]
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 100, 120)], {}, 1000, self.config()
        )
        self.assertEqual(len(result.open_positions), 0)
        self.assertEqual(
            result.rejected_signals[0][1], "INVALID_STOP_OR_TARGET_RELATIVE_TO_FILL"
        )

    def test_duplicate_signals_for_same_symbol_and_bar_are_rejected(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
        ]
        signals = [
            Signal("BTC", 0, "LONG", 90, 120),
            Signal("BTC", 0, "LONG", 91, 121),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate signal"):
            simulate_portfolio(bars, signals, {}, 1000, self.config())

    def test_same_timestamp_multi_symbol_processing_is_input_order_independent(self):
        bars = [
            Candle("ETH", 0, 100, 101, 99, 100),
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("ETH", 900000, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
        ]
        signals = [
            Signal("ETH", 0, "LONG", 90, 120),
            Signal("BTC", 0, "LONG", 90, 120),
        ]
        config = self.config(
            max_total_risk_fraction=0.01,
            max_notional_usdt=1000,
            max_gross_notional_usdt=1000,
        )
        first = simulate_portfolio(bars, signals, {}, 1000, config)
        second = simulate_portfolio(list(reversed(bars)), list(reversed(signals)), {}, 1000, config)
        self.assertEqual(
            sorted(p.symbol for p in first.open_positions),
            sorted(p.symbol for p in second.open_positions),
        )
        self.assertEqual(first.cash, second.cash)



    def test_funding_inside_final_open_position_candle_is_accounted(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
            Candle("BTC", 1800000, 102, 105, 100, 104),
        ]
        funding = {"BTC": [FundingEvent(2250000, 0.001, mark_price=110)]}
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], funding, 1000,
            self.config(expected_interval_ms=900000),
        )
        self.assertEqual(len(result.open_positions), 1)
        self.assertAlmostEqual(result.funding_cashflow, -0.11)
        self.assertAlmostEqual(result.cash, 999.79)
        self.assertAlmostEqual(result.equity_curve[-1][1], 1003.79)

    def test_final_bar_funding_without_interval_is_flagged_ambiguous(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
        ]
        funding = {"BTC": [FundingEvent(1350000, 0.001, mark_price=110)]}
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], funding, 1000, self.config()
        )
        self.assertIn(("BTC", 1350000), result.ambiguous_funding)
        self.assertAlmostEqual(result.funding_cashflow, 0.0)



    def test_initial_margin_is_reserved_but_remains_in_equity(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
        ]
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 50, 150)], {}, 1000,
            self.config(risk_fraction=0.1, max_total_risk_fraction=0.2,
                        max_notional_usdt=1000, max_gross_notional_usdt=1000,
                        fee_rate=0.001, slippage_rate=0, max_leverage=1),
        )
        self.assertEqual(len(result.open_positions), 1)
        pos = result.open_positions[0]
        self.assertAlmostEqual(pos.initial_margin_usdt, 200.0)
        self.assertAlmostEqual(result.reserved_margin_usdt, 200.0)
        self.assertAlmostEqual(result.available_cash_usdt, 799.8)
        self.assertAlmostEqual(result.equity_curve[-1][1], 999.8)

    def test_available_margin_prevents_reusing_same_collateral(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("ETH", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
            Candle("ETH", 900000, 100, 101, 99, 100),
        ]
        signals = [
            Signal("BTC", 0, "LONG", 50, 150),
            Signal("ETH", 0, "LONG", 50, 150),
        ]
        result = simulate_portfolio(
            bars, signals, {}, 100,
            self.config(risk_fraction=0.5, max_total_risk_fraction=0.9,
                        max_notional_usdt=1000, max_gross_notional_usdt=2000,
                        max_concurrent_positions=3, fee_rate=0.001,
                        slippage_rate=0, max_leverage=1),
        )
        self.assertEqual(len(result.open_positions), 1)
        self.assertEqual(result.rejected_signals[0][1], "INSUFFICIENT_AVAILABLE_MARGIN")
        self.assertLessEqual(result.reserved_margin_usdt, 100)
        self.assertGreaterEqual(result.available_cash_usdt, -1e-8)

    def test_leverage_changes_required_initial_margin_not_position_equity(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
        ]
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 50, 150)], {}, 100,
            self.config(risk_fraction=0.5, max_total_risk_fraction=0.9,
                        max_notional_usdt=1000, max_gross_notional_usdt=1000,
                        fee_rate=0.001, slippage_rate=0, max_leverage=2),
        )
        self.assertEqual(len(result.open_positions), 1)
        p = result.open_positions[0]
        self.assertAlmostEqual(p.entry_price * p.quantity, 100.0)
        self.assertAlmostEqual(p.initial_margin_usdt, p.entry_price * p.quantity / 2)
        self.assertAlmostEqual(result.available_cash_usdt, 49.9)
        self.assertAlmostEqual(result.equity_curve[-1][1], 99.9)

    def test_margin_is_released_when_position_closes(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
            Candle("BTC", 1800000, 89, 95, 85, 90),
        ]
        result = simulate_portfolio(
            bars, [Signal("BTC", 0, "LONG", 90, 120)], {}, 1000,
            self.config(risk_fraction=0.01, max_total_risk_fraction=0.03,
                        max_notional_usdt=1000, max_gross_notional_usdt=1000,
                        fee_rate=0.001, slippage_rate=0),
        )
        self.assertEqual(len(result.trades), 1)
        self.assertEqual(len(result.open_positions), 0)
        self.assertAlmostEqual(result.reserved_margin_usdt, 0.0)
        self.assertAlmostEqual(result.available_cash_usdt, result.cash)

    def test_invalid_leverage_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "max_leverage"):
            self.config(max_leverage=0.5).validate()



    def test_unrealized_loss_reduces_available_collateral_before_new_entry(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("ETH", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
            Candle("ETH", 900000, 100, 101, 99, 100),
            Candle("BTC", 1800000, 50, 55, 45, 50),
            Candle("ETH", 1800000, 100, 101, 99, 100),
        ]
        signals = [
            Signal("BTC", 0, "LONG", 40, 150),
            Signal("ETH", 900000, "LONG", 90, 120),
        ]
        result = simulate_portfolio(
            bars, signals, {}, 200,
            self.config(risk_fraction=0.5, max_total_risk_fraction=0.9,
                        max_notional_usdt=1000, max_gross_notional_usdt=2000,
                        max_concurrent_positions=3, fee_rate=0.001,
                        slippage_rate=0, max_leverage=1),
        )
        self.assertEqual(len(result.open_positions), 1)
        self.assertEqual(result.open_positions[0].symbol, "BTC")
        self.assertEqual(result.rejected_signals[-1][1], "INSUFFICIENT_AVAILABLE_MARGIN")
        self.assertLess(result.available_collateral_usdt, 0)
        self.assertGreater(result.available_cash_usdt, result.available_collateral_usdt)



    def test_liquidation_model_is_explicitly_unavailable(self):
        bars = [Candle("BTC", 0, 100, 101, 99, 100)]
        result = simulate_portfolio(bars, [], {}, 1000, self.config())
        self.assertEqual(
            result.liquidation_model_status,
            "NOT_IMPLEMENTED_REQUIRES_MARK_PRICE_AND_TIER_DATA",
        )

    def test_requesting_liquidation_model_fails_closed(self):
        bars = [Candle("BTC", 0, 100, 101, 99, 100)]
        with self.assertRaisesRegex(ValueError, "liquidation model is not implemented"):
            simulate_portfolio(
                bars, [], {}, 1000, self.config(require_liquidation_model=True)
            )



    def test_separate_mark_close_controls_unrealized_equity(self):
        trade_bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 102, 99, 101),
        ]
        mark_bars = [
            MarkPriceCandle("BTC", 0, 100, 101, 99, 100),
            MarkPriceCandle("BTC", 900000, 100, 121, 99, 120),
        ]
        result = simulate_portfolio(
            trade_bars, [Signal("BTC", 0, "LONG", 90, 130)], {}, 1000,
            self.config(), mark_candles=mark_bars,
        )
        self.assertEqual(len(result.open_positions), 1)
        self.assertAlmostEqual(result.open_positions[0].entry_price, 100.0)
        self.assertAlmostEqual(result.equity_curve[-1][1], 1019.9)
        self.assertEqual(result.mark_price_data_status, "SEPARATE_MARK_PRICE_CANDLES")

    def test_trade_ohlc_controls_stops_and_targets_not_mark_ohlc(self):
        trade_bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 115, 95, 105),
        ]
        mark_bars = [
            MarkPriceCandle("BTC", 0, 100, 101, 99, 100),
            MarkPriceCandle("BTC", 900000, 100, 130, 70, 100),
        ]
        result = simulate_portfolio(
            trade_bars, [Signal("BTC", 0, "LONG", 90, 120)], {}, 1000,
            self.config(), mark_candles=mark_bars,
        )
        self.assertEqual(len(result.trades), 0)
        self.assertEqual(len(result.open_positions), 1)

    def test_mark_price_timestamps_must_exactly_match_trade_candles(self):
        trade_bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
        ]
        mark_bars = [MarkPriceCandle("BTC", 0, 100, 101, 99, 100)]
        with self.assertRaisesRegex(ValueError, "timestamps must exactly match"):
            simulate_portfolio(
                trade_bars, [], {}, 1000, self.config(), mark_candles=mark_bars
            )

    def test_duplicate_mark_price_timestamps_are_rejected(self):
        trade_bars = [Candle("BTC", 0, 100, 101, 99, 100)]
        mark_bars = [
            MarkPriceCandle("BTC", 0, 100, 101, 99, 100),
            MarkPriceCandle("BTC", 0, 100, 101, 99, 100),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate mark-price candle"):
            simulate_portfolio(
                trade_bars, [], {}, 1000, self.config(), mark_candles=mark_bars
            )

    def test_mark_price_symbols_must_match_trade_price_symbols(self):
        trade_bars = [Candle("BTC", 0, 100, 101, 99, 100)]
        mark_bars = [MarkPriceCandle("ETH", 0, 100, 101, 99, 100)]
        with self.assertRaisesRegex(ValueError, "symbols must exactly match"):
            simulate_portfolio(
                trade_bars, [], {}, 1000, self.config(), mark_candles=mark_bars
            )

    def test_requiring_separate_mark_data_fails_closed_when_missing(self):
        trade_bars = [Candle("BTC", 0, 100, 101, 99, 100)]
        with self.assertRaisesRegex(ValueError, "mark-price candles are required"):
            simulate_portfolio(
                trade_bars, [], {}, 1000,
                self.config(require_mark_price_data=True),
            )

    def test_legacy_trade_price_marking_is_explicitly_reported(self):
        trade_bars = [Candle("BTC", 0, 100, 101, 99, 100)]
        result = simulate_portfolio(
            trade_bars, [], {}, 1000, self.config()
        )
        self.assertEqual(
            result.mark_price_data_status, "LEGACY_TRADE_PRICE_FALLBACK"
        )


    def test_all_symbols_use_event_mark_opens_for_same_timestamp_sizing(self):
        trade_bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("ETH", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 101, 99, 100),
            Candle("ETH", 900000, 100, 101, 99, 100),
        ]
        mark_bars = [
            MarkPriceCandle("BTC", 0, 100, 101, 99, 100),
            MarkPriceCandle("ETH", 0, 100, 101, 99, 100),
            MarkPriceCandle("BTC", 900000, 100, 151, 99, 150),
            MarkPriceCandle("ETH", 900000, 100, 101, 99, 100),
        ]
        signals = [
            Signal("BTC", 0, "LONG", 90, 200),
            Signal("ETH", 0, "LONG", 90, 120),
        ]
        result = simulate_portfolio(
            trade_bars, signals, {}, 1000,
            self.config(
                fee_rate=0, slippage_rate=0, max_total_risk_fraction=0.5,
                max_gross_notional_usdt=1000, max_notional_usdt=1000,
                max_concurrent_positions=3,
            ),
            mark_candles=mark_bars,
        )
        quantities = {p.symbol: p.quantity for p in result.open_positions}
        self.assertAlmostEqual(quantities["BTC"], 1.0)
        self.assertAlmostEqual(quantities["ETH"], 1.0)


    def test_strategy_can_discard_signals_while_position_open_or_on_exit_bar(self):
        bars = [
            Candle("BTC", 0, 100, 101, 99, 100),
            Candle("BTC", 900000, 100, 105, 99, 102),
            Candle("BTC", 1800000, 100, 105, 85, 90),
            Candle("BTC", 2700000, 100, 105, 99, 102),
            Candle("BTC", 3600000, 100, 105, 99, 102),
            Candle("BTC", 4500000, 100, 105, 99, 102),
        ]
        signals = [
            Signal("BTC", 0, "LONG", 90, 120),
            Signal("BTC", 900000, "LONG", 90, 120),
            Signal("BTC", 1800000, "LONG", 80, 120),
            Signal("BTC", 2700000, "LONG", 80, 120),
        ]
        result = simulate_portfolio(
            bars, signals, {}, 1000,
            self.config(discard_signals_while_position_open=True),
        )
        self.assertEqual(len(result.trades), 1)
        self.assertEqual(len(result.open_positions), 1)
        self.assertEqual(
            [reason for _, reason in result.rejected_signals],
            [
                "SIGNAL_WHILE_POSITION_OPEN_OR_EXITED",
                "SIGNAL_WHILE_POSITION_OPEN_OR_EXITED",
            ],
        )
        self.assertEqual(result.open_positions[0].entry_timestamp_ms, 3600000)


if __name__ == "__main__":
    unittest.main()
