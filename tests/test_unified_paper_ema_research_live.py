import json
import os
import tempfile
import unittest
from unittest.mock import patch

from research.unified_paper_simulator import ema_research_live as live
from research.unified_paper_simulator import ema_filter_study_source as filters
from research.unified_paper_simulator import legacy_15m_strategy_source as legacy


class EmaResearchLiveTests(unittest.TestCase):
    def test_all_recovered_variants_have_separate_shared_portfolios(self):
        state = live._fresh_state()
        self.assertEqual(len(state["accounts"]), 19)
        self.assertEqual(set(state["accounts"]), set(live.ACCOUNT_IDS))
        self.assertEqual(len(filters.VARIANTS), 10)
        self.assertEqual(len(live.LEGACY_VARIANTS), 7)

    def test_state_round_trip_and_mismatch_fails_closed(self):
        state = live._fresh_state()
        state["accounts"]["LEGACY:baseline"]["cursors"]["BTC-USDT"] = 123
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ema.json")
            live.save_state(path, state)
            loaded = live.load_state(path)
            self.assertEqual(loaded["accounts"]["LEGACY:baseline"]["cursors"]["BTC-USDT"], 123)
            loaded["accounts"].pop("EVB:bollinger_macd")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(loaded, handle)
            with self.assertRaises(ValueError):
                live.load_state(path)

    def test_historical_backfill_covers_cursor_and_indicator_warmup(self):
        cursor = 1200 * 3600000
        end_ms = cursor + 12 * 3600000
        calls = []
        intervals = {"15m": 900000, "1H": 3600000, "4H": 14400000}

        def historical_fetcher(instrument, timeframe, start_ms, end_ms, *, price_type):
            calls.append((instrument, timeframe, start_ms, end_ms, price_type))
            step = intervals[timeframe]
            return [{"ts": ts, "open": 100, "high": 101, "low": 99,
                     "close": 100, "volume": 1}
                    for ts in range(start_ms, end_ms, step)]

        with patch.object(live, "_legacy_data", return_value={"signals": {}}):
            with patch.object(live.efs, "build_signals", return_value={}):
                with patch.object(live.evb, "make_signals", return_value={}):
                    market = live._backfill_symbol_market("BTC-USDT", cursor, end_ms, historical_fetcher)

        self.assertIn(cursor, [bar["ts"] for bar in market["bars"]])
        self.assertGreater(len(market["bars"]), live.WARMUP)
        self.assertEqual({call[1] for call in calls}, {"15m", "1H", "4H"})
        self.assertTrue(all(call[0] == "BTC-USDT-SWAP" and call[4] == "trade" for call in calls))
        self.assertLess(calls[0][2], cursor)

    def test_filter_variants_use_exact_frozen_source_combinations(self):
        sig = {"mtf": True, "adx": True, "sr_room": True, "atr_regime": False}
        self.assertTrue(live._signal_pass("FILTER:mtf_adx_sr_room", sig))
        self.assertFalse(live._signal_pass("FILTER:all_filters", sig))

    def test_legacy_all_filters_requires_every_original_filter(self):
        sig = {"mtf": True, "adx": True, "volume": True, "sr": False, "volatility": True}
        self.assertFalse(live._signal_pass("LEGACY:all_filters", sig))
        self.assertTrue(live._signal_pass("LEGACY:baseline", sig))

    def test_funding_direction_sign_matches_original_formula(self):
        funding = [(100, 0.001), (200, -0.0005), (300, 0.002)]
        long, nlong = live._funding_cash(funding, 100, 300, "LONG")
        short, nshort = live._funding_cash(funding, 100, 300, "SHORT")
        self.assertAlmostEqual(long, 0.0015)
        self.assertAlmostEqual(short, -0.0015)
        self.assertEqual((nlong, nshort), (2, 2))

    def test_bar_loader_rejects_gaps_and_zero_volume(self):
        rows = [{"ts": i * live.INTERVAL, "open": 100, "high": 101,
                 "low": 99, "close": 100, "volume": 1} for i in range(120)]
        self.assertEqual(len(live._bars(rows)), 120)
        bad = [dict(x) for x in rows]
        bad[50]["ts"] += 1000
        with self.assertRaises(RuntimeError):
            live._bars(bad)
        bad = [dict(x) for x in rows]
        bad[50]["volume"] = 0
        with self.assertRaises(RuntimeError):
            live._bars(bad)


if __name__ == "__main__":
    unittest.main()
