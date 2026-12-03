import unittest

from research.unified_paper_simulator.professional import (
    professional_channel_exit, professional_entry_levels,
    professional_features, professional_signal,
)


class ProfessionalAdapterTests(unittest.TestCase):
    @staticmethod
    def bars():
        out = []
        for i in range(260):
            close = 100.0 + i * 0.1
            out.append({"ts": i * 3600000, "open": close, "high": close + 0.2,
                        "low": close - 0.2, "close": close})
        # Create a confirmed breakout above the prior 55-bar high.
        out.append({"ts": 260 * 3600000, "open": 126.0, "high": 130.0,
                    "low": 125.8, "close": 129.0})
        return out

    def test_professional_wilder_atr_uses_source_seed_index(self):
        bars = self.bars()
        features = professional_features(bars)
        self.assertIsNone(features["atr20"][19])
        self.assertIsNotNone(features["atr20"][20])

    def test_turtle_style_detects_55_bar_breakout_without_extra_filters(self):
        bars = self.bars()
        signal = professional_signal("TURTLE_STYLE", bars, len(bars) - 1)
        self.assertIsNotNone(signal)
        self.assertEqual(signal["direction"], "LONG")
        self.assertEqual(signal["entry_period"], 55)
        self.assertEqual(signal["exit_period"], 20)
        self.assertEqual(signal["stop_atr"], 2.0)

    def test_donchian_ensemble_requires_adx_and_ema200(self):
        bars = self.bars()
        features = professional_features(bars)
        features["adx14"][-1] = 19.0
        self.assertIsNone(professional_signal("DONCHIAN_ENSEMBLE", bars, len(bars) - 1, features))

    def test_entry_stop_is_anchored_to_actual_next_open_fill(self):
        signal = {"direction": "SHORT", "atr": 2.0, "stop_atr": 2.0, "target_r": None}
        levels = professional_entry_levels(signal, 100.0, 0.001)
        self.assertAlmostEqual(levels["entry_fill_reference"], 99.9)
        self.assertAlmostEqual(levels["stop"], 103.9)
        self.assertIsNone(levels["target"])

    def test_channel_exit_uses_prior_channel_and_current_closed_close(self):
        bars = self.bars()
        bars.append({"ts": 261 * 3600000, "open": 129.0, "high": 129.5,
                     "low": 123.8, "close": 124.0})
        self.assertTrue(professional_channel_exit("TURTLE_STYLE", "LONG", bars, len(bars)-1, 10))


if __name__ == "__main__":
    unittest.main()
