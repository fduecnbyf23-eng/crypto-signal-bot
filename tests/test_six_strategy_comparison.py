import unittest

from research import six_strategy_comparison as bt


class SixStrategyComparisonTests(unittest.TestCase):
    def test_rsi_rising_series_is_overbought(self):
        values = [float(i) for i in range(80)]
        result = bt.rsi(values, 2)
        self.assertEqual(result[-1], 100.0)

    def test_funding_period_without_settlement_is_valid(self):
        pnl, count = bt.funding_cash([(100, 0.0001), (8 * 3600000 + 100, -0.0001)],
                                     1000, 2000, "LONG")
        self.assertEqual(pnl, 0.0)
        self.assertEqual(count, 0)

    def test_funding_direction_sign(self):
        funding = [(8 * 3600000, 0.001)]
        long_pnl, _ = bt.funding_cash(funding, 0, 9 * 3600000, "LONG")
        short_pnl, _ = bt.funding_cash(funding, 0, 9 * 3600000, "SHORT")
        self.assertAlmostEqual(long_pnl, -0.01)
        self.assertAlmostEqual(short_pnl, 0.01)

    def test_cross_section_rank_is_deterministic(self):
        data = {}
        values = {
            "BTC-USDT-SWAP": 0.05,
            "ETH-USDT-SWAP": 0.02,
            "SOL-USDT-SWAP": -0.01,
            "BNB-USDT-SWAP": 0.03,
            "XRP-USDT-SWAP": -0.02,
        }
        for symbol, ret in values.items():
            data[(symbol, "1H")] = {
                "bars": [{"ts": 1000}],
                "ind": {"ret20": [ret], "ret60": [ret / 2]},
            }
        ranks = bt.cross_section_ranks(data, "1H")[1000]
        self.assertEqual(ranks["BTC-USDT-SWAP"]["rank"], 1)
        self.assertEqual(ranks["BNB-USDT-SWAP"]["rank"], 2)
        self.assertEqual(ranks["XRP-USDT-SWAP"]["rank"], 5)

    def test_balance_words(self):
        self.assertEqual(bt.amount_words(1020), "одна тысяча двадцать долларов")


if __name__ == "__main__":
    unittest.main()
