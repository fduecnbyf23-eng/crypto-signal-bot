import unittest
from unittest.mock import patch

from indicator_futures_paper import (
    _ema_series, _rsi_series, _macd_series, _net_r, _net_pnl_usdt,
    _is_within_entry_window, _settle_open_trades, _balance,
    _max_drawdown, _daily_report, _signal_key,
    RISK_ATR_MULTIPLIER, MIN_RISK_FRACTION, REWARD_RISK,
)



class UpdatedStrategyRulesTests(unittest.TestCase):
    def test_requested_risk_and_reward_configuration(self):
        self.assertEqual(RISK_ATR_MULTIPLIER, 2.1)
        self.assertEqual(MIN_RISK_FRACTION, 0.011)
        self.assertEqual(REWARD_RISK, 2.0)

    def test_signal_identity_includes_symbol_timeframe_open_and_branch(self):
        base = {
            "symbol": "BTC-USDT-SWAP", "timeframe": "15m",
            "entry_ts": 123456789, "strategy_variant": "ADX25_CROSSOVER",
        }
        self.assertEqual(_signal_key(base), _signal_key(dict(base)))
        self.assertNotEqual(
            _signal_key(base),
            _signal_key({**base, "strategy_variant": "ADX25_HIST_GROW"}),
        )
        self.assertNotEqual(
            _signal_key(base),
            _signal_key({**base, "entry_ts": 123456790}),
        )
        self.assertNotEqual(
            _signal_key(base),
            _signal_key({**base, "timeframe": "1H"}),
        )

class IndicatorMathTests(unittest.TestCase):
    def test_ema_sma_seed(self):
        values = [1.0, 2.0, 3.0, 4.0, 5.0]
        result = _ema_series(values, 3)
        self.assertIsNone(result[1])
        self.assertAlmostEqual(result[2], 2.0)
        self.assertAlmostEqual(result[3], 3.0)
        self.assertAlmostEqual(result[4], 4.0)

    def test_rsi_all_gains(self):
        result = _rsi_series([float(i) for i in range(20)], 14)
        self.assertAlmostEqual(result[-1], 100.0)

    def test_macd_returns_aligned_series(self):
        closes = [100.0 + i for i in range(80)]
        macd, signal = _macd_series(closes)
        self.assertEqual(len(macd), len(closes))
        self.assertEqual(len(signal), len(closes))
        self.assertIsNotNone(macd[-1])
        self.assertIsNotNone(signal[-1])

    def test_user_approved_net_r_formula(self):
        trade = {
            "direction": "BUY", "entry_price": 100.0,
            "risk_distance": 0.5,
        }
        self.assertAlmostEqual(_net_r(trade, 101.0), (1.0 - 0.14) / 0.5)

    def test_ten_usdt_is_position_notional(self):
        trade = {
            "direction": "BUY", "entry_price": 100.0,
            "position_notional": 10.0,
        }
        self.assertAlmostEqual(_net_pnl_usdt(trade, 101.0), 0.086)


class EntryTimingTests(unittest.TestCase):
    def test_entry_allowed_at_exact_candle_open(self):
        self.assertTrue(_is_within_entry_window(1_000_000, 1_000_000))

    def test_entry_allowed_at_60_second_boundary(self):
        self.assertTrue(_is_within_entry_window(1_000_000, 1_060_000))

    def test_entry_rejected_after_60_seconds(self):
        self.assertFalse(_is_within_entry_window(1_000_000, 1_060_001))

    def test_entry_rejected_before_candle_open(self):
        self.assertFalse(_is_within_entry_window(1_000_000, 999_999))


