import unittest

from research.unified_paper_simulator import (
    ema_filter_study_source as ema_filters,
    ema_volume_bollinger_source as ema_bollinger,
    derivatives_filters_source as derivatives,
    mfi_obv_source as mfi_obv,
    legacy_15m_strategy_source as base15m,
)


class RecoveredResearchFamilyTests(unittest.TestCase):
    def test_ema_filter_variants_are_frozen_and_registered(self):
        self.assertEqual(len(ema_filters.VARIANTS), 10)
        self.assertIn("all_filters", ema_filters.VARIANTS)
        self.assertEqual(ema_filters.FILTERS["adx"], "ADX(14) >= 18 on the 15m chart")

    def test_ema_volume_and_bollinger_macd_families_are_distinct(self):
        self.assertEqual(ema_bollinger.SYMBOLS, base15m.SYMBOLS)
        self.assertTrue(callable(ema_bollinger.make_signals))
        self.assertIn("ema_rsi_volume", ema_bollinger.make_signals.__code__.co_consts)
        self.assertIn("bollinger_macd", ema_bollinger.make_signals.__code__.co_consts)

    def test_derivatives_filter_variants_have_all_frozen_metrics(self):
        self.assertEqual(set(derivatives.SPECS), {
            "oi", "taker", "top_position", "top_account", "all_account"
        })
        self.assertEqual(derivatives.MAX_METRIC_AGE_MS, 8 * 60 * 60 * 1000)
        self.assertEqual(derivatives.FOUR_HOURS_MS, 4 * 60 * 60 * 1000)

    def test_mfi_obv_variants_and_risk_parameters_are_preserved(self):
        self.assertEqual(mfi_obv.TIMEFRAMES, {"15m": 900000, "1H": 3600000, "4H": 14400000})
        self.assertEqual(mfi_obv.STOP_ATR, 1.5)
        self.assertEqual(mfi_obv.TARGET_R, 2.0)
        self.assertEqual(mfi_obv.MAX_DAILY, 15)
        self.assertTrue(callable(mfi_obv.signals_for))
        self.assertTrue(callable(mfi_obv.replay))

    def test_original_baseline_signal_and_replay_are_available(self):
        self.assertEqual(base15m.SYMBOLS, ["BTC-USDT", "ETH-USDT", "SOL-USDT", "BNB-USDT", "XRP-USDT"])
        self.assertTrue(callable(base15m.make_signal))
        self.assertTrue(callable(base15m.simulate))


if __name__ == "__main__":
    unittest.main()
