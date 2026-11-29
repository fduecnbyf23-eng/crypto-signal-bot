import unittest

from research.chart_pattern_paper_simulator import (
    CONFIGS, COSTS, FEE_PER_SIDE, ORDER_USDT, START_BALANCE,
    adverse_fill, apply_funding, fresh_state, russian_balance_line,
)


class ChartPatternPaperSimulatorTests(unittest.TestCase):
    def test_only_five_frozen_candidates_are_enabled(self):
        self.assertEqual(len(CONFIGS), 5)
        expected = {
            ("rounding_top", "1H", "mark", "SHORT"),
            ("ascending_wedge", "1H", "mark", "SHORT"),
            ("inverted_cup_and_handle", "1H", "mark", "SHORT"),
            ("double_top", "1H", "mark", "SHORT"),
            ("double_bottom", "4H", "trade", "LONG"),
        }
        actual = {(x["pattern"], x["timeframe"], x["basis"], x["direction"]) for x in CONFIGS}
        self.assertEqual(actual, expected)

    def test_virtual_account_defaults(self):
        state = fresh_state()
        self.assertEqual(state["mode"], "PAPER_ONLY_NO_ORDERS")
        self.assertEqual(state["starting_balance_usdt"], 1000.0)
        self.assertEqual(state["order_size_usdt"], 10.0)
        self.assertEqual(len(state["accounts"]), 5)
        for strategy in state["accounts"].values():
            self.assertEqual(set(strategy), {"baseline", "stress"})
            for account in strategy.values():
                self.assertEqual(account["balance"], START_BALANCE)
                self.assertEqual(len(account["symbols"]), 5)

    def test_frozen_cost_assumptions(self):
        self.assertEqual(FEE_PER_SIDE, 0.0005)
        self.assertEqual(COSTS, {"baseline": 0.0002, "stress": 0.001})
        self.assertEqual(ORDER_USDT, 10.0)

    def test_adverse_slippage_direction(self):
        self.assertAlmostEqual(adverse_fill(100, "LONG", True, 0.001), 100.1)
        self.assertAlmostEqual(adverse_fill(100, "SHORT", True, 0.001), 99.9)
        self.assertAlmostEqual(adverse_fill(100, "LONG", False, 0.001), 99.9)
        self.assertAlmostEqual(adverse_fill(100, "SHORT", False, 0.001), 100.1)

    def test_funding_cashflow_long_pays_short_receives_positive_rate(self):
        funding = [{"ts": 8_000, "rate": 0.001}]
        long_position = {"direction": "LONG", "quantity": 0.1, "entry_ts": 1_000,
                         "last_funding_time": 1_000, "funding_usdt": 0.0}
        short_position = {"direction": "SHORT", "quantity": 0.1, "entry_ts": 1_000,
                          "last_funding_time": 1_000, "funding_usdt": 0.0}
        mark_bar = type("Bar", (), {"open": 1000.0})()
        apply_funding(long_position, funding, mark_bar, 8_000, 3_600, None)
        apply_funding(short_position, funding, mark_bar, 8_000, 3_600, None)
        self.assertAlmostEqual(long_position["funding_usdt"], -0.1)
        self.assertAlmostEqual(short_position["funding_usdt"], 0.1)

    def test_exit_candle_funding_is_conservative_but_gap_is_excluded(self):
        funding = [{"ts": 9_000, "rate": 0.001}]
        position = {"direction": "SHORT", "quantity": 0.1, "entry_ts": 1_000,
                    "last_funding_time": 1_000, "funding_usdt": 0.0}
        mark_bar = type("Bar", (), {"open": 1000.0})()
        apply_funding(position, funding, mark_bar, 8_000, 3_600, "STOP")
        self.assertAlmostEqual(position["funding_usdt"], 0.1)
        gap_position = {"direction": "SHORT", "quantity": 0.1, "entry_ts": 1_000,
                        "last_funding_time": 1_000, "funding_usdt": 0.0}
        apply_funding(gap_position, funding, mark_bar, 8_000, 3_600, "STOP_GAP")
        self.assertEqual(gap_position["funding_usdt"], 0.0)

    def test_balance_line_has_correct_thousand_wording(self):
        self.assertEqual(russian_balance_line(1000.0), "ИТОГ: 1,000.00 USDT (одна тысяча долларов)")
        self.assertIn("одна тысяча", russian_balance_line(1000.25))
        self.assertIn("долларов", russian_balance_line(1000.25))


if __name__ == "__main__":
    unittest.main()
