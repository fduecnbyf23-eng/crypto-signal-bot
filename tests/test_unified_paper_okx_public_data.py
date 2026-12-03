import json
import unittest

from research.unified_paper_simulator.okx_public_data import (
    OKXPublicDataError, fetch_candles, fetch_funding, fetch_ticker, fetch_latest_confirmed_candles, _bar_ms,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self):
        return json.dumps(self.payload).encode()


class FakeOpener:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.requests = []
    def __call__(self, request, timeout=20):
        self.requests.append(request.full_url)
        if not self.payloads:
            return FakeResponse({"code": "0", "data": []})
        return FakeResponse(self.payloads.pop(0))


def candle(ts, confirm="1"):
    return [str(ts), "100", "102", "99", "101", "10", "1", "1000", confirm]


class OKXPublicDataTests(unittest.TestCase):
    def test_bar_intervals(self):
        self.assertEqual(_bar_ms("15m"), 900000)
        self.assertEqual(_bar_ms("1H"), 3600000)
        self.assertEqual(_bar_ms("4H"), 14400000)

    def test_fetch_confirmed_candles_normalizes_and_sorts(self):
        opener = FakeOpener([{"code": "0", "data": [candle(120000), candle(60000), candle(0)]}])
        rows = fetch_candles("BTC-USDT-SWAP", "1m", 0, 180000, opener=opener)
        self.assertEqual([x["ts"] for x in rows], [0, 60000, 120000])
        self.assertTrue(all(x["confirm"] for x in rows))
        self.assertEqual(rows[0]["volume_currency"], 1.0)
        self.assertIn("history-candles", opener.requests[0])

    def test_unconfirmed_candle_is_not_used(self):
        opener = FakeOpener([{"code": "0", "data": [candle(120000), candle(60000), candle(0, "0")]}])
        rows = fetch_candles("BTC-USDT-SWAP", "1m", 60000, 180000, opener=opener)
        self.assertEqual([x["ts"] for x in rows], [60000, 120000])

    def test_candle_gap_fails_closed(self):
        opener = FakeOpener([{"code": "0", "data": [candle(120000), candle(0)]}])
        with self.assertRaises(OKXPublicDataError):
            fetch_candles("BTC-USDT-SWAP", "1m", 0, 180000, opener=opener)

    def test_funding_history_is_normalized(self):
        opener = FakeOpener([{"code": "0", "data": [
            {"fundingTime": "16000", "realizedRate": "0.0001"},
            {"fundingTime": "8000", "realizedRate": "-0.0002"},
        ]}])
        rows = fetch_funding("BTC-USDT-SWAP", 0, 20000, opener=opener)
        self.assertEqual([x["ts"] for x in rows], [8000, 16000])
        self.assertAlmostEqual(rows[0]["rate"], -0.0002)

    def test_missing_funding_is_explicit_empty_not_fabricated(self):
        opener = FakeOpener([{"code": "0", "data": []}])
        self.assertEqual(fetch_funding("BTC-USDT-SWAP", 0, 20000, opener=opener), [])

    def test_invalid_timeframe_rejected(self):
        with self.assertRaises(ValueError):
            _bar_ms("3M")



    def test_latest_endpoint_returns_only_confirmed_sorted_candles(self):
        opener = FakeOpener([{"code": "0", "data": [
            candle(180000), candle(120000), candle(60000), candle(0)
        ]}])
        rows = fetch_latest_confirmed_candles("BTC-USDT-SWAP", "1m", opener=opener)
        self.assertEqual([x["ts"] for x in rows], [0, 60000, 120000, 180000])
\n    def test_latest_endpoint_discards_forming_candle(self):\n        opener = FakeOpener([{"code": "0", "data": [candle(120000), candle(60000, "0"), candle(0)]}])\n        rows = fetch_latest_confirmed_candles("BTC-USDT-SWAP", "1m", opener=opener)\n        self.assertEqual([x["ts"] for x in rows], [0, 120000])\n        self.assertIn("/market/candles", opener.requests[0])\n\n    def test_latest_mark_candles_fail_closed(self):\n        with self.assertRaises(ValueError):\n            fetch_latest_confirmed_candles("BTC-USDT-SWAP", "1m", price_type="mark")\n\n    def test_fetch_trade_ticker(self):
        opener = FakeOpener([{"code": "0", "data": [{"last": "65000.5", "ts": "1700000000000"}]}])
        quote = fetch_ticker("BTC-USDT-SWAP", opener=opener)
        self.assertEqual(quote["price"], 65000.5)
        self.assertEqual(quote["price_type"], "trade")
        self.assertIn("/market/ticker", opener.requests[0])

    def test_fetch_mark_ticker(self):
        opener = FakeOpener([{"code": "0", "data": [{"markPx": "64999.5", "ts": "1700000000000"}]}])
        quote = fetch_ticker("BTC-USDT-SWAP", price_type="mark", opener=opener)
        self.assertEqual(quote["price"], 64999.5)
        self.assertIn("/public/mark-price", opener.requests[0])

    def test_mark_ticker_rejects_spot(self):
        with self.assertRaises(ValueError):
            fetch_ticker("BTC-USDT", price_type="mark")


if __name__ == "__main__":
    unittest.main()
