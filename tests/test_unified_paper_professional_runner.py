import unittest
from datetime import datetime, timezone
from research.unified_paper_simulator.professional_runner import run_professional_batch, strategy_totals

class ProfessionalRunnerTests(unittest.TestCase):
    def test_strategy_totals_aggregates_balance_and_equity(self):
        rows={
            'DONCHIAN_ENSEMBLE_BTC_1H': {'starting_balance_usdt':1000,'balance_usdt':999,'realized_pnl_usdt':-1,'unrealized_pnl_usdt':2,'closed_trades':2,'wins':1,'losses':1,'open_position':{'x':1}},
            'TURTLE_STYLE_BTC_1H': {'starting_balance_usdt':1000,'balance_usdt':1001,'realized_pnl_usdt':1,'unrealized_pnl_usdt':-1,'closed_trades':1,'wins':1,'losses':0,'open_position':None},
        }
        totals=strategy_totals(rows)
        self.assertEqual(totals['DONCHIAN_ENSEMBLE']['equity_usdt'],1001)
        self.assertEqual(totals['DONCHIAN_ENSEMBLE']['open_positions'],1)
        self.assertEqual(totals['TURTLE_STYLE']['equity_usdt'],1000)

    def test_runner_creates_all_30_isolated_accounts_from_injected_public_data(self):
        start=int(datetime(2026,1,1,tzinfo=timezone.utc).timestamp()*1000)
        end=int(datetime(2026,1,3,tzinfo=timezone.utc).timestamp()*1000)
        base=start-45*86400000
        def candles(inst,tf,from_ms,to_ms,price_type='trade'):
            step=3600000 if tf=='1H' else 14400000
            out=[]; ts=base
            while ts<to_ms:
                if from_ms<=ts<to_ms:
                    out.append({'ts':ts,'open':100,'high':101,'low':99,'close':100,'volume':10,'volume_currency':10,'volume_quote':1000,'confirm':True})
                ts+=step
            return out
        def funding(inst,from_ms,to_ms):
            return [{'ts':t,'rate':0.0} for t in range(max(0,base-8*3600000),to_ms,8*3600000) if from_ms<t<=to_ms]
        report=run_professional_batch('2026-01-01T00:00:00Z','2026-01-03T00:00:00Z',candle_fetcher=candles,funding_fetcher=funding)
        self.assertEqual(report['account_count'],30)
        self.assertEqual(report['mode'],'PAPER_ONLY_NO_ORDERS')
        self.assertEqual(report['accounts']['DONCHIAN_ENSEMBLE_BTC_1H']['starting_balance_usdt'],1000)
        self.assertEqual(report['strategy_totals']['HOLY_GRAIL']['accounts'],10)

    def test_runner_rejects_missing_funding(self):
        def candles(*args,**kwargs): return []
        with self.assertRaises(RuntimeError):
            run_professional_batch('2026-01-01T00:00:00Z','2026-01-02T00:00:00Z',candle_fetcher=candles,funding_fetcher=lambda *a: [])

if __name__=='__main__': unittest.main()