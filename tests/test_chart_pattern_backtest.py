import unittest
from types import SimpleNamespace
from research.chart_pattern_detectors import Candle
from research.chart_pattern_backtest import simulate_signal

def bars(rows):
    return [Candle(i * 3_600_000, *row) for i, row in enumerate(rows)]

class MarkPriceExecutionTests(unittest.TestCase):
    def test_short_same_bar_stop_and_target_counts_stop_first(self):
        trade = bars([(100,101,99,100,10), (100,101,99,100,10), (100,101,99,100,10)])
        mark = bars([(100,101,99,100,0), (100,112,75,100,0), (100,101,99,100,0)])
        signal = SimpleNamespace(direction="SHORT", entry_index=1, signal_index=0, invalidation=110)
        result = simulate_signal(signal, trade, mark, mark, {}, 3, 0.0)
        self.assertEqual(result["exit_reason"], "STOP_BOTH_TOUCHED")
        self.assertEqual(result["exit_price"], 110)

    def test_long_gap_through_stop_exits_at_mark_open(self):
        trade = bars([(100,101,99,100,10), (100,101,99,100,10), (100,101,99,100,10)])
        mark = bars([(100,101,99,100,0), (100,101,99,100,0), (90,95,85,90,0)])
        signal = SimpleNamespace(direction="LONG", entry_index=1, signal_index=0, invalidation=95)
        result = simulate_signal(signal, trade, mark, mark, {}, 3, 0.0)
        self.assertEqual(result["exit_reason"], "STOP_GAP")
        self.assertEqual(result["exit_price"], 90)

    def test_short_target_trigger_uses_mark_price_not_trade_price(self):
        trade = bars([(100,101,99,100,10), (100,101,99,100,10), (100,101,99,100,10)])
        mark = bars([(100,101,99,100,0), (100,105,95,100,0), (90,95,75,90,0)])
        signal = SimpleNamespace(direction="SHORT", entry_index=1, signal_index=0, invalidation=110)
        result = simulate_signal(signal, trade, mark, mark, {}, 3, 0.0)
        self.assertEqual(result["exit_reason"], "TARGET")
        self.assertEqual(result["exit_price"], 80)

    def test_funding_timestamp_one_second_after_candle_boundary_maps_to_containing_mark_candle(self):
        signal = SimpleNamespace(direction="LONG", entry_index=1, signal_index=0, invalidation=90)
        for step in (3_600_000, 14_400_000):
            with self.subTest(bar_ms=step):
                entry = [Candle(i * step, 100, 101, 99, 100, 10) for i in range(4)]
                mark = [Candle(i * step, 100, 101, 99, 100, 0) for i in range(4)]
                settlement = 2 * step + 1_000
                result = simulate_signal(signal, entry, mark, mark, {settlement: 0.001}, 4, 0.0)
                self.assertEqual(result["funding_events"], 1)
                self.assertAlmostEqual(result["funding_cost_per_unit"], 0.1)

    def test_funding_one_second_after_boundary_is_conservatively_charged_for_intrabar_exit(self):
        step = 3_600_000
        entry = [Candle(i * step, 100, 101, 99, 100, 10) for i in range(4)]
        mark = [
            Candle(0, 100, 101, 99, 100, 0),
            Candle(step, 100, 101, 99, 100, 0),
            Candle(2*step, 100, 101, 75, 80, 0),
            Candle(3*step, 80, 81, 79, 80, 0),
        ]
        signal = SimpleNamespace(direction="SHORT", entry_index=1, signal_index=0, invalidation=110)
        settlement = 2*step + 1_000
        result = simulate_signal(signal, entry, mark, mark, {settlement: 0.001}, 4, 0.0)
        self.assertEqual(result["exit_reason"], "TARGET")
        self.assertEqual(result["funding_events"], 1)
        self.assertEqual(result["funding_ambiguous_events"], 1)
        self.assertAlmostEqual(result["funding_cost_per_unit"], -0.1)

    def test_funding_at_exact_exit_candle_boundary_is_not_charged(self):
        step = 3_600_000
        entry = [Candle(i * step, 100, 101, 99, 100, 10) for i in range(3)]
        mark = [Candle(i * step, 100, 101, 99, 100, 0) for i in range(3)]
        signal = SimpleNamespace(direction="LONG", entry_index=1, signal_index=0, invalidation=90)
        settlement = 3 * step  # exact close of the final available candle; no next Mark candle
        result = simulate_signal(signal, entry, mark, mark, {settlement: 0.001}, 3, 0.0)
        self.assertEqual(result["exit_reason"], "SEGMENT_END")
        self.assertEqual(result["funding_events"], 0)
        self.assertAlmostEqual(result["funding_cost_per_unit"], 0.0)

    def test_funding_one_second_after_boundary_is_not_charged_after_gap_exit_at_open(self):
        step = 3_600_000
        entry = [Candle(i * step, 100, 101, 99, 100, 10) for i in range(4)]
        mark = [
            Candle(0, 100, 101, 99, 100, 0),
            Candle(step, 100, 101, 99, 100, 0),
            Candle(2*step, 120, 121, 119, 120, 0),
            Candle(3*step, 120, 121, 119, 120, 0),
        ]
        signal = SimpleNamespace(direction="SHORT", entry_index=1, signal_index=0, invalidation=110)
        settlement = 2*step + 1_000
        result = simulate_signal(signal, entry, mark, mark, {settlement: 0.001}, 4, 0.0)
        self.assertEqual(result["exit_reason"], "STOP_GAP")
        self.assertEqual(result["funding_events"], 0)

if __name__ == "__main__":
    unittest.main()
