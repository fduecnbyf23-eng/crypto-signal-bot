import json
import os
import tempfile
import unittest

from research.unified_paper_simulator import derivatives_filters_live as live
from research.unified_paper_simulator import derivatives_filters_source as source
from research.unified_paper_simulator.okx_derivatives_public import normalize_metric_rows


class DerivativesFiltersLiveTests(unittest.TestCase):
    def test_eight_frozen_variants_have_separate_shared_portfolios(self):
        state = live._fresh_state()
        self.assertEqual(len(state["accounts"]), 8)
        self.assertEqual(set(state["accounts"]), set(source.SPECS) | {
            "baseline", "oi_taker", "taker_only", "oi_only",
            "top_position", "top_account", "all_account", "combined"
        } - set(source.SPECS))

    def test_state_round_trip_and_mismatch_fails_closed(self):
        state = live._fresh_state()
        state["accounts"]["combined"]["cursors"]["BTC-USDT"] = 123
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "derivatives.json")
            live.save_state(path, state)
            loaded = live.load_state(path)
            self.assertEqual(loaded["accounts"]["combined"]["cursors"]["BTC-USDT"], 123)
            loaded["accounts"].pop("combined")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(loaded, handle)
            with self.assertRaises(ValueError):
                live.load_state(path)

    def test_variant_filters_match_frozen_source_keys(self):
        signal = {
            "oi_taker": True, "taker_only": False, "oi_only": True,
            "top_position": True, "top_account": False, "all_account": True,
            "combined": True,
        }
        self.assertTrue(live._signal_pass("baseline", signal))
        self.assertTrue(live._signal_pass("oi_taker", signal))
        self.assertFalse(live._signal_pass("taker_only", signal))
        self.assertTrue(live._signal_pass("combined", signal))

    def test_okx_metric_normalization_and_delayed_availability(self):
        oi = normalize_metric_rows("oi", [
            [0, "100", "10", "1000"], [14400000, "101", "10", "1010"],
            [28800000, "102", "10", "1020"], [43200000, "104", "10", "1040"],
        ])
        taker = normalize_metric_rows("taker", [[43200000, "100", "110"]])
        top_position = normalize_metric_rows("top_position", [[43200000, "1.2"]])
        top_account = normalize_metric_rows("top_account", [[43200000, "1.3"]])
        all_account = normalize_metric_rows("all_account", [[43200000, "1.1"]])
        metrics = {"oi": oi, "taker": taker, "top_position": top_position,
                   "top_account": top_account, "all_account": all_account}
        # 4H values are unavailable until the full 4H interval has closed.
        self.assertEqual(oi["available"][-1], 57600000)
        self.assertIsNone(source.get_features(metrics, 57599999, "LONG"))
        features = source.get_features(metrics, 57600000, "LONG")
        self.assertIsNotNone(features)
        self.assertTrue(features["oi_taker"])
        self.assertTrue(features["combined"])

    def test_zero_taker_ratio_is_valid_but_negative_ratio_is_rejected(self):
        row = normalize_metric_rows("taker", [[100, "10", "0"]])
        self.assertEqual(row["rows"][0][1], 0.0)
        with self.assertRaises(ValueError):
            normalize_metric_rows("taker", [[100, "10", "-1"]])

    def test_missing_or_stale_metric_data_fails_signal_join(self):
        metric = {"rows": [(14400000, 1.0, 0)], "available": [14400000]}
        metrics = {k: metric for k in source.SPECS}
        self.assertIsNone(source.get_features(metrics, 50000000, "LONG"))


if __name__ == "__main__":
    unittest.main()
