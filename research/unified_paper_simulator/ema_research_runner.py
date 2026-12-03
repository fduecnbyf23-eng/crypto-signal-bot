"""Source-faithful public-data runner for the recovered 15m EMA/RSI research families."""
from __future__ import annotations
import json, os
from datetime import datetime, timezone
from typing import Callable
from . import legacy_15m_strategy_source as bt
from . import ema_volume_bollinger_source as evb
from . import ema_filter_study_source as efs
from .okx_public_data import fetch_candles, fetch_funding

NOTIONAL_USDT=10.0
START_BALANCE_USDT=1000.0
WARMUP_BARS=260

def _utc_ms(value):
    parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    if parsed.tzinfo is None: raise ValueError("Dates must include timezone")
    return int(parsed.astimezone(timezone.utc).timestamp()*1000)

def _bars(rows):
    out=[{"ts":int(x["ts"]),"o":float(x["open"]),"h":float(x["high"]),"l":float(x["low"]),"c":float(x["close"]),"v":float(x["volume"])} for x in rows]
    if len(out)<100: raise ValueError("15m source requires at least 100 candles")
    return out

def _data_shell(bars,funding,signals):
    return {"bars":bars,"bar_map":{x["ts"]:x for x in bars},
        "next_bar":{bars[i]["ts"]:bars[i+1] for i in range(len(bars)-1)},
        "signals":signals,"funding":funding,"funding_times":[x[0] for x in funding]}

def _account(family,variant,segment,trades):
    balance=START_BALANCE_USDT; peak=balance; dd=0.0; unreal=0.0
    wins=losses=draws=closed=0; gp=gl=0.0; out=[]
    for t in trades:
        pnl=NOTIONAL_USDT*float(t["net_return_pct"])/100.0
        row=dict(t); row["estimated_net_pnl_usdt"]=round(pnl,10); row["notional_usdt"]=NOTIONAL_USDT
        if t.get("exit_reason")=="OPEN_AT_END_MARK_TO_CLOSE":
            unreal+=pnl; row["status"]="OPEN"
        else:
            closed+=1; balance+=pnl
            if pnl>1e-12: wins+=1; gp+=pnl
            elif pnl<-1e-12: losses+=1; gl+=abs(pnl)
            else: draws+=1
            peak=max(peak,balance); dd=max(dd,peak-balance)
        out.append(row)
    return {"strategy_family":family,"variant":variant,"segment":segment,
        "mode":"PAPER_ONLY_NO_ORDERS","starting_balance_usdt":START_BALANCE_USDT,
        "balance_usdt":round(balance,10),"realized_pnl_usdt":round(balance-START_BALANCE_USDT,10),
        "unrealized_pnl_usdt_estimate":round(unreal,10),"equity_estimate_usdt":round(balance+unreal,10),
        "notional_per_trade_usdt":NOTIONAL_USDT,"closed_trades":closed,
        "open_trades":sum(1 for x in out if x.get("status")=="OPEN"),
        "wins":wins,"losses":losses,"draws":draws,
        "win_rate_pct":round(100*wins/closed,4) if closed else None,
        "profit_factor":round(gp/gl,6) if gl else ("INF" if gp else None),
        "max_drawdown_usdt":round(dd,10),"trades":out}

def _legacy_data(symbol,bars,h1,h4,funding,include_last=False):
    c1,e1=bt.higher_lookup(h1,3600000); c4,e4=bt.higher_lookup(h4,14400000)
    adx=bt.adx_series(bars); hist=[]; signals={}
    for i in range(99,len(bars) if include_last else len(bars)-1):
        ind=bt.indicators(bars,i)
        if ind:
            sig=bt.make_signal(bars,i,ind,adx,h1,h4,e1,e4,c1,c4,hist)
            hist.append(ind["atr_pct"])
            if sig: signals[bars[i]["ts"]]=sig
    return _data_shell(bars,funding,signals)

