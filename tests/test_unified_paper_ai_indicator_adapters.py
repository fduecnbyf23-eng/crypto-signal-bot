import unittest

from research.unified_paper_simulator.ai_indicator_adapters import (
    AI_CANDIDATES, INDICATOR_FAMILIES, build_ai_features,
    candidate_signal, signal_for_family,
)


class AIIndicatorAdapterTests(unittest.TestCase):
    def test_all_frozen_indicator_families_are_registered(self):
        self.assertEqual(set(INDICATOR_FAMILIES), {
            "ema20_bounce", "rsi_extreme", "rsi_divergence", "vpvr_value_area",
            "bb_squeeze_breakout", "macd_cross", "vwap_bounce", "ema_macd",
            "rsi_volume", "vwap_ema",
        })

    def test_all_recoverable_candidate_ids_are_registered(self):
        self.assertEqual(len(AI_CANDIDATES), 11)
        self.assertEqual(len(set(AI_CANDIDATES)), 11)

    def test_candidate_signal_direction_and_identity(self):
        row = {
            "timestamp_ms": 123456, "rsi_cross_down_70": True,
            "rsi_volume_short": True, "vwap_ema_short": True,
            "ema_macd_short": True, "ema20_pullback_adx25_short": True,
            "mfi50_ema200_long": True, "mfi50_ema200_short": False,
            "atr14": 2.0, "atr14_mfi_source": 3.0,
        }
        features = [row]
        for candidate in AI_CANDIDATES:
            result = candidate_signal(features, 0, candidate)
            self.assertIsNotNone(result, candidate)
            self.assertEqual(result["signal_ts"], 123456)
            self.assertEqual(result["entry_rule"], "NEXT_CANDLE_OPEN")
        self.assertEqual(candidate_signal(features, 0, AI_CANDIDATES[-1])["direction"], "LONG")
        self.assertEqual(candidate_signal(features, 0, AI_CANDIDATES[0])["direction"], "SHORT")

    def test_family_signal_mapping(self):
        row = {"timestamp_ms": 99, "ema20_bounce_long": True, "ema20_bounce_short": False,
               "atr14": 1.25}
        result = signal_for_family([row], 0, "ema20_bounce")
        self.assertEqual(result["direction"], "LONG")
        self.assertEqual(result["atr14"], 1.25)
        self.assertIsNone(signal_for_family([row], 1, "ema20_bounce"))

    def test_feature_builder_produces_ai_fields_without_lookahead(self):
        candles = []
        price = 100.0
        for i in range(260):
            price += 0.15 if i % 3 else -0.08
            candles.append({
                "timestamp_ms": i * 14_400_000,
                "open": price - 0.05, "high": price + 0.5,
                "low": price - 0.5, "close": price,
                "volume_quote": 1000.0 + i, "volume_currency": 10.0 + i / 100,
            })
        features = build_ai_features(candles, "4H")
        self.assertEqual(len(features), len(candles))
        self.assertIn("adx14_ai", features[-1])
        self.assertIn("mfi14_source", features[-1])
        self.assertIn("mfi50_ema200_long", features[-1])
        self.assertEqual(features[0]["timestamp_ms"], candles[0]["timestamp_ms"])


if __name__ == "__main__":
    unittest.main()
