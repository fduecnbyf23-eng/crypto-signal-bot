"""Incremental forward PAPER monitor for the eight OKX derivatives filter variants."""
from __future__ import annotations
import json, os
from collections import defaultdict
from datetime import datetime, timezone
from typing import Callable

from . import derivatives_filters_source as source
from . import legacy_15m_strategy_source as bt
from .ema_research_runner import _bars, _legacy_data
from .okx_public_data import fetch_latest_confirmed_candles, fetch_funding, fetch_candles
from .okx_derivatives_public import fetch_latest_derivatives_metrics
from .live_state import MODE

VERSION=1
WARMUP=300
INTERVAL=900000
VARIANTS=("baseline","oi_taker","taker_only","oi_only","top_position",
          "top_account","all_account","combined")


def _bars_higher(rows,interval):
    out=[{"ts":int(x["ts"]),"o":float(x["open"]),"h":float(x["high"]),
        "l":float(x["low"]),"c":float(x["close"]),"v":float(x["volume"])} for x in rows]
    if len(out)<100 or any(b["ts"]-a["ts"]!=interval for a,b in zip(out,out[1:])):
        raise RuntimeError("Higher timeframe candle gap or insufficient warmup")
    return out


def _fresh_state():
    return {"schema_version":VERSION,"mode":MODE,"strategy_id":"DERIVATIVES_FILTERS_8",
        "accounts":{v:{"balance":1000.0,"trades":[],"open":{},"pending":{},
            "daily_entries":{},"cursors":{}} for v in VARIANTS}}


def load_state(path):
    if not os.path.exists(path): return _fresh_state()
    with open(path,encoding="utf-8") as f: state=json.load(f)
    if (state.get("schema_version")!=VERSION or state.get("mode")!=MODE
        or state.get("strategy_id")!="DERIVATIVES_FILTERS_8"
        or set(state.get("accounts",{}))!=set(VARIANTS)):
        raise ValueError("Derivatives filter state mismatch; refusing reset")
    for variant,account in state["accounts"].items():
        if not isinstance(account.get("trades"),list) or set(account.get("cursors",{}))-set(bt.SYMBOLS):
            raise ValueError("Invalid derivatives filter account "+variant)
    return state


def save_state(path,state):
    if state.get("mode")!=MODE or state.get("schema_version")!=VERSION:
        raise ValueError("Refusing non-PAPER derivatives state")
    folder=os.path.dirname(path)
    if folder: os.makedirs(folder,exist_ok=True)
    tmp=path+".tmp"
    with open(tmp,"w",encoding="utf-8") as f:
        json.dump(state,f,ensure_ascii=False,indent=2,allow_nan=False); f.write("\n")
    os.replace(tmp,path)


def _signal_pass(variant,sig):
    return variant=="baseline" or bool(sig.get(variant,False))


def _funding_sum(funding,entry_ts,exit_ts):
    return sum(rate for ts,rate in funding if entry_ts<ts<=exit_ts),sum(1 for ts,_ in funding if entry_ts<ts<=exit_ts)


