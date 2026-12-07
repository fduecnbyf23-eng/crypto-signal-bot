"""Current-quote forward PAPER monitor for the five frozen chart-pattern candidates.

This is deliberately a forward snapshot monitor, not a historical backtest:
the source enters at the first live ticker quote after a signal, which cannot
be reconstructed from OHLC candles alone.
"""
from __future__ import annotations
import json, os
from datetime import datetime, timezone
from typing import Callable
from .chart_patterns import CONFIGS, SYMBOLS, BAR_MS
from .chart_pattern_execution import (fresh_chart_pattern_account, process_chart_pattern_account, chart_pattern_account_metrics, COST_SCENARIOS)
from .okx_public_data import fetch_candles, fetch_funding, fetch_ticker

def _now_ms():
    return int(datetime.now(timezone.utc).timestamp()*1000)

def _load_state(path):
    if not path or not os.path.exists(path):
        return {"schema_version":1,"mode":"PAPER_ONLY_NO_ORDERS","accounts":{
            cfg["id"]+":"+scenario:fresh_chart_pattern_account(cfg["id"],scenario)
            for cfg in CONFIGS for scenario in COST_SCENARIOS}}
    with open(path,encoding="utf-8") as h: state=json.load(h)
    expected={cfg["id"]+":"+scenario for cfg in CONFIGS for scenario in COST_SCENARIOS}
    if state.get("mode")!="PAPER_ONLY_NO_ORDERS" or set(state.get("accounts",{}))!=expected:
        raise ValueError("Unexpected chart-pattern state; refusing reset or overwrite")
    return state

def _account_summary(account, mark_prices):
    metrics=chart_pattern_account_metrics(account,mark_prices)
    trades=account["trades"]
    wins=[t for t in trades if float(t["net_pnl_usdt"])>1e-12]
    losses=[t for t in trades if float(t["net_pnl_usdt"])<-1e-12]
    gp=sum(float(t["net_pnl_usdt"]) for t in wins)
    gl=abs(sum(float(t["net_pnl_usdt"]) for t in losses))
    running=float(account["starting_balance_usdt"]); peak=running; dd=0.0
    for trade in trades:
        running+=float(trade["net_pnl_usdt"])
        peak=max(peak,running)
        dd=max(dd,peak-running)
    metrics.update({"profit_factor":round(gp/gl,6) if gl else ("INF" if gp else None),
        "max_drawdown_usdt":round(dd,10),"draws":len(trades)-len(wins)-len(losses),
        "win_rate_pct":round(100*len(wins)/len(trades),4) if trades else None,
        "trades":trades})
    return metrics

def run_chart_pattern_forward(*, state_path=None, now_ms=None, candle_fetcher:Callable=fetch_candles,
                              funding_fetcher:Callable=fetch_funding, ticker_fetcher:Callable=fetch_ticker):
    now_ms=_now_ms() if now_ms is None else int(now_ms)
    state=_load_state(state_path)
    signal_data={}; trigger_data={}; quotes={}; funding_data={}
    for cfg in CONFIGS:
        tf=cfg["timeframe"]; interval=BAR_MS[tf]; end=(now_ms//interval)*interval
        start=max(0,end-(200 if tf=="1H" else 150)*interval)
        for symbol in SYMBOLS:
            key=(symbol,tf,cfg["basis"])
            if key not in signal_data:
                signal_data[key]=candle_fetcher(symbol,tf,start,end,price_type=cfg["basis"])
    trigger_end=(now_ms//60000)*60000
    for symbol in SYMBOLS:
        # Normally only the latest five hours are needed. If a PAPER position
        # survived a failed/stopped cycle, replay every confirmed 1m candle
        # since its persisted cursor so exits and funding are not skipped.
        # This preserves state rather than resetting an old cursor.
        active_cursors=[]
        for account in state["accounts"].values():
            book=account["symbols"][symbol]
            if book["position"] is not None:
                cursor=book["last_trigger_candle"]
                if cursor is None:
                    cursor=(int(book["position"]["entry_ts"])//60000)*60000
                active_cursors.append(int(cursor))
        trigger_start=(min(active_cursors) if active_cursors
                       else max(0,trigger_end-300*60000))
        trade_rows=candle_fetcher(symbol,"1m",trigger_start,trigger_end,price_type="trade")
        mark_rows=candle_fetcher(symbol,"1m",trigger_start,trigger_end,price_type="mark")
        trigger_data[symbol]=(trade_rows,mark_rows)
        for basis in ("trade","mark"):
            quotes[(symbol,basis)]=ticker_fetcher(symbol,price_type=basis)
        min_funding=trigger_start-8*3600000
        for account in state["accounts"].values():
            pos=account["symbols"][symbol]["position"]
            if pos is not None:
                min_funding=min(min_funding,int(pos["last_funding_time"])-1)
        funding_data[symbol]=funding_fetcher(symbol,max(0,min_funding),now_ms)
    account_reports={}
    for cfg in CONFIGS:
        for scenario in COST_SCENARIOS:
            account_id=cfg["id"]+":"+scenario
            account=state["accounts"][account_id]
            mark_prices={symbol:float(quotes[(symbol,cfg["basis"])]["price"]) for symbol in SYMBOLS}
            for symbol in SYMBOLS:
                trade_1m,mark_1m=trigger_data[symbol]
                signal_rows=signal_data[(symbol,cfg["timeframe"],cfg["basis"])]
                ticker=quotes[(symbol,cfg["basis"])]
                process_chart_pattern_account(account,cfg,symbol,signal_rows,trade_1m,mark_1m,funding_data[symbol],ticker)
            account_reports[account_id]=_account_summary(account,mark_prices)
    return {"schema_version":1,"mode":"PAPER_ONLY_NO_ORDERS",
        "generated_utc":datetime.fromtimestamp(now_ms/1000,timezone.utc).isoformat(),
        "execution_type":"LIVE_PUBLIC_TICKER_FORWARD_PAPER_NOT_HISTORICAL_BACKTEST",
        "account_count":len(account_reports),"accounts":account_reports,"state":state}

def save_json(path,obj):
    folder=os.path.dirname(path)
    if folder: os.makedirs(folder,exist_ok=True)
    tmp=path+".tmp"
    with open(tmp,"w",encoding="utf-8") as h: json.dump(obj,h,ensure_ascii=False,indent=2,allow_nan=False); h.write("\n")
    os.replace(tmp,path)

def main():
    import argparse
    p=argparse.ArgumentParser(description="Chart-pattern forward PAPER snapshot")
    p.add_argument("--state-input",default="reports/chart_pattern_state.json")
    p.add_argument("--state-output",default="reports/chart_pattern_state.json")
    p.add_argument("--report",default="reports/chart_pattern_forward_report.json")
    a=p.parse_args()
    report=run_chart_pattern_forward(state_path=a.state_input)
    state=report.pop("state")
    save_json(a.state_output,state); save_json(a.report,report)
    print(f"CHART_PATTERN_FORWARD_COMPLETE accounts={report[chr(97)+chr(99)+chr(99)+chr(111)+chr(117)+chr(110)+chr(116)+chr(95)+chr(99)+chr(111)+chr(117)+chr(110)+chr(116)]}")

if __name__=="__main__": main()
