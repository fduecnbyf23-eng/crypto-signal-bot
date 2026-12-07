import unittest

from research.chart_pattern_detectors import Candle

from chart_pattern_paper import (
    SAMPLE_VERSION,
    active_symbols,
    breakout_candle_quality,
    trend_allowed,
    volume_breakout_ok,
    ema,
    max_drawdown_r,
    merge_symbol_candidates,
    rsi,
)


class IndicatorTests(unittest.TestCase):
    def test_ema_requires_full_period(self):
        self.assertIsNone(ema([1.0, 2.0, 3.0], 4))

    def test_ema_uses_only_supplied_confirmed_values(self):
        self.assertAlmostEqual(ema([1.0, 2.0, 3.0, 4.0], 3), 3.0)

    def test_rsi_is_none_without_enough_closes(self):
        self.assertIsNone(rsi(list(range(14))))

    def test_rsi_is_100_for_only_gains(self):
        self.assertEqual(rsi(list(range(16))), 100.0)


class BreakoutFilterTests(unittest.TestCase):
    def candle(self, open_price, high, low, close, volume=100.0, ts=0):
        return Candle(ts, open_price, high, low, close, volume)

    def test_volume_average_excludes_breakout_candle(self):
        bars = [self.candle(10, 11, 9, 10, 100, i) for i in range(20)]
        bars.append(self.candle(10, 12, 9, 11.8, 151, 20))
        self.assertTrue(volume_breakout_ok(bars, 20))

    def test_volume_filter_requires_twenty_previous_bars(self):
        bars = [self.candle(10, 11, 9, 10, 100, i) for i in range(20)]
        self.assertFalse(volume_breakout_ok(bars, 19))

    def test_breakout_body_must_be_large_and_directional(self):
        bullish = self.candle(10, 12, 9, 11.9)
        bearish = self.candle(11.9, 12, 9, 10)
        weak = self.candle(10, 12, 9, 10.5)
        self.assertTrue(breakout_candle_quality(bullish, "LONG"))
        self.assertFalse(breakout_candle_quality(bullish, "SHORT"))
        self.assertTrue(breakout_candle_quality(bearish, "SHORT"))
        self.assertFalse(breakout_candle_quality(weak, "LONG"))

    def test_4h_ema_filter_is_symmetric(self):
        self.assertTrue(trend_allowed("LONG", 101, 100))
        self.assertFalse(trend_allowed("LONG", 99, 100))
        self.assertTrue(trend_allowed("SHORT", 99, 100))
        self.assertFalse(trend_allowed("SHORT", 101, 100))


class CandidateRankingTests(unittest.TestCase):
    def candidate(self, symbol, timeframe, entry_ts, pattern, entry):
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "direction": "SHORT",
            "entry_ts": entry_ts,
            "signal_ts": entry_ts - 1,
            "entry": entry,
            "stop": entry + 2,
            "target": entry - 4,
            "risk": 2,
            "pattern": pattern,
            "key": f"{symbol}|{timeframe}|{pattern}",
        }

    def test_4h_parameters_win_and_same_entry_patterns_merge(self):
        rows = [
            self.candidate("ETH-USDT-SWAP", "1H", 1000, "double_top", 100),
            self.candidate("ETH-USDT-SWAP", "4H", 1000, "ascending_wedge", 101),
        ]
        merged = merge_symbol_candidates(rows)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["timeframe"], "4H")
        self.assertEqual(merged[0]["entry"], 101)
        self.assertEqual(set(merged[0]["patterns"]), {"double_top", "ascending_wedge"})
        self.assertEqual(set(merged[0]["source_timeframes"]), {"1H", "4H"})

    def test_different_entry_time_uses_higher_timeframe_without_false_merge(self):
        rows = [
            self.candidate("BTC-USDT-SWAP", "1H", 1000, "double_top", 100),
            self.candidate("BTC-USDT-SWAP", "4H", 2000, "ascending_wedge", 101),
        ]
        merged = merge_symbol_candidates(rows)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["timeframe"], "4H")
        self.assertEqual(merged[0]["patterns"], ["ascending_wedge"])

    def test_active_positions_are_counted_by_unique_symbol(self):
        history = [
            {"symbol": "ETH-USDT-SWAP", "status": "OPEN"},
            {"symbol": "ETH-USDT-SWAP", "status": "OPEN"},
            {"symbol": "BTC-USDT-SWAP", "status": "WIN"},
        ]
        self.assertEqual(active_symbols(history), {"ETH-USDT-SWAP"})

    def test_drawdown_uses_realized_r_in_exit_order(self):
        trades = [
            {"exit_ts": 1, "realized_r": 1.0},
            {"exit_ts": 2, "realized_r": -0.5},
            {"exit_ts": 3, "realized_r": -1.0},
        ]
        self.assertAlmostEqual(max_drawdown_r(trades), 1.5)


if __name__ == "__main__":
    unittest.main()
