"""Public-data historical runner for the frozen MFI/OBV confirmation study."""
from __future__ import annotations
import json, os, bisect
from datetime import datetime, timezone
from typing import Callable
from . import mfi_obv_source as source
from .okx_public_data import fetch_candles, fetch_funding

NOTIONAL_USDT=10.0
START_BALANCE_USDT=1000.0
WARMUP_BARS=260

def _utc_ms(value):
    parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    if parsed.tzinfo is None: raise ValueError("Dates must include timezone")
    return int(parsed.astimezone(timezone.utc).timestamp()*1000)

def _to_bars(rows,market):
    volume_key="volume" if market=="SPOT" else "volume_currency"
    bars=[{"ts":int(x["ts"]),"o":float(x["open"]),"h":float(x["high"]),"l":float(x["low"]),"c":float(x["close"]),"v":float(x[volume_key])} for x in rows]
    if len(bars)<120: raise ValueError("MFI/OBV source requires at least 120 candles")
    if any(b["v"]<=0 for b in bars): raise ValueError("Non-positive source volume; fail closed")
    return bars

def _account(strategy,market,symbol,tf,segment,trades):
    balance=START_BALANCE_USDT; peak=balance; dd=0.0; unreal=0.0
    wins=losses=draws=closed=0; gp=gl=0.0; records=[]
    for trade in trades:
        pnl=NOTIONAL_USDT*float(trade["net_return_pct"])/100.0
        item=dict(trade); item["estimated_net_pnl_usdt"]=round(pnl,10); item["notional_usdt"]=NOTIONAL_USDT
        if trade["exit"]=="OPEN_MARK_TO_CLOSE":
            unreal+=pnl; item["status"]="OPEN"
        else:
            closed+=1; balance+=pnl
            if pnl>1e-12: wins+=1; gp+=pnl
            elif pnl<-1e-12: losses+=1; gl+=abs(pnl)
            else: draws+=1
            peak=max(peak,balance); dd=max(dd,peak-balance)
        records.append(item)
    equity=balance+unreal
    return {"strategy_id":strategy,"market":market,"symbol":symbol,"timeframe":tf,"segment":segment,
        "mode":"PAPER_ONLY_NO_ORDERS","starting_balance_usdt":START_BALANCE_USDT,
        "balance_usdt":round(balance,10),"realized_pnl_usdt":round(balance-START_BALANCE_USDT,10),
        "unrealized_pnl_usdt_estimate":round(unreal,10),"equity_estimate_usdt":round(equity,10),
        "notional_per_trade_usdt":NOTIONAL_USDT,"closed_trades":closed,
        "open_trades":sum(1 for t in records if t.get("status")=="OPEN"),"wins":wins,"losses":losses,"draws":draws,
        "win_rate_pct":round(100*wins/closed,4) if closed else None,
        "profit_factor":round(gp/gl,6) if gl else ("INF" if gp else None),
        "max_drawdown_usdt":round(dd,10),"trades":records}

def run_mfi_obv_batch(start_utc,end_utc,*,symbols=tuple(source.SYMBOLS),markets=("SPOT","SWAP"),
                      timeframes=tuple(source.TIMEFRAMES),candle_fetcher:Callable=fetch_candles,
                      funding_fetcher:Callable=fetch_funding):
    start_ms,end_ms=_utc_ms(start_utc),_utc_ms(end_utc)
    if end_ms<=start_ms: raise ValueError("end_utc must be after start_utc")
    accounts=[]
    for market in markets:
        if market not in ("SPOT","SWAP"): raise ValueError("market must be SPOT or SWAP")
        for symbol in symbols:
            instrument=symbol if market=="SPOT" else symbol+"-SWAP"
            funding=[]
            if market=="SWAP":
                funding_rows=funding_fetcher(instrument,max(0,start_ms-260*max(source.TIMEFRAMES.values())),end_ms)
                if not funding_rows: raise RuntimeError("Missing SWAP funding history: "+instrument)
                funding=sorted((int(x["ts"]),float(x["rate"])) for x in funding_rows)
            for tf,interval in source.TIMEFRAMES.items():
                if tf not in timeframes: continue
                warm=max(0,start_ms-WARMUP_BARS*interval)
                rows=candle_fetcher(instrument,tf,warm,end_ms,price_type="trade")
                bars=_to_bars(rows,market)
                ind=source.indicators(bars); signals=source.signals_for(bars,ind,"SPOT" if market=="SPOT" else "FUTURES")
                first=bisect.bisect_left([x["ts"] for x in bars],start_ms)
                last=bisect.bisect_left([x["ts"] for x in bars],end_ms)
                period_bars=bars[first:last]; period_signals=signals[first:last]
                split=int(len(period_bars)*source.TRAIN_FRACTION)
                for segment,lo,hi in (("train",0,split),("validation",split,len(period_bars))):
                    segment_bars=period_bars[lo:hi]; segment_signals=period_signals[lo:hi]
                    if not segment_bars: continue
                    for variant in ("BASELINE","MFI","OBV"):
                        trades=source.replay(segment_bars,segment_signals,[x[0] for x in funding],funding,
                            "SPOT" if market=="SPOT" else "FUTURES",variant,interval)
                        accounts.append(_account(variant,market,symbol,tf,segment,trades))
    return {"schema_version":1,"mode":"PAPER_ONLY_NO_ORDERS",
        "generated_utc":datetime.now(timezone.utc).isoformat(),
        "start_utc":datetime.fromtimestamp(start_ms/1000,timezone.utc).isoformat(),
        "end_utc_exclusive":datetime.fromtimestamp(end_ms/1000,timezone.utc).isoformat(),
        "symbols":list(symbols),"markets":list(markets),"timeframes":list(timeframes),
        "strategy_variants":["BASELINE","MFI","OBV"],"account_count":len(accounts),"accounts":accounts}

def save_report(path,report):
    if report.get("mode")!="PAPER_ONLY_NO_ORDERS": raise ValueError("Refusing non-paper report")
    folder=os.path.dirname(path)
    if folder: os.makedirs(folder,exist_ok=True)
    tmp=path+".tmp"
    with open(tmp,"w",encoding="utf-8") as h: json.dump(report,h,ensure_ascii=False,indent=2,allow_nan=False); h.write("\\n")
    os.replace(tmp,path)

def main():
    import argparse
    p=argparse.ArgumentParser(description="MFI/OBV historical PAPER batch")
    p.add_argument("--start-utc",required=True); p.add_argument("--end-utc",required=True)
    p.add_argument("--symbols",default=",".join(source.SYMBOLS)); p.add_argument("--markets",default="SPOT,SWAP")
    p.add_argument("--timeframes",default="15m,1H,4H"); p.add_argument("--output",default="reports/unified_mfi_obv_report.json")
    a=p.parse_args(); report=run_mfi_obv_batch(a.start_utc,a.end_utc,
        symbols=tuple(x.strip() for x in a.symbols.split(",") if x.strip()),
        markets=tuple(x.strip() for x in a.markets.split(",") if x.strip()),
        timeframes=tuple(x.strip() for x in a.timeframes.split(",") if x.strip()))
    save_report(a.output,report); print("MFI_OBV_PAPER_COMPLETE accounts="+str(report["account_count"]))

if __name__=="__main__": main()
