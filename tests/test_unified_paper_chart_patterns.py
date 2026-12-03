import unittest
from unittest.mock import patch

from research.unified_paper_simulator.chart_pattern_detector import Signal
from research.unified_paper_simulator.chart_patterns import (
    CONFIGS, COST_SCENARIOS, FEE_PER_SIDE, ORDER_NOTIONAL_USDT,
    START_BALANCE_USDT, SYMBOLS, chart_pattern_configurations,
    chart_pattern_signal_candidates,
)


class ChartPatternResearchAdapterTests(unittest.TestCase):
    def candles(self, count=80):
        return [
            {"ts": i * 3_600_000, "open": 100.0, "high": 101.0,
             "low": 99.0, "close": 100.0, "volume": 10.0}
            for i in range(count)
        ]

    def test_five_frozen_candidates_and_account_assumptions_are_preserved(self):
        self.assertEqual(len(CONFIGS), 5)
        self.assertEqual(len(chart_pattern_configurations()), 5)
        self.assertEqual(START_BALANCE_USDT, 1000.0)
        self.assertEqual(ORDER_NOTIONAL_USDT, 10.0)
        self.assertEqual(FEE_PER_SIDE, 0.0005)
        self.assertEqual(COST_SCENARIOS, {"baseline": 0.0002, "stress": 0.001})
        self.assertEqual(len(SYMBOLS), 5)
        self.assertEqual(
            {x["id"] for x in CONFIGS},
            {"rounding_top_mark_1h", "ascending_wedge_mark_1h",
             "inverted_cup_mark_1h", "double_top_mark_1h",
             "double_bottom_trade_4h"},
        )

    def test_short_history_returns_empty_candidates(self):
        result = chart_pattern_signal_candidates(self.candles(20), "1H")
        self.assertEqual(set(result), {
            "rounding_top_mark_1h", "ascending_wedge_mark_1h",
            "inverted_cup_mark_1h", "double_top_mark_1h",
        })
        self.assertTrue(all(not signals for signals in result.values()))

    def test_candidate_maps_only_matching_pattern_and_direction(self):
        signal = Signal(
            "rounding_top", "SHORT", 78, 79, 90.0, 105.0, 2.0,
            (70, 74, 77), "test",
        )
        with patch(
            "research.unified_paper_simulator.chart_patterns.detect",
            return_value=[signal],
        ) as detector:
            result = chart_pattern_signal_candidates(self.candles(), "1H")
        detector.assert_called_once()
        self.assertEqual(len(result["rounding_top_mark_1h"]), 1)
        candidate = result["rounding_top_mark_1h"][0]
        self.assertEqual(candidate["stop_reference"], 105.0)
        self.assertEqual(candidate["target_r"], 2.0)
        self.assertEqual(candidate["entry_rule_source"], "FIRST_PUBLIC_TICKER_QUOTE_AFTER_SIGNAL")
        self.assertEqual(candidate["execution_status"], "SIGNAL_ADAPTER_ONLY_EXECUTION_PENDING")
        self.assertEqual(result["ascending_wedge_mark_1h"], [])

    def test_four_hour_candidate_is_not_mixed_into_one_hour_set(self):
        result = chart_pattern_signal_candidates(self.candles(), "4H")
        self.assertEqual(list(result), ["double_bottom_trade_4h"])

    def test_rejects_non_chronological_candles(self):
        bars = self.candles()
        bars[10]["ts"] = bars[9]["ts"]
        with self.assertRaises(ValueError):
            chart_pattern_signal_candidates(bars, "1H")


if __name__ == "__main__":
    unittest.main()