def _fetch_market_data(start_ms,end_ms,candle_fetcher,funding_fetcher):
    data={}; meta={}
    for symbol in bt.SYMBOLS:
        inst=symbol+"-SWAP"
        fund_rows=funding_fetcher(inst,max(0,start_ms-260*14400000),end_ms)
        funding=sorted((int(x["ts"]),float(x["rate"])) for x in fund_rows)
        loaded={}
        for tf,interval in (("15m",900000),("1H",3600000),("4H",14400000)):
            warm=max(0,start_ms-WARMUP_BARS*interval)
            rows=candle_fetcher(inst,tf,warm,end_ms,price_type="trade")
            if any(int(y["ts"])-int(x["ts"])!=interval for x,y in zip(rows,rows[1:])):
                raise RuntimeError("Candle gap: "+inst+" "+tf)
            loaded[tf]=_bars(rows)
        data[symbol]={"bars":loaded["15m"],"h1":loaded["1H"],"h4":loaded["4H"],"funding":funding}
        meta[symbol]={"15m_bars":len(loaded["15m"]),"1h_bars":len(loaded["1H"]),"4h_bars":len(loaded["4H"]),"funding_records":len(funding)}
    return data,meta

def run_ema_research_batch(start_utc,end_utc,*,candle_fetcher:Callable=fetch_candles,funding_fetcher:Callable=fetch_funding):
    start_ms,end_ms=_utc_ms(start_utc),_utc_ms(end_utc)
    if end_ms<=start_ms: raise ValueError("end_utc must be after start_utc")
    raw,meta=_fetch_market_data(start_ms,end_ms,candle_fetcher,funding_fetcher)
    legacy={}; filter_data={}; ema_data={}
    for symbol,x in raw.items():
        legacy[symbol]=_legacy_data(symbol,x["bars"],x["h1"],x["h4"],x["funding"])
        filter_data[symbol]=_data_shell(x["bars"],x["funding"],efs.build_signals(x["bars"],x["h1"],x["h4"]))
    accounts=[]
    for variant in ("baseline","mtf","adx","volume","sr","volatility","all_filters"):
        trades=bt.simulate({s:{**x,"bars":[b for b in x["bars"] if start_ms<=b["ts"]<end_ms],
            "bar_map":{k:v for k,v in x["bar_map"].items() if start_ms<=k<end_ms},
            "next_bar":{k:v for k,v in x["next_bar"].items() if start_ms<=k<end_ms and v["ts"]<end_ms},
            "signals":{k:v for k,v in x["signals"].items() if start_ms<=k<end_ms}} for s,x in legacy.items()},variant)
        accounts.append(_account("EMA_RSI_VOLUME_LEGACY",variant,"requested_period",trades))
    for variant,filters in efs.VARIANTS.items():
        metrics,trades,counts=efs.run_variant(filter_data,start_ms,end_ms,filters)
        acc=_account("EMA_FILTER_STUDY",variant,"requested_period",trades); acc["candidate_signals_by_symbol"]=counts
        acc["source_metrics"]=metrics; accounts.append(acc)
    for strategy in ("ema_rsi_volume","bollinger_macd"):
        for symbol,x in raw.items():
            ema_data[symbol]=_data_shell(x["bars"],x["funding"],evb.make_signals(x["bars"],strategy))
        _,trades=evb.run_window(ema_data,start_ms,end_ms)
        accounts.append(_account(strategy.upper(),strategy,"requested_period",trades))
    return {"schema_version":1,"mode":"PAPER_ONLY_NO_ORDERS",
        "generated_utc":datetime.now(timezone.utc).isoformat(),
        "start_utc":datetime.fromtimestamp(start_ms/1000,timezone.utc).isoformat(),
        "end_utc_exclusive":datetime.fromtimestamp(end_ms/1000,timezone.utc).isoformat(),
        "symbols":list(bt.SYMBOLS),"market":"OKX USDT-SWAP","timeframe":"15m signals with 1H/4H context",
        "account_count":len(accounts),"data_quality":meta,"accounts":accounts}

def save_report(path,report):
    if report.get("mode")!="PAPER_ONLY_NO_ORDERS": raise ValueError("Refusing non-paper report")
    folder=os.path.dirname(path)
    if folder: os.makedirs(folder,exist_ok=True)
    tmp=path+".tmp"
    with open(tmp,"w",encoding="utf-8") as h: json.dump(report,h,ensure_ascii=False,indent=2,allow_nan=False); h.write("\\n")
    os.replace(tmp,path)

def main():
    import argparse
    p=argparse.ArgumentParser(description="EMA/RSI/volume, Bollinger/MACD and filter study PAPER batch")
    p.add_argument("--start-utc",required=True); p.add_argument("--end-utc",required=True); p.add_argument("--output",default="reports/unified_ema_research_report.json")
    a=p.parse_args(); report=run_ema_research_batch(a.start_utc,a.end_utc); save_report(a.output,report)
    print("EMA_RESEARCH_PAPER_COMPLETE accounts="+str(report["account_count"]))

if __name__=="__main__": main()
