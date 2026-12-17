import os
import tempfile
import unittest
from unittest.mock import patch

from research.market_data_health import validate_okx_candles, notify_market_data_issues


class MarketDataHealthTests(unittest.TestCase):
    def make_rows(self, bar_ms, now_ms, count=4):
        latest_closed = now_ms - (now_ms % bar_ms) - bar_ms
        rows = []
        for i in range(count):
            ts = latest_closed - (count - 1 - i) * bar_ms
            rows.append([str(ts), "1", "2", "0.5", "1.5", "10", "15", "0", "1"])
        return rows

    def test_accepts_fresh_contiguous_closed_candles(self):
        now_ms = 1_800_000_000_000
        rows = self.make_rows(900_000, now_ms)
        self.assertIsNotNone(validate_okx_candles(rows, "BTC-USDT-SWAP", "15m", now_ms))

    def test_rejects_empty_response(self):
        with self.assertRaisesRegex(ValueError, "no candles"):
            validate_okx_candles([], "BTC-USDT-SWAP", "15m", 1_800_000_000_000)

    def test_rejects_stale_candles(self):
        now_ms = 1_800_000_000_000
        rows = self.make_rows(900_000, now_ms)
        rows[-1][0] = str(int(rows[-1][0]) - 3 * 900_000)
        with self.assertRaisesRegex(ValueError, "stale"):
            validate_okx_candles(rows, "BTC-USDT-SWAP", "15m", now_ms)

    def test_rejects_recent_candle_gap(self):
        now_ms = 1_800_000_000_000
        rows = self.make_rows(900_000, now_ms)
        rows[-2][0] = str(int(rows[-2][0]) - 900_000)
        with self.assertRaisesRegex(ValueError, "gap"):
            validate_okx_candles(rows, "BTC-USDT-SWAP", "15m", now_ms)

    def test_alert_is_throttled_after_successful_delivery(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "health.json")
            sender = lambda message: {"ok": True}
            issues = ["BTC-USDT-SWAP|15m|stale candles"]
            with patch("research.market_data_health.time.time", return_value=100_000):
                notify_market_data_issues(sender, "test", issues, path)
            self.assertTrue(os.path.exists(path))
            with patch("research.market_data_health.time.time", return_value=100_100):
                with patch.object(__import__("research.market_data_health", fromlist=["x"]), "open", create=True) if False else patch("builtins.open", wraps=open) as opener:
                    notify_market_data_issues(sender, "test", issues, path)
                    self.assertEqual(opener.call_count, 1)


if __name__ == "__main__":
    unittest.main()
