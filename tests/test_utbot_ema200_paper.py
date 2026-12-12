import unittest
from unittest.mock import patch

from research.utbot_ema200_paper import (
    passes_entry_filters,
    resolve_expired_trades,
    notify_unreported_results,
)


class UTBotRsiCorridorTests(unittest.TestCase):
    def setUp(self):
        self.candle = {"open": 100.9, "close": 101.0, "high": 101.2, "low": 100.8}

    def check(self, direction, rsi):
        return passes_entry_filters(
            "XRP-USDT", direction, self.candle,
            atr_value=2.0, atr_sma=1.0, ema_now=100.0,
            rsi_value=rsi,
        )

    def test_sell_inclusive_corridor(self):
        self.assertTrue(self.check("SELL", 35.5) is False)  # price/EMA direction is intentionally independent
        candle = {"open": 99.0, "close": 99.0, "high": 99.2, "low": 98.8}
        with patch("research.utbot_ema200_paper.BODY_ATR_MAX", 1.2):
            self.assertTrue(passes_entry_filters("XRP-USDT", "SELL", candle, 2.0, 1.0, 100.0, 35.5))
            self.assertTrue(passes_entry_filters("XRP-USDT", "SELL", candle, 2.0, 1.0, 100.0, 50.0))
            self.assertFalse(passes_entry_filters("XRP-USDT", "SELL", candle, 2.0, 1.0, 100.0, 35.49))
            self.assertFalse(passes_entry_filters("XRP-USDT", "SELL", candle, 2.0, 1.0, 100.0, 50.01))

    def test_buy_inclusive_corridor(self):
        candle = {"open": 101.0, "close": 101.0, "high": 101.2, "low": 100.8}
        self.assertTrue(passes_entry_filters("XRP-USDT", "BUY", candle, 2.0, 1.0, 100.0, 50.0))
        self.assertTrue(passes_entry_filters("XRP-USDT", "BUY", candle, 2.0, 1.0, 100.0, 64.5))
        self.assertFalse(passes_entry_filters("XRP-USDT", "BUY", candle, 2.0, 1.0, 100.0, 49.99))
        self.assertFalse(passes_entry_filters("XRP-USDT", "BUY", candle, 2.0, 1.0, 100.0, 64.51))


class UTBotExpiryReportingTests(unittest.TestCase):
    def test_expiry_uses_retrieved_closed_kline_price(self):
        history = [{
            "symbol": "SOL-USDT", "direction": "BUY", "entry_price": 100.0,
            "signal_bar": 1, "expiry_bar": 600000, "status": "PENDING",
        }]
        with patch("research.utbot_ema200_paper.fetch_expiry_close", return_value=101.0) as fetch:
            resolve_expired_trades(history, {}, now_ms=600000)
        fetch.assert_called_once_with("SOL-USDT", 600000, attempts=3)
        self.assertEqual(history[0]["expiry_price"], 101.0)
        self.assertEqual(history[0]["status"], "WIN")
        self.assertFalse(history[0]["result_notified"])

    def test_result_notification_is_retried_until_accepted(self):
        trade = {
            "symbol": "SOL-USDT", "direction": "BUY", "entry_price": 100.0,
            "signal_bar": 1, "expiry_price": 101.0, "status": "WIN",
            "result_notified": False,
        }
        with patch("research.utbot_ema200_paper.send_telegram", side_effect=[False, True]) as send:
            notify_unreported_results([trade])
            self.assertFalse(trade["result_notified"])
            notify_unreported_results([trade])
        self.assertTrue(trade["result_notified"])
        self.assertEqual(send.call_count, 2)


if __name__ == "__main__":
    unittest.main()
