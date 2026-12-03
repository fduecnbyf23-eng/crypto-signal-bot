import unittest
from datetime import datetime, timezone
from research.unified_paper_simulator.chart_pattern_runner import run_chart_pattern_forward, _account_summary
from research.unified_paper_simulator.chart_pattern_execution import fresh_chart_pattern_account
from research.unified_paper_simulator.chart_patterns import CONFIGS

class ChartPatternRunnerTests(unittest.TestCase):
    def test_report_drawdown_is_cumulative_and_metrics_include_trades(self):
        account=fresh_chart_pattern_account(CONFIGS[0]['id'],'baseline')
        account['trades']=[{'net_pnl_usdt':-2.0},{'net_pnl_usdt':1.0}]
        account['balance_usdt']=999.0
        account['realized_pnl_usdt']=-1.0
        metrics=_account_summary(account,{s:100.0 for s in account['symbols']})
        self.assertEqual(metrics['max_drawdown_usdt'],2.0)
        self.assertEqual(metrics['closed_trades'],2)
        self.assertEqual(metrics['wins'],1)

    def test_forward_runner_creates_ten_accounts_using_live_quote_injection(self):
        now=int(datetime(2026,1,10,0,5,tzinfo=timezone.utc).timestamp()*1000)
        def candles(inst,tf,start,end,price_type='trade'):
            step={'1m':60000,'1H':3600000,'4H':14400000}[tf]
            out=[]; ts=start
            while ts<end:
                out.append({'ts':ts,'open':100.0,'high':101.0,'low':99.0,'close':100.0,
                    'volume':1.0,'volume_currency':1.0,'volume_quote':100.0,'confirm':True})
                ts+=step
            return out
        def ticker(inst,price_type='trade'):
            return {'instrument':inst,'price':100.0,'ts':now,'price_type':price_type}
        report=run_chart_pattern_forward(now_ms=now,candle_fetcher=candles,
            funding_fetcher=lambda *a:[],ticker_fetcher=ticker)
        self.assertEqual(report['account_count'],10)
        self.assertEqual(report['execution_type'],'LIVE_PUBLIC_TICKER_FORWARD_PAPER_NOT_HISTORICAL_BACKTEST')
        self.assertEqual(report['mode'],'PAPER_ONLY_NO_ORDERS')
        self.assertEqual(report['accounts']['rounding_top_mark_1h:baseline']['closed_trades'],0)

    def test_existing_state_with_wrong_accounts_is_rejected(self):
        from research.unified_paper_simulator.chart_pattern_runner import _load_state
        import tempfile, json, os
        with tempfile.TemporaryDirectory() as folder:
            path=os.path.join(folder,'state.json')
            with open(path,'w') as h: json.dump({'mode':'PAPER_ONLY_NO_ORDERS','accounts':{}},h)
            with self.assertRaises(ValueError): _load_state(path)

if __name__=='__main__': unittest.main()