class TradeSettlementTests(unittest.TestCase):
    def make_trade(self, direction="BUY"):
        if direction == "BUY":
            stop, target = 99.0, 102.0
        else:
            stop, target = 101.0, 98.0
        return {
            "symbol": "BTC-USDT-SWAP", "direction": direction,
            "entry_ts": 1_000, "entry_price": 100.0,
            "stop": stop, "target": target, "risk_distance": 1.0,
            "position_notional": 10.0, "status": "PENDING",
            "signal_bar_ts": 1_000,
        }

    def settle_with(self, trade, candle):
        with patch("indicator_futures_paper._fetch_candles",
                   return_value=([candle], [])):
            _settle_open_trades([trade])
        return trade

    def test_buy_take_profit_closes_as_win(self):
        trade = self.make_trade("BUY")
        candle = {"ts": 1_000, "high": 102.5, "low": 99.5}
        self.settle_with(trade, candle)
        self.assertEqual(trade["status"], "WIN")
        self.assertEqual(trade["exit_reason"], "TAKE_PROFIT")
        self.assertAlmostEqual(trade["exit_price"], 102.0)

    def test_buy_stop_loss_closes_as_loss(self):
        trade = self.make_trade("BUY")
        candle = {"ts": 1_000, "high": 100.5, "low": 98.5}
        self.settle_with(trade, candle)
        self.assertEqual(trade["status"], "LOSS")
        self.assertEqual(trade["exit_reason"], "STOP_LOSS")
        self.assertAlmostEqual(trade["exit_price"], 99.0)

    def test_both_stop_and_target_same_candle_is_conservative_loss(self):
        trade = self.make_trade("BUY")
        candle = {"ts": 1_000, "high": 102.5, "low": 98.5}
        self.settle_with(trade, candle)
        self.assertEqual(trade["status"], "AMBIGUOUS")
        self.assertEqual(trade["result"], "LOSS")
        self.assertEqual(trade["exit_reason"], "BOTH_SL_AND_TP_TOUCHED_STOP_ASSUMED")
        self.assertAlmostEqual(trade["exit_price"], 99.0)
        self.assertLess(trade["net_pnl_usdt"], 0)

    def test_sell_take_profit_closes_as_win(self):
        trade = self.make_trade("SELL")
        candle = {"ts": 1_000, "high": 100.5, "low": 97.5}
        self.settle_with(trade, candle)
        self.assertEqual(trade["status"], "WIN")
        self.assertEqual(trade["exit_reason"], "TAKE_PROFIT")
        self.assertAlmostEqual(trade["exit_price"], 98.0)


class ReportingTests(unittest.TestCase):
    def test_balance_uses_only_closed_trade_net_pnl(self):
        history = [
            {"status": "WIN", "net_pnl_usdt": 0.5},
            {"status": "LOSS", "net_pnl_usdt": -0.2},
            {"status": "PENDING", "net_pnl_usdt": 99.0},
        ]
        self.assertAlmostEqual(_balance(history), 1000.3)

    def test_max_drawdown_after_closed_trade_sequence(self):
        history = [
            {"status": "WIN", "net_pnl_usdt": 10.0, "exit_ts": 1},
            {"status": "LOSS", "net_pnl_usdt": -5.0, "exit_ts": 2},
        ]
        self.assertAlmostEqual(_max_drawdown(history), 5.0 / 1010.0 * 100.0)

    def test_daily_report_counts_missed_but_excludes_them_from_win_rate(self):
        signal_ts = 1767312000 * 1000  # 2026-01-02 00:00:00 UTC
        history = [
            {"signal_bar_ts": signal_ts, "status": "WIN", "result": "WIN",
             "net_pnl_usdt": 0.2},
            {"signal_bar_ts": signal_ts, "status": "LOSS", "result": "LOSS",
             "net_pnl_usdt": -0.1},
            {"signal_bar_ts": signal_ts, "status": "PENDING"},
            {"signal_bar_ts": signal_ts, "status": "MISSED",
             "delay_sec": 61.25, "missed_reason": "ENTRY_WINDOW_EXPIRED"},
        ]
        report = _daily_report(history, "2026-01-02")
        self.assertIn("Всего сигналов: 4", report)
        self.assertIn("✅ WIN: 1", report)
        self.assertIn("❌ LOSS: 1", report)
        self.assertIn("⏳ OPEN: 1", report)
        self.assertIn("🚫 MISSED (вход упущен): 1", report)
        self.assertIn("Успешность: 50.0%", report)
        self.assertIn("Только бумажная торговля.", report)


if __name__ == "__main__":
    unittest.main()
