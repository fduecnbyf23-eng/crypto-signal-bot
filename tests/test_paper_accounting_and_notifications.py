import unittest
from unittest.mock import patch

import chart_pattern_paper
import indicator_futures_paper
from research import utbot_ema200_paper as utbot


class ChartPatternAccountingTests(unittest.TestCase):
    def test_balance_excludes_legacy_trades(self):
        history = [
            {"status": "LOSS", "realized_r": -1.0},
            {"status": "WIN", "accounting_enabled": True, "pnl_usdt": 5.0},
        ]
        self.assertEqual(chart_pattern_paper.chart_balance(history), 1005.0)

    def test_settlement_notification_retries_until_success(self):
        history = [{
            "status": "WIN", "result_notified": False,
            "symbol": "BTC-USDT-SWAP", "direction": "SHORT",
            "entry": 100.0, "exit_price": 98.0, "realized_r": 0.9,
            "accounting_enabled": True, "pnl_usdt": 9.0,
        }]
        chart_pattern_paper.notify_settlements(history, lambda _: {"ok": False})
        self.assertFalse(history[0]["result_notified"])
        chart_pattern_paper.notify_settlements(history, lambda _: {"ok": True})
        self.assertTrue(history[0]["result_notified"])


class IndicatorSettlementNotificationTests(unittest.TestCase):
    def test_settlement_notification_retries_until_success(self):
        history = [{
            "status": "LOSS", "result_notified": False,
            "symbol": "BTC-USDT-SWAP", "direction": "BUY",
            "entry_price": 100.0, "exit_price": 98.0,
            "net_r": -1.1, "net_pnl_usdt": -0.02,
        }]
        indicator_futures_paper._notify_settled_trades(
            history, lambda _: {"ok": False}
        )
        self.assertFalse(history[0]["result_notified"])
        indicator_futures_paper._notify_settled_trades(
            history, lambda _: {"ok": True}
        )
        self.assertTrue(history[0]["result_notified"])


class UTBotPaperAccountingTests(unittest.TestCase):
    def make_trade(self, direction="BUY"):
        return {
            "symbol": "BTC-USDT", "direction": direction,
            "signal_bar": 10_000, "entry_bar": 20_000,
            "entry_price": 100.0, "expiry_bar": 30_000,
            "expiry_price": None, "status": "PENDING",
            "stake_usdt": 10.0, "accounting_enabled": True,
            "result_notified": False,
        }

    def test_win_pays_80_percent_of_stake(self):
        history = [self.make_trade()]
        candles = {"BTC-USDT": [{"ts": 30_000, "open": 101.0}]}
        utbot.resolve_expired_trades(history, candles, 30_000)
        self.assertEqual(history[0]["status"], "WIN")
        self.assertAlmostEqual(history[0]["pnl_usdt"], 8.0)
        self.assertAlmostEqual(utbot.paper_balance(history), 1008.0)

    def test_loss_loses_stake_and_draw_returns_stake(self):
        loss = [self.make_trade("BUY")]
        utbot.resolve_expired_trades(
            loss, {"BTC-USDT": [{"ts": 30_000, "open": 99.0}]}, 30_000
        )
        self.assertAlmostEqual(loss[0]["pnl_usdt"], -10.0)
        self.assertAlmostEqual(utbot.paper_balance(loss), 990.0)

        draw = [self.make_trade("BUY")]
        utbot.resolve_expired_trades(
            draw, {"BTC-USDT": [{"ts": 30_000, "open": 100.0}]}, 30_000
        )
        self.assertEqual(draw[0]["status"], "DRAW")
        self.assertEqual(draw[0]["pnl_usdt"], 0.0)
        self.assertAlmostEqual(utbot.paper_balance(draw), 1000.0)

    def test_result_notification_retries_until_success(self):
        history = [self.make_trade()]
        history[0].update({
            "status": "WIN", "expiry_price": 101.0, "pnl_usdt": 8.0,
            "result_notified": False,
        })
        with patch.object(utbot, "send_telegram", return_value=False):
            utbot.notify_results(history)
        self.assertFalse(history[0]["result_notified"])
        with patch.object(utbot, "send_telegram", return_value=True):
            utbot.notify_results(history)
        self.assertTrue(history[0]["result_notified"])

    def test_balance_ignores_pre_accounting_history(self):
        history = [
            {"status": "WIN", "pnl_usdt": 100.0},
            {"status": "WIN", "accounting_enabled": True, "pnl_usdt": 8.0},
        ]
        self.assertEqual(utbot.paper_balance(history), 1008.0)


if __name__ == "__main__":
    unittest.main()
