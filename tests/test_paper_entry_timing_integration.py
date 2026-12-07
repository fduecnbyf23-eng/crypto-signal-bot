import unittest
from types import SimpleNamespace
from unittest.mock import patch

from chart_pattern_paper import collect_candidates
from indicator_futures_paper import BAR_MS, _candidate, STRATEGY_VARIANTS
from research.chart_pattern_detectors import Candle
from research.utbot_ema200_paper import materialize_pending_entry


class IndicatorCandidateTimingTests(unittest.TestCase):
    def make_candidate(self, now_ms):
        current_ts = 1_000_000
        candles_15m = [
            {"ts": current_ts - (219 - i) * BAR_MS, "close": 101.0,
             "high": 102.0, "low": 100.0}
            for i in range(220)
        ]
        candles_15m[-1]["ts"] = current_ts
        candles_1h = [{"close": 101.0} for _ in range(220)]
        entry_ts = current_ts + BAR_MS
        raw_15m = [{"ts": entry_ts, "open": 101.0, "confirm": "0"}]

        macd = [0.0] * 220
        signal = [0.5] * 220
        macd[-2] = 0.0
        macd[-1] = 1.0
        ema_15m = [100.0] * 220
        ema_50_1h = [100.0] * 220
        ema_200_1h = [99.0] * 220
        adx = [24.0] * 220
        adx[-1] = 25.0
        with patch("indicator_futures_paper._ema_series",
                   side_effect=[ema_15m, ema_50_1h, ema_200_1h]), \
             patch("indicator_futures_paper._rsi_series", return_value=[55.0] * 220), \
             patch("indicator_futures_paper._atr_series", return_value=[1.0] * 220), \
             patch("indicator_futures_paper._adx_series", return_value=adx), \
             patch("indicator_futures_paper._macd_series", return_value=(macd, signal)):
            return _candidate(
                "BTC-USDT-SWAP", candles_15m, raw_15m, candles_1h,
                variant=STRATEGY_VARIANTS[0], now_ms=now_ms,
            )

    def test_expired_candidate_is_returned_as_missed(self):
        trade = self.make_candidate(1_000_000 + BAR_MS + 60_001)
        self.assertEqual(trade["status"], "MISSED")
        self.assertEqual(trade["delay_sec"], 60.001)
        self.assertEqual(trade["missed_reason"], "ENTRY_WINDOW_EXPIRED")
        self.assertNotIn("entry_price", trade)

    def test_exact_60_second_boundary_is_open(self):
        trade = self.make_candidate(1_000_000 + BAR_MS + 60_000)
        self.assertEqual(trade["status"], "PENDING")
        self.assertEqual(trade["entry_price"], 101.0)

    def test_future_entry_is_waiting(self):
        trade = self.make_candidate(1_000_000 + BAR_MS - 1)
        self.assertEqual(trade["status"], "WAITING")
        self.assertEqual(trade["delay_sec"], -0.001)


class UTBotPendingEntryTimingTests(unittest.TestCase):
    def make_pending(self):
        return {
            "symbol": "BTC-USDT",
            "direction": "BUY",
            "signal_bar": 40_000,
            "expected_entry_bar": 100_000,
            "ema200": 100.0,
            "signal_close": 101.0,
            "atr14": 1.0,
            "rsi14": 55.0,
            "body_atr": 0.5,
        }

    def test_expired_pending_is_recorded_and_cleared_even_without_candle(self):
        state = {"pending_entries": [self.make_pending()]}
        history = []
        materialize_pending_entry(state, history, {}, 160_001)
        self.assertEqual(state["pending_entries"], [])
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "MISSED")
        self.assertEqual(history[0]["delay_sec"], 60.001)
        self.assertEqual(history[0]["missed_reason"], "ENTRY_WINDOW_EXPIRED")

    def test_future_entry_remains_pending(self):
        state = {"pending_entries": [self.make_pending()]}
        history = []
        materialize_pending_entry(state, history, {}, 99_999)
        self.assertEqual(len(state["pending_entries"]), 1)
        self.assertEqual(history, [])

    def test_entry_at_60_seconds_uses_live_candle_open(self):
        state = {"pending_entries": [self.make_pending()]}
        history = []
        candles = {"BTC-USDT": [{
            "ts": 100_000, "open": 101.25, "confirmed": False,
        }]}
        materialize_pending_entry(state, history, candles, 160_000)
        self.assertEqual(state["pending_entries"], [])
        self.assertEqual(history[0]["status"], "PENDING")
        self.assertEqual(history[0]["entry_price"], 101.25)
        self.assertEqual(history[0]["entry_delay_sec"], 60.0)


class ChartPatternCandidateTimingTests(unittest.TestCase):
    def test_stale_pattern_candidate_is_flagged_missed(self):
        raw = []
        for i in range(60):
            raw.append([
                str(i * 3_600_000), str(100.0 + i * 0.1),
                str(101.5 + i * 0.1), str(99.5 + i * 0.1),
                str(100.1 + i * 0.1), "1", "0", "0", "1",
            ])
        # The mocked SHORT breakout must satisfy the production body and volume filters.
        raw[59] = [
            str(59 * 3_600_000), "106.0", "106.5", "104.9", "105.0", "1.6",
            "0", "0", "1",
        ]
        entry_ts = 60 * 3_600_000
        raw.append([
            str(entry_ts), "100", "101", "99", "100", "1",
            "0", "0", "0",
        ])
        closed_4h = [
            Candle(i * 14_400_000, float(200 - i), float(201 - i),
                   float(199 - i), float(200 - i), 1.0)
            for i in range(200)
        ]
        signal = SimpleNamespace(
            pattern="double_top", direction="SHORT", entry_index=60,
            signal_index=59, boundary=99.0, invalidation=101.0,
            pivot_indices=(10, 20, 30),
        )
        state = {"seen_structures_v2": []}
        with patch("chart_pattern_paper.detect", return_value=[signal]):
            candidates = collect_candidates(
                "BTC-USDT-SWAP", "1H", raw, closed_4h, state,
                now_ms=entry_ts + 60_001,
            )
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["entry_window_status"], "MISSED")
        self.assertEqual(candidates[0]["delay_sec"], 60.001)
        self.assertEqual(candidates[0]["missed_reason"], "ENTRY_WINDOW_EXPIRED")


if __name__ == "__main__":
    unittest.main()
