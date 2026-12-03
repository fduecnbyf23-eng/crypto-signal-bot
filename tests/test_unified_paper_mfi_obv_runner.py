import unittest
from datetime import datetime, timezone
from research.unified_paper_simulator.mfi_obv_runner import run_mfi_obv_batch, _account

class MfiObvRunnerTests(unittest.TestCase):
    def test_account_converts_source_return_to_fixed_notional_and_open_equity(self):
        report=_account('BASELINE','SPOT','BTC','15m','train',[
            {'net_return_pct':1.0,'net_R':1.0,'exit':'TARGET'},
            {'net_return_pct':-0.5,'net_R':-0.5,'exit':'OPEN_MARK_TO_CLOSE'},
        ])
        self.assertAlmostEqual(report['balance_usdt'],1000.1)
        self.assertAlmostEqual(report['unrealized_pnl_usdt_estimate'],-0.05)
        self.assertAlmostEqual(report['equity_estimate_usdt'],1000.05)
        self.assertEqual(report['closed_trades'],1)

    def test_batch_runner_builds_six_independent_accounts_for_one_spot_market(self):
        start=int(datetime(2026,1,1,tzinfo=timezone.utc).timestamp()*1000)
        end=int(datetime(2026,1,5,tzinfo=timezone.utc).timestamp()*1000)
        base=start-300*900000
        def candles(inst,tf,from_ms,to_ms,price_type='trade'):
            step={'15m':900000,'1H':3600000,'4H':14400000}[tf]
            rows=[]; ts=base
            while ts<to_ms:
                if from_ms<=ts<to_ms:
                    rows.append({'ts':ts,'open':100.0,'high':101.0,'low':99.0,'close':100.0,
                        'volume':10.0,'volume_currency':10.0,'volume_quote':1000.0,'confirm':True})
                ts+=step
            return rows
        report=run_mfi_obv_batch('2026-01-01T00:00:00Z','2026-01-05T00:00:00Z',
            symbols=('BTC-USDT',),markets=('SPOT',),timeframes=('15m',),candle_fetcher=candles)
        self.assertEqual(report['account_count'],6)
        self.assertEqual({x['strategy_id'] for x in report['accounts']},{'BASELINE','MFI','OBV'})
        self.assertEqual({x['segment'] for x in report['accounts']},{'train','validation'})
        self.assertTrue(all(x['starting_balance_usdt']==1000 for x in report['accounts']))

    def test_swap_missing_funding_fails_closed(self):
        def candles(*args,**kwargs): return []
        with self.assertRaises(RuntimeError):
            run_mfi_obv_batch('2026-01-01T00:00:00Z','2026-01-02T00:00:00Z',
                symbols=('BTC-USDT',),markets=('SWAP',),timeframes=('15m',),
                candle_fetcher=candles,funding_fetcher=lambda *a:[])

if __name__=='__main__': unittest.main()