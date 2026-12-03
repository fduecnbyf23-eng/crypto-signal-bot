import unittest
from datetime import datetime, timezone
from research.unified_paper_simulator.ema_research_runner import run_ema_research_batch, _account

class EmaResearchRunnerTests(unittest.TestCase):
    def test_account_separates_open_mark_from_balance(self):
        report=_account('EMA_FILTER_STUDY','all_filters','requested_period',[
            {'net_return_pct':1.0,'exit_reason':'TARGET'},
            {'net_return_pct':-0.5,'exit_reason':'OPEN_AT_END_MARK_TO_CLOSE'},
        ])
        self.assertAlmostEqual(report['balance_usdt'],1000.1)
        self.assertAlmostEqual(report['unrealized_pnl_usdt_estimate'],-0.05)
        self.assertAlmostEqual(report['equity_estimate_usdt'],1000.05)

    def test_batch_runner_creates_all_fixed_source_variants(self):
        start=int(datetime(2026,1,1,tzinfo=timezone.utc).timestamp()*1000)
        end=int(datetime(2026,1,3,tzinfo=timezone.utc).timestamp()*1000)
        def candles(inst,tf,from_ms,to_ms,price_type='trade'):
            step={'15m':900000,'1H':3600000,'4H':14400000}[tf]
            rows=[]; ts=from_ms-(from_ms%step)
            while ts<to_ms:
                if from_ms<=ts<to_ms:
                    rows.append({'ts':ts,'open':100.0,'high':101.0,'low':99.0,'close':100.0,
                        'volume':10.0,'volume_currency':10.0,'volume_quote':1000.0,'confirm':True})
                ts+=step
            return rows
        report=run_ema_research_batch('2026-01-01T00:00:00Z','2026-01-03T00:00:00Z',
            candle_fetcher=candles,funding_fetcher=lambda *a:[])
        self.assertEqual(report['mode'],'PAPER_ONLY_NO_ORDERS')
        self.assertEqual(report['account_count'],19)
        families={x['strategy_family'] for x in report['accounts']}
        self.assertEqual(families,{'EMA_RSI_VOLUME_LEGACY','EMA_FILTER_STUDY','EMA_RSI_VOLUME','BOLLINGER_MACD'})
        self.assertEqual(sum(1 for x in report['accounts'] if x['strategy_family']=='EMA_FILTER_STUDY'),10)

    def test_legacy_runner_requires_positive_time_range(self):
        with self.assertRaises(ValueError):
            run_ema_research_batch('2026-01-02T00:00:00Z','2026-01-01T00:00:00Z')

if __name__=='__main__': unittest.main()