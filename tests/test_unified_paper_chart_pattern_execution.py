import unittest
from unittest.mock import patch

from research.unified_paper_simulator.chart_pattern_execution import (
    _exit_on_candle, _fill, _funding, chart_pattern_account_metrics,
    fresh_chart_pattern_account, process_chart_pattern_account,
)
from research.unified_paper_simulator.chart_patterns import CONFIGS, SYMBOLS


class ChartPatternExecutionTests(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(CONFIGS[0])
        self.account = fresh_chart_pattern_account(self.cfg["id"], "baseline")
        self.symbol = SYMBOLS[0]

    def test_separate_scenario_accounts_start_independently(self):
        a = fresh_chart_pattern_account(self.cfg["id"], "baseline")
        b = fresh_chart_pattern_account(self.cfg["id"], "stress")
        a["balance_usdt"] -= 5
        self.assertEqual(b["balance_usdt"], 1000)
        self.assertEqual(a["mode"], "PAPER_ONLY_NO_ORDERS")

    def test_entry_and_exit_fill_costs_are_adverse(self):
        self.assertGreater(_fill(100, "LONG", True, .001), 100)
        self.assertLess(_fill(100, "SHORT", True, .001), 100)
        self.assertLess(_fill(100, "LONG", False, .001), 100)
        self.assertGreater(_fill(100, "SHORT", False, .001), 100)

    def test_gap_and_both_touched_exit_rules(self):
        short = {"direction": "SHORT", "stop": 105, "target": 90}
        self.assertEqual(_exit_on_candle(short, {
            "open": 107, "high": 108, "low": 106, "close": 107
        }), (107.0, "STOP_GAP"))
        self.assertEqual(_exit_on_candle(short, {
            "open": 100, "high": 106, "low": 89, "close": 100
        }), (105, "STOP_BOTH_TOUCHED"))
        long = {"direction": "LONG", "stop": 95, "target": 110}
        self.assertEqual(_exit_on_candle(long, {
            "open": 100, "high": 111, "low": 94, "close": 105
        }), (95, "STOP_BOTH_TOUCHED"))

    def test_funding_direction_and_ambiguous_minute(self):
        long = {"direction": "LONG", "quantity": 1, "last_funding_time": 0,
                "entry_ts": 1, "funding_usdt": 0}
        short = dict(long, direction="SHORT")
        rows = [{"ts": 30_000, "rate": .001}]
        mark = {"open": 100}
        _funding(long, rows, mark, 0, 60_000, None)
        _funding(short, rows, mark, 0, 60_000, None)
        self.assertAlmostEqual(long["funding_usdt"], -.1)
        self.assertAlmostEqual(short["funding_usdt"], .1)

    def test_missing_old_cursor_is_safe_only_when_account_is_flat(self):
        bars = [{"ts": 60000, "open": 100, "high": 101, "low": 99, "close": 100}]
        book = self.account["symbols"][self.symbol]
        book["last_trigger_candle"] = 0
        with patch(
            "research.unified_paper_simulator.chart_pattern_execution.chart_pattern_signal_candidates",
            return_value={self.cfg["id"]: []},
        ):
            process_chart_pattern_account(
                self.account, self.cfg, self.symbol,
                [{"ts": 0, "open": 100, "high": 101, "low": 99, "close": 100}],
                bars, bars, [], {"price": 100.0, "ts": 120000},
            )
        self.assertEqual(book["last_trigger_candle"], 60000)

    def test_missing_old_cursor_with_open_position_fails_closed(self):
        book = self.account["symbols"][self.symbol]
        book["last_trigger_candle"] = 0
        book["position"] = {
            "direction": "LONG", "entry_ts": 1, "entry_fill": 100.0,
            "quantity": 0.1, "stop": 95.0, "target": 110.0,
            "entry_fee": 0.005, "funding_usdt": 0.0, "last_funding_time": 1,
        }
        bars = [{"ts": 60000, "open": 100, "high": 101, "low": 99, "close": 100}]
        with self.assertRaisesRegex(ValueError, "open position"):
            process_chart_pattern_account(
                self.account, self.cfg, self.symbol,
                [{"ts": 0, "open": 100, "high": 101, "low": 99, "close": 100}],
                bars, bars, [], {"price": 100.0, "ts": 120000},
            )

    def test_missing_old_signal_cursor_resumes_without_resetting_open_position(self):
        book = self.account["symbols"][self.symbol]
        book["last_processed_candle"] = 0
        book["last_trigger_candle"] = 120_000
        book["position"] = {
            "direction": "LONG", "entry_ts": 1, "entry_fill": 100.0,
            "quantity": 0.1, "stop": 95.0, "target": 110.0,
            "entry_fee": 0.005, "funding_usdt": 0.0, "last_funding_time": 1,
        }
        signal_bars = [
            {"ts": 3_600_000, "open": 100, "high": 101, "low": 99, "close": 100},
            {"ts": 7_200_000, "open": 100, "high": 101, "low": 99, "close": 100},
        ]
        trigger = [{"ts": 120_000, "open": 100, "high": 101, "low": 99, "close": 100}]
        with patch(
            "research.unified_paper_simulator.chart_pattern_execution.chart_pattern_signal_candidates",
            return_value={self.cfg["id"]: []},
        ):
            process_chart_pattern_account(
                self.account, self.cfg, self.symbol, signal_bars, trigger, trigger, [],
                {"price": 100.0, "ts": 10_860_000},
            )
        self.assertEqual(book["last_processed_candle"], 7_200_000)
        self.assertIsNotNone(book["position"])

    def test_metrics_include_floating_and_equity(self):
        book = self.account["symbols"][self.symbol]
        book["position"] = {
            "direction": "LONG", "entry_fill": 100, "quantity": .1,
            "stop": 95, "target": 110, "funding_usdt": 0, "entry_fee": .005,
        }
        metrics = chart_pattern_account_metrics(self.account, {self.symbol: 101})
        self.assertEqual(metrics["closed_trades"], 0)
        self.assertEqual(len(metrics["open_positions"]), 1)
        self.assertAlmostEqual(
            metrics["equity_estimate_usdt"],
            metrics["balance_usdt"] + metrics["unrealized_pnl_usdt_estimate"],
        )

    def test_process_opens_at_ticker_and_uses_signal_stop(self):
        bars = [{"ts": i * 3_600_000, "open": 100, "high": 101,
                 "low": 99, "close": 100, "volume": 1} for i in range(80)]
        trigger = [{"ts": 80 * 3_600_000, "open": 100, "high": 101,
                    "low": 99, "close": 100}]
        signal = {"strategy_id": self.cfg["id"], "signal_index": 79,
                  "stop_reference": 105.0, "direction": "SHORT"}
        with patch(
            "research.unified_paper_simulator.chart_pattern_execution.chart_pattern_signal_candidates",
            return_value={self.cfg["id"]: [signal]},
        ):
            process_chart_pattern_account(
                self.account, self.cfg, self.symbol, bars, trigger, trigger, [],
                {"price": 100.0, "ts": 80 * 3_600_000 + 60_000},
            )
        pos = self.account["symbols"][self.symbol]["position"]
        self.assertIsNotNone(pos)
        self.assertLess(pos["entry_fill"], 100.0)
        self.assertEqual(pos["stop"], 105.0)
        self.assertAlmostEqual(pos["target"], 90.0)
        self.assertEqual(pos["quantity"] * pos["entry_fill"], 10.0)


if __name__ == "__main__":
    unittest.main()
