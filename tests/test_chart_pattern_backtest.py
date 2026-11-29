import unittest
from types import SimpleNamespace
from research.chart_pattern_detectors import Candle
from research.chart_pattern_backtest import simulate_signal

def bars(rows):
    return [Candle(i * 3_600_000, *row) for i, row in enumerate(rows)]

class MarkPriceExecutionTests(unittest.TestCase):
    def test_short_same_bar_stop_and_target_counts_stop_first(self):
        trade = bars([(100,101,99,100,10), (100,101,99,100,10), (100,101,99,100,10)])
        mark = bars([(100,101,99,100,0), (100,112,88,100,0), (100,101,99,100,0)])
        signal = SimpleNamespace(direction="SHORT", entry_index=1, signal_index=0, invalidation=110)
        result = simulate_signal(signal, trade, mark, {}, 3, 0.0)
        self.assertEqual(result["exit_reason"], "STOP_BOTH_TOUCHED")
        self.assertEqual(result["exit_mark_price"], 110)

    def test_long_gap_through_stop_exits_at_mark_open(self):
        trade = bars([(100,101,99,100,10), (100,101,99,100,10), (100,101,99,100,10)])
        mark = bars([(100,101,99,100,0), (100,101,99,100,0), (90,95,85,90,0)])
        signal = SimpleNamespace(direction="LONG", entry_index=1, signal_index=0, invalidation=95)
        result = simulate_signal(signal, trade, mark, {}, 3, 0.0)
        self.assertEqual(result["exit_reason"], "STOP_GAP")
        self.assertEqual(result["exit_mark_price"], 90)

    def test_short_target_trigger_uses_mark_price_not_trade_price(self):
        trade = bars([(100,101,99,100,10), (100,101,99,100,10), (100,101,99,100,10)])
        mark = bars([(100,101,99,100,0), (100,105,95,100,0), (90,95,75,90,0)])
        signal = SimpleNamespace(direction="SHORT", entry_index=1, signal_index=0, invalidation=110)
        result = simulate_signal(signal, trade, mark, {}, 3, 0.0)
        self.assertEqual(result["exit_reason"], "TARGET")
        self.assertEqual(result["exit_mark_price"], 80)

    def test_funding_only_charged_at_exact_settlement_while_open(self):
        trade = bars([(100,101,99,100,10), (100,101,99,100,10), (100,101,99,100,10)])
        mark = bars([(100,101,99,100,0), (100,105,95,100,0), (100,101,99,100,0)])
        signal = SimpleNamespace(direction="LONG", entry_index=1, signal_index=0, invalidation=90)
        settlement = 2 * 3_600_000
        result = simulate_signal(signal, trade, mark, {settlement: 0.001}, 3, 0.0)
        self.assertEqual(result["funding_events"], 1)
        self.assertAlmostEqual(result["funding_cost_per_unit"], 0.1)

if __name__ == "__main__":
    unittest.main()