def _close(account,variant,symbol,pos,raw_exit,exit_ts,reason,funding):
    d=1 if pos["direction"]=="LONG" else -1
    gross=d*(raw_exit-pos["entry"])/pos["entry"]
    funding_sum,nfund=_funding_sum(funding,int(pos["entry_ts"]),exit_ts)
    funding_cost=d*funding_sum
    costs=2*(bt.FEE_SIDE+bt.SLIPPAGE_SIDE)
    net=gross-costs-funding_cost
    risk=float(pos["risk"])/float(pos["entry"])
    net_r=net/risk if risk else 0.0
    account["trades"].append({
        "symbol":symbol,"variant":variant,"direction":pos["direction"],
        "signal_time_ms":int(pos["signal_ts"]),"entry_time_ms":int(pos["entry_ts"]),
        "exit_time_ms":int(exit_ts),"entry":float(pos["entry"]),"exit":float(raw_exit),
        "exit_reason":reason,"gross_return_pct":gross*100,
        "fees_and_slippage_pct":costs*100,"funding_cost_pct":funding_cost*100,
        "net_return_pct":net*100,"net_R":net_r,"bars_held":max(1,(exit_ts-int(pos["entry_ts"]))//INTERVAL+1),
        "funding_settlements":nfund,"estimated_net_pnl_usdt":None,
        "status":"CLOSED"})
    del account["open"][symbol]


def _manage_position(account,variant,symbol,pos,candle,ts,funding):
    d=1 if pos["direction"]=="LONG" else -1
    sl=candle["l"]<=pos["stop"] if d==1 else candle["h"]>=pos["stop"]
    tp=candle["h"]>=pos["target"] if d==1 else candle["l"]<=pos["target"]
    if sl:
        raw=min(candle["o"],pos["stop"]) if d==1 else max(candle["o"],pos["stop"])
        _close(account,variant,symbol,pos,raw,ts,"STOP_AND_TARGET_SAME_CANDLE_STOP_ASSUMED" if tp else "STOP",funding)
        return True
    if tp:
        _close(account,variant,symbol,pos,pos["target"],ts,"TARGET",funding)
        return True
    return False


def _metrics(variant,account,data,funding_by_symbol):
    trades=account["trades"]
    wins=[x for x in trades if x["net_R"]>1e-12]
    losses=[x for x in trades if x["net_R"]<-1e-12]
    gp=sum(x["net_R"] for x in wins); gl=abs(sum(x["net_R"] for x in losses))
    unreal=0.0; open_rows=[]
    for symbol,pos in account["open"].items():
        mark=float(data[symbol]["bars"][-1]["c"])
        d=1 if pos["direction"]=="LONG" else -1
        fsum,nfund=_funding_sum(funding_by_symbol[symbol],int(pos["entry_ts"]),
                                int(data[symbol]["bars"][-1]["ts"])+INTERVAL)
        net=d*(mark-pos["entry"])/pos["entry"]-2*(bt.FEE_SIDE+bt.SLIPPAGE_SIDE)-d*fsum
        risk=float(pos["risk"])/float(pos["entry"])
        net_r=net/risk if risk else 0.0
        unreal+=net_r
        open_rows.append({"symbol":symbol,"direction":pos["direction"],"entry":pos["entry"],
            "mark_close":mark,"unrealized_net_R_estimate":net_r,"funding_settlements":nfund})
    peak=equity=dd=0.0
    for trade in sorted(trades,key=lambda x:int(x["exit_time_ms"])):
        equity+=float(trade["net_R"])
        peak=max(peak,equity); dd=max(dd,peak-equity)
    closed=len(trades)
    return {"strategy_id":variant,"mode":MODE,"account_scope":"ONE_SHARED_PORTFOLIO_FIVE_SWAP_SYMBOLS",
        "starting_balance_usdt":None,"balance_usdt":None,
        "position_sizing":"NOT_DEFINED_BY_SOURCE; report in R only",
        "closed_trades":closed,"wins":len(wins),"losses":len(losses),
        "draws":closed-len(wins)-len(losses),
        "win_rate_pct":100*len(wins)/closed if closed else None,
        "net_R":sum(float(x["net_R"]) for x in trades),
        "unrealized_net_R_estimate":unreal,"equity_R_estimate":sum(float(x["net_R"]) for x in trades)+unreal,
        "profit_factor":gp/gl if gl else ("INF" if gp else None),
        "max_drawdown_R":dd,"open_positions":open_rows,
        "pending_entries":len(account["pending"]),"daily_entry_cap":15,"trades":trades}


def run_live_cycle(state_path,*,candle_fetcher:Callable=fetch_latest_confirmed_candles,
                   funding_fetcher:Callable=fetch_funding,
                   metrics_fetcher:Callable=fetch_latest_derivatives_metrics,
                   history_fetcher:Callable=fetch_candles):
    state=load_state(state_path); data={}; metric_quality={}
    now=int(datetime.now(timezone.utc).timestamp()*1000)
    saved_cursors=[int(value) for account in state["accounts"].values()
                   for value in account.get("cursors",{}).values()]
    for symbol in bt.SYMBOLS:
        instrument=symbol+"-SWAP"
        rows15=candle_fetcher(instrument,"15m",price_type="trade",limit=WARMUP)
        rows1=candle_fetcher(instrument,"1H",price_type="trade",limit=WARMUP)
        rows4=candle_fetcher(instrument,"4H",price_type="trade",limit=WARMUP)
        if saved_cursors:
            oldest_cursor=min(saved_cursors)
            if not any(int(row["ts"])==oldest_cursor for row in rows15):
                start15=max(0,oldest_cursor-WARMUP*INTERVAL)
                end15=now-(now%INTERVAL)
                rows15=history_fetcher(instrument,"15m",start15,end15,price_type="trade")
            if not any(int(row["ts"])==oldest_cursor for row in rows1):
                start1=max(0,(oldest_cursor//3600000-WARMUP)*3600000)
                end1=now-(now%3600000)
                rows1=history_fetcher(instrument,"1H",start1,end1,price_type="trade")
            if not any(int(row["ts"])==oldest_cursor for row in rows4):
                start4=max(0,(oldest_cursor//14400000-WARMUP)*14400000)
                end4=now-(now%14400000)
                rows4=history_fetcher(instrument,"4H",start4,end4,price_type="trade")
        if saved_cursors and not all(any(int(row["ts"])==oldest_cursor for row in rows)
                                     for rows in (rows15,rows1,rows4)):
            raise RuntimeError("Historical candles do not cover derivatives cursor: "+variant if False else "Historical candles do not cover derivatives portfolio cursor")
        bars=_bars(rows15); h1=_bars_higher(rows1,3600000); h4=_bars_higher(rows4,14400000)
        metrics=metrics_fetcher(instrument)
        base=_legacy_data(symbol,bars,h1,h4,[],include_last=True)
        signals={}
        for ts,sig in base["signals"].items():
            joined=source.get_features(metrics,int(ts)+INTERVAL,sig["direction"])
            if joined is not None:
                signals[int(ts)]={**sig,**joined}
        data[symbol]={"bars":bars,"signals":signals}
        metric_quality[symbol]={name:len(item["rows"]) for name,item in metrics.items()}
    for symbol in bt.SYMBOLS:
        stamps=[int(x["ts"]) for x in data[symbol]["bars"]]
        if stamps!=[int(x["ts"]) for x in data[bt.SYMBOLS[0]]["bars"]]:
            raise RuntimeError("Derivatives filter symbol candles are not aligned")
    funding_by_symbol={}
    for symbol in bt.SYMBOLS:
        oldest=[int(pos["entry_ts"]) for account in state["accounts"].values()
            for sym,pos in account["open"].items() if sym==symbol]
        start=max(0,min(oldest)-bt.FUNDING_INTERVAL_MS) if oldest else max(0,now-WARMUP*INTERVAL)
        rows=funding_fetcher(symbol+"-SWAP",start,now)
        funding=sorted((int(x["ts"]),float(x["rate"])) for x in rows)
        if not funding: raise RuntimeError("Missing OKX funding for derivatives filter "+symbol)
        if any(b[0]-a[0]>10*60*60*1000 for a,b in zip(funding,funding[1:])):
            raise RuntimeError("Funding history gap for derivatives filter "+symbol)
        funding_by_symbol[symbol]=funding

    initialized=processed=0; reports={}
    for variant,account in state["accounts"].items():
        if not account["cursors"]:
            account["cursors"]={s:int(data[s]["bars"][-1]["ts"]) for s in bt.SYMBOLS}
            initialized+=len(bt.SYMBOLS)
            continue
        if set(account["cursors"])!=set(bt.SYMBOLS) or len(set(account["cursors"].values()))!=1:
            raise RuntimeError("Derivatives portfolio cursor mismatch: "+variant)
        cursor=next(iter(account["cursors"].values()))
        index_maps={s:{int(b["ts"]):i for i,b in enumerate(data[s]["bars"])} for s in bt.SYMBOLS}
        if any(cursor not in index_maps[s] for s in bt.SYMBOLS):
            raise RuntimeError("Derivatives portfolio cursor outside retained candles: "+variant)
        start_i=index_maps[bt.SYMBOLS[0]][cursor]+1
        for i in range(start_i,len(data[bt.SYMBOLS[0]]["bars"])):
            ts=int(data[bt.SYMBOLS[0]]["bars"][i]["ts"])
            day=datetime.fromtimestamp(ts/1000,timezone.utc).date().isoformat()
            exited=set()
            for symbol in bt.SYMBOLS:
                candle=data[symbol]["bars"][index_maps[symbol][ts]]
                pos=account["open"].get(symbol)
                if pos and _manage_position(account,variant,symbol,pos,candle,ts,funding_by_symbol[symbol]):
                    exited.add(symbol)
            for symbol in bt.SYMBOLS:
                if symbol in exited or symbol in account["open"]:
                    continue
                pending=account["pending"].get(symbol)
                if pending and int(pending["signal_ts"])+INTERVAL==ts:
                    if int(account["daily_entries"].get(day,0))<15:
                        direction=pending["direction"]; entry=float(data[symbol]["bars"][index_maps[symbol][ts]]["o"])
                        risk=float(pending["atr"])*1.5
                        if entry>0 and risk>0:
                            d=1 if direction=="LONG" else -1
                            account["open"][symbol]={"direction":direction,"entry":entry,"entry_ts":ts,
                                "signal_ts":pending["signal_ts"],"risk":risk,
                                "stop":entry-d*risk,"target":entry+d*2*risk}
                            account["daily_entries"][day]=int(account["daily_entries"].get(day,0))+1
                    account["pending"].pop(symbol,None)
            # Check freshly entered positions on the entry candle, as the frozen
            # batch engine does when it reaches the next candle's event.
            for symbol in bt.SYMBOLS:
                if symbol not in account["open"] or symbol in exited: continue
                if account["open"][symbol]["entry_ts"]!=ts: continue
                candle=data[symbol]["bars"][index_maps[symbol][ts]]
                if _manage_position(account,variant,symbol,account["open"][symbol],candle,ts,funding_by_symbol[symbol]):
                    exited.add(symbol)
            for symbol in bt.SYMBOLS:
                if symbol in exited or symbol in account["open"] or symbol in account["pending"]:
                    continue
                sig=data[symbol]["signals"].get(ts)
                if int(account["daily_entries"].get(day,0))<15 and sig and _signal_pass(variant,sig):
                    account["pending"][symbol]={"signal_ts":ts,"direction":sig["direction"],"atr":sig["atr"]}
            account["cursors"]={s:ts for s in bt.SYMBOLS}
            processed+=1
        today=datetime.now(timezone.utc).date().isoformat()
        account["daily_entries"]={k:v for k,v in account["daily_entries"].items() if k>=today}
        reports[variant]=_metrics(variant,account,data,funding_by_symbol)
    # Build reports for warmup accounts too.
    for variant,account in state["accounts"].items():
        if variant not in reports:
            reports[variant]=_metrics(variant,account,data,funding_by_symbol)
    report={"schema_version":1,"mode":MODE,"generated_utc":datetime.now(timezone.utc).isoformat(),
        "status":"WARMUP_ONLY" if initialized and processed==0 else "LIVE_INCREMENTAL_PAPER",
        "initialized_cursors":initialized,"new_closed_candles_processed":processed,
        "account_count":len(reports),"variants":list(VARIANTS),
        "closed_trades":sum(x["closed_trades"] for x in reports.values()),
        "metric_records_by_symbol":metric_quality,
        "notional_per_trade_usdt":None,"position_sizing":"NOT_DEFINED_BY_SOURCE; results reported in R only",
        "accounts":reports,"safety":{"real_orders":False,"private_credentials":False,"telegram":False}}
    save_state(state_path,state); return report
