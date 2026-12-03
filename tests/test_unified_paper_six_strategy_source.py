import unittest

from research.unified_paper_simulator import six_strategy_source as src


class SixStrategySourceTests(unittest.TestCase):
    def _base(self):
        bars = [{"o": 99.0, "h": 101.0, "l": 98.0, "c": 100.0, "v": 20.0, "ts": 0},
                {"o": 100.0, "h": 102.0, "l": 99.0, "c": 101.0, "v": 20.0, "ts": 3600000}]
        ind = {k: [None, None] for k in (
            "atr", "adx", "ema20", "ema50", "ema100", "ema200", "rsi2",
            "rsi14", "avgvol", "ret20", "ret50", "ret60", "hi20", "lo20",
            "hi10", "lo10", "vcp")}
        ind["atr"][1] = 2.0
        return bars, ind

    def test_source_parameters_are_preserved(self):
        self.assertEqual(set(src.STRATEGIES), {
            "TURTLE_DONCHIAN", "VCP_BREAKOUT", "QUANT_CROSS_MOMENTUM",
            "REGIME_ADAPTIVE", "TIME_SERIES_MOMENTUM", "TREND_PULLBACK"})
        self.assertEqual(src.SYMBOLS, [
            "BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
            "BNB-USDT-SWAP", "XRP-USDT-SWAP"])
        self.assertEqual(src.TIMEFRAMES, {"1H": 3600000, "4H": 14400000})
        self.assertEqual(src.DAILY_ENTRY_CAP, 15)
        self.assertEqual(src.NOTIONAL, 10.0)

    def test_turtle_breakout_signal(self):
        bars, ind = self._base()
        ind["hi20"][1], ind["lo20"][1] = 99, 90
        s = src.make_signal("TURTLE_DONCHIAN", bars, ind, 1)
        self.assertEqual((s["direction"], s["stop_mult"], s["exit_kind"], s["exit_period"]),
                         ("LONG", 2.0, "CHANNEL", 10))

    def test_vcp_breakout_signal(self):
        bars, ind = self._base()
        ind["ema50"][1], ind["ema200"][1] = 90, 80
        ind["avgvol"][1], ind["vcp"][1], ind["hi20"][1] = 10, True, 99
        s = src.make_signal("VCP_BREAKOUT", bars, ind, 1)
        self.assertEqual((s["direction"], s["stop_mult"], s["target_r"]), ("LONG", 1.5, 2.0))

    def test_regime_adaptive_signal(self):
        bars, ind = self._base()
        ind["adx"][1], ind["ema50"][1], ind["ema200"][1], ind["hi20"][1] = 26, 90, 80, 99
        s = src.make_signal("REGIME_ADAPTIVE", bars, ind, 1)
        self.assertEqual((s["direction"], s["stop_mult"], s["target_r"]), ("LONG", 1.5, 2.0))

    def test_time_series_momentum_signal(self):
        bars, ind = self._base()
        ind["ret50"][1], ind["ema100"][1] = .1, 90
        s = src.make_signal("TIME_SERIES_MOMENTUM", bars, ind, 1)
        self.assertEqual((s["direction"], s["stop_mult"], s["exit_kind"]), ("LONG", 2.5, "MOMENTUM"))

    def test_trend_pullback_signal(self):
        bars, ind = self._base()
        bars[1]["l"], bars[0]["h"] = 89, 99
        ind["adx"][1] = 25
        ind["ema20"][1], ind["ema50"][1], ind["ema200"][1] = 95, 90, 80
        s = src.make_signal("TREND_PULLBACK", bars, ind, 1)
        self.assertEqual((s["direction"], s["stop_mult"], s["target_r"]), ("LONG", 1.5, 2.0))

    def test_quant_cross_momentum_signal(self):
        bars, ind = self._base()
        cross = {"ret20": .1, "ret60": .2, "rank": 1, "count": 5}
        s = src.make_signal("QUANT_CROSS_MOMENTUM", bars, ind, 1, cross)
        self.assertEqual((s["direction"], s["stop_mult"], s["exit_kind"]), ("LONG", 2.5, "QUANT"))

    def test_rule_exit_families(self):
        bars, ind = self._base()
        ind["lo10"][1] = 101
        pos = {"direction": "LONG", "exit_kind": "CHANNEL", "exit_period": 10}
        self.assertTrue(src.should_exit("TURTLE_DONCHIAN", pos, bars, ind, 1))
        ind["ret20"][1], ind["ema20"][1] = -0.01, 99
        pos = {"direction": "LONG", "exit_kind": "MOMENTUM", "exit_period": 0}
        self.assertTrue(src.should_exit("TIME_SERIES_MOMENTUM", pos, bars, ind, 1))
        cross = {"ret20": -0.1, "ret60": -0.2, "rank": 5, "count": 5}
        pos = {"direction": "LONG", "exit_kind": "QUANT", "exit_period": 0}
        self.assertTrue(src.should_exit("QUANT_CROSS_MOMENTUM", pos, bars, ind, 1, cross))


if __name__ == "__main__":
    unittest.main()
