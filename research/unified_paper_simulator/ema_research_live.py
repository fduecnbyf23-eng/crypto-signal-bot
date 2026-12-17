"""Incremental live PAPER adapter for recovered EMA/RSI/volume research.

Each frozen variant owns one shared portfolio across five OKX USDT-SWAP
symbols, with source-defined 15-entry UTC daily cap, next-candle-open entry,
1.5 ATR stop, 2R target, fees, slippage and funding.
"""
from __future__ import annotations
import json, os
from datetime import datetime, timezone
from typing import Callable

from . import legacy_15m_strategy_source as bt
from . import ema_filter_study_source as efs
from . import ema_volume_bollinger_source as evb
from .ema_research_runner import _legacy_data
from .okx_public_data import fetch_latest_confirmed_candles, fetch_funding, fetch_candles
from .live_state import MODE

VERSION=1
WARMUP=260
INTERVAL=900000
LEGACY_VARIANTS=("baseline","mtf","adx","volume","sr","volatility","all_filters")
FILTER_VARIANTS=tuple(efs.VARIANTS)
EVB_VARIANTS=("ema_rsi_volume","bollinger_macd")
ACCOUNT_IDS=tuple("LEGACY:"+x for x in LEGACY_VARIANTS)+tuple("FILTER:"+x for x in FILTER_VARIANTS)+tuple("EVB:"+x for x in EVB_VARIANTS)


def _fresh_state():
    return {"schema_version":VERSION,"mode":MODE,"strategy_id":"EMA_RESEARCH_19_PORTFOLIOS",
        "accounts":{name:{"balance":1000.0,"trades":[],"open":{},"pending":{},
            "daily_entries":{},"cursors":{}} for name in ACCOUNT_IDS}}


def load_state(path):
    if not os.path.exists(path): return _fresh_state()
    with open(path,encoding="utf-8") as f: state=json.load(f)
    if (state.get("schema_version")!=VERSION or state.get("mode")!=MODE
        or state.get("strategy_id")!="EMA_RESEARCH_19_PORTFOLIOS"
        or set(state.get("accounts",{}))!=set(ACCOUNT_IDS)):
        raise ValueError("EMA research state mismatch; refusing reset")
    for name,a in state["accounts"].items():
        if not isinstance(a.get("trades"),list) or float(a.get("balance",-1))<=0:
            raise ValueError("Invalid EMA research account: "+name)
    return state


def save_state(path,state):
    if state.get("mode")!=MODE or state.get("schema_version")!=VERSION:
        raise ValueError("Refusing non-PAPER EMA state")
    folder=os.path.dirname(path)
    if folder: os.makedirs(folder,exist_ok=True)
    tmp=path+".tmp"
    with open(tmp,"w",encoding="utf-8") as f:
        json.dump(state,f,ensure_ascii=False,indent=2,allow_nan=False); f.write("\n")
    os.replace(tmp,path)


def _bars(rows):
    out=[{"ts":int(x["ts"]),"o":float(x["open"]),"h":float(x["high"]),
        "l":float(x["low"]),"c":float(x["close"]),"v":float(x["volume"])} for x in rows]
    if len(out)<120: raise RuntimeError("EMA research requires at least 120 candles")
    if any(x["v"]<=0 for x in out): raise RuntimeError("Non-positive SWAP volume; cycle aborted")
    if any(b["ts"]-a["ts"]!=INTERVAL for a,b in zip(out,out[1:])):
        raise RuntimeError("EMA research 15m candle gap; cycle aborted")
    return out



def _backfill_symbol_market(symbol, cursor, end_ms, historical_fetcher):
    """Load complete history around an old cursor without resetting it."""
    inst = symbol + "-SWAP"
    start_15m = max(0, int(cursor) - WARMUP * INTERVAL)
    bars = _bars(historical_fetcher(inst, "15m", start_15m, end_ms, price_type="trade"))
    h1_end = (end_ms // 3600000) * 3600000
    h1_start = max(0, (int(cursor) // 3600000 - WARMUP) * 3600000)
    h4_end = (end_ms // 14400000) * 14400000
    h4_start = max(0, (int(cursor) // 14400000 - WARMUP) * 14400000)
    if h1_end <= h1_start or h4_end <= h4_start:
        raise RuntimeError("EMA historical backfill range is not sufficient")
    h1 = _bars_higher(historical_fetcher(inst, "1H", h1_start, h1_end, price_type="trade"), 3600000)
    h4 = _bars_higher(historical_fetcher(inst, "4H", h4_start, h4_end, price_type="trade"), 14400000)
    legacy = _legacy_data(symbol, bars, h1, h4, [], include_last=True)
    filter_signals = efs.build_signals(bars, h1, h4, include_last=True)
    evb_signals = {name: evb.make_signals(bars, name, include_last=True) for name in EVB_VARIANTS}
    return {"bars": bars, "legacy": legacy["signals"], "filters": filter_signals, "evb": evb_signals}

def _funding_cash(funding,entry_ts,exit_ts,direction):
    d=1 if direction=="LONG" else -1
    return d*sum(rate for ts,rate in funding if entry_ts<ts<=exit_ts),sum(1 for ts,_ in funding if entry_ts<ts<=exit_ts)


def _signal_pass(account_id,sig):
    family,variant=account_id.split(":",1)
    if family=="LEGACY":
        if variant=="baseline": return True
        if variant=="all_filters": return all(sig[k] for k in ("mtf","adx","volume","sr","volatility"))
        return bool(sig[variant])
    if family=="FILTER":
        return all(sig.get(k,False) for k in efs.VARIANTS[variant])
    return True


def _close(account,account_id,symbol,pos,raw_exit,exit_ts,reason,funding):
    d=1 if pos["direction"]=="LONG" else -1
    gross=d*(raw_exit-pos["entry"])/pos["entry"]
    funding_pnl,nfund=_funding_cash(funding,pos["entry_ts"],exit_ts,pos["direction"])
    costs=2*(bt.FEE_SIDE+bt.SLIPPAGE_SIDE)
    net=gross-costs-funding_pnl
    risk=pos["risk"]/pos["entry"]
    pnl=10.0*net
    account["balance"]+=pnl
    account["trades"].append({
        "symbol":symbol,"variant":account_id,"direction":pos["direction"],
        "signal_time_ms":pos["signal_ts"],"entry_time_ms":pos["entry_ts"],
        "exit_time_ms":exit_ts,"entry":pos["entry"],"exit":raw_exit,
        "exit_reason":reason,"gross_return_pct":gross*100,
        "fees_and_slippage_pct":costs*100,"funding_cost_pct":funding_pnl*100,
        "net_return_pct":net*100,"net_R":net/risk if risk else 0,
        "bars_held":max(1,(exit_ts-pos["entry_ts"])//INTERVAL+1),
        "estimated_net_pnl_usdt":pnl,"balance_after_usdt":account["balance"],
        "funding_settlements":nfund,"status":"CLOSED"})
    del account["open"][symbol]


def _metrics(account_id,account,marks,funding_by_symbol):
    trades=account["trades"]
    wins=[x for x in trades if x["estimated_net_pnl_usdt"]>1e-12]
    losses=[x for x in trades if x["estimated_net_pnl_usdt"]<-1e-12]
    gp=sum(x["estimated_net_pnl_usdt"] for x in wins)
    gl=abs(sum(x["estimated_net_pnl_usdt"] for x in losses))
    unreal=0.0; opens=[]
    for symbol,pos in account["open"].items():
        mark=marks[symbol]; d=1 if pos["direction"]=="LONG" else -1
        fpn,nfund=_funding_cash(funding_by_symbol[symbol],pos["entry_ts"],marks[symbol+"|ts"],pos["direction"])
        net=d*(mark-pos["entry"])/pos["entry"]-2*(bt.FEE_SIDE+bt.SLIPPAGE_SIDE)-fpn
        pnl=10*net; unreal+=pnl
        opens.append({"symbol":symbol,"direction":pos["direction"],"entry":pos["entry"],
            "mark":mark,"unrealized_net_pnl_usdt_estimate":pnl,"funding_settlements":nfund})
    peak=1000.0; dd=0.0
    for trade in trades:
        peak=max(peak,float(trade["balance_after_usdt"]))
        dd=max(dd,peak-float(trade["balance_after_usdt"]))
    closed=len(trades); balance=float(account["balance"])
    return {"strategy_id":account_id,"mode":MODE,"account_scope":"SHARED_FIVE_SYMBOL_PORTFOLIO",
        "starting_balance_usdt":1000.0,"balance_usdt":balance,
        "realized_pnl_usdt":balance-1000.0,"unrealized_pnl_usdt_estimate":unreal,
        "equity_estimate_usdt":balance+unreal,"notional_per_trade_usdt":10.0,
        "closed_trades":closed,"wins":len(wins),"losses":len(losses),
        "draws":closed-len(wins)-len(losses),
        "win_rate_pct":100*len(wins)/closed if closed else None,
        "profit_factor":gp/gl if gl else ("INF" if gp else None),
        "max_drawdown_usdt":dd,"open_positions":opens,
        "pending_entries":len(account["pending"]),"daily_entry_cap":15,"trades":trades}


def run_live_cycle(state_path,*,candle_fetcher:Callable=fetch_latest_confirmed_candles,
                   funding_fetcher:Callable=fetch_funding,
                   historical_fetcher:Callable=fetch_candles):
    state=load_state(state_path); market={}; funding_by_symbol={}
    now=int(datetime.now(timezone.utc).timestamp()*1000)
    for symbol in bt.SYMBOLS:
        inst=symbol+"-SWAP"
        rows=candle_fetcher(inst,"15m",price_type="trade",limit=WARMUP)
        bars=_bars(rows)
        h1=_bars_higher(candle_fetcher(inst,"1H",price_type="trade",limit=WARMUP),3600000)
        h4=_bars_higher(candle_fetcher(inst,"4H",price_type="trade",limit=WARMUP),14400000)
        # Rebuild signals from causally available confirmed candles. Last bar is
        # included only as a signal candidate; it cannot be entered until next bar.
        legacy=_legacy_data(symbol,bars,h1,h4,[],include_last=True)
        filter_signals=efs.build_signals(bars,h1,h4,include_last=True)
        evb_signals={name:evb.make_signals(bars,name,include_last=True) for name in EVB_VARIANTS}
        market[symbol]={"bars":bars,"legacy":legacy["signals"],
            "filters":filter_signals,"evb":evb_signals}
    # A persisted cursor can age out of the latest-candles window. Backfill
    # the exact missing period; never jump a cursor forward or discard trades.
    persisted_cursors = [int(value) for account in state["accounts"].values()
                         for value in account.get("cursors", {}).values()]
    if persisted_cursors and any(value not in {b["ts"] for b in timeline}
                                 for value in persisted_cursors):
        oldest_cursor = min(persisted_cursors)
        end_ms = timeline[-1] + INTERVAL
        for symbol in bt.SYMBOLS:
            market[symbol] = _backfill_symbol_market(symbol, oldest_cursor, end_ms, historical_fetcher)
        timeline = sorted({bar["ts"] for item in market.values() for bar in item["bars"]})

    for symbol in bt.SYMBOLS:
        oldest=[int(p["entry_ts"]) for a in state["accounts"].values()
            for s,p in a["open"].items() if s==symbol]
        start=min(oldest)-1 if oldest else max(0,now-260*14400000)
        rows=funding_fetcher(symbol+"-SWAP",start,now)
        funding=sorted((int(x["ts"]),float(x["rate"])) for x in rows)
        if not funding: raise RuntimeError("Missing public funding for "+symbol+"; cycle aborted")
        if any(b[0]-a[0]>10*60*60*1000 for a,b in zip(funding,funding[1:])):
            raise RuntimeError("Funding coverage gap for "+symbol+"; cycle aborted")
        funding_by_symbol[symbol]=funding
    marks={}
    for symbol in bt.SYMBOLS:
        bars=market[symbol]["bars"]
        marks[symbol]=bars[-1]["c"]; marks[symbol+"|ts"]=bars[-1]["ts"]

    initialized=processed=0
    timeline=sorted({b["ts"] for x in market.values() for b in x["bars"]})
    # Require a common synchronized candle clock; source daily cap and cross-symbol
    # ranking/ordering are portfolio-wide and must not depend on partial data.
    for symbol in bt.SYMBOLS:
        if [b["ts"] for b in market[symbol]["bars"]]!=[b["ts"] for b in market[bt.SYMBOLS[0]]["bars"]]:
            raise RuntimeError("EMA research symbols are not candle-aligned; cycle aborted")

    for account_id,account in state["accounts"].items():
        cursors=account["cursors"]
        if not cursors:
            for symbol in bt.SYMBOLS: cursors[symbol]=timeline[-1]
            initialized+=len(bt.SYMBOLS)
            continue
        if set(cursors)!=set(bt.SYMBOLS): raise RuntimeError("EMA cursor symbol set mismatch")
        if len(set(cursors.values()))!=1: raise RuntimeError("EMA account cursors diverged")
        cursor=next(iter(cursors.values()))
        if cursor not in timeline: raise RuntimeError("EMA cursor outside retained candles; refusing replay")
        start_i=timeline.index(cursor)+1
        for ts in timeline[start_i:]:
            day=datetime.fromtimestamp(ts/1000,timezone.utc).date().isoformat()
            for symbol in bt.SYMBOLS:
                exited_this_candle=False
                bars=market[symbol]["bars"]; i=next(j for j,b in enumerate(bars) if b["ts"]==ts)
                candle=bars[i]; pos=account["open"].get(symbol)
                if pos:
                    fund=funding_by_symbol[symbol]
                    d=1 if pos["direction"]=="LONG" else -1
                    sl=candle["l"]<=pos["stop"] if d==1 else candle["h"]>=pos["stop"]
                    tp=candle["h"]>=pos["target"] if d==1 else candle["l"]<=pos["target"]
                    if sl or tp:
                        raw=(min(candle["o"],pos["stop"]) if d==1 else max(candle["o"],pos["stop"])) if sl else pos["target"]
                        _close(account,account_id,symbol,pos,raw,ts,
                            "STOP_AND_TARGET_SAME_CANDLE_STOP_ASSUMED" if sl and tp else ("STOP" if sl else "TARGET"),fund)
                        exited_this_candle=True
                    else: continue
                # The frozen batch engine never re-enters a symbol on the same candle it exits.
                if exited_this_candle: continue
                pending=account["pending"].get(symbol)
                filled_now=False
                if pending and int(pending["signal_ts"])+INTERVAL==ts and symbol not in account["open"]:
                    if int(account["daily_entries"].get(day,0))<15:
                        direction=pending["direction"]; entry=candle["o"]; risk=float(pending["atr"])*1.5
                        if entry>0 and risk>0:
                            d=1 if direction=="LONG" else -1
                            account["open"][symbol]={"direction":direction,"entry":entry,"entry_ts":ts,
                                "signal_ts":pending["signal_ts"],"risk":risk,
                                "stop":entry-d*risk,"target":entry+d*2*risk}
                            account["daily_entries"][day]=account["daily_entries"].get(day,0)+1
                            filled_now=True
                    account["pending"].pop(symbol,None)
                if filled_now:
                    pos=account["open"][symbol]; d=1 if pos["direction"]=="LONG" else -1
                    sl=candle["l"]<=pos["stop"] if d==1 else candle["h"]>=pos["stop"]
                    tp=candle["h"]>=pos["target"] if d==1 else candle["l"]<=pos["target"]
                    if sl or tp:
                        raw=(min(candle["o"],pos["stop"]) if d==1 else max(candle["o"],pos["stop"])) if sl else pos["target"]
                        _close(account,account_id,symbol,pos,raw,ts,
                            "STOP_AND_TARGET_SAME_CANDLE_STOP_ASSUMED" if sl and tp else ("STOP" if sl else "TARGET"),
                            funding_by_symbol[symbol])
                        exited_this_candle=True
                if exited_this_candle: continue
                # Signal for next candle; the portfolio-wide source cap is applied before queuing.
                if int(account["daily_entries"].get(day,0))<15 and symbol not in account["open"] and symbol not in account["pending"]:
                    sig=None
                    if account_id.startswith("LEGACY:"): sig=market[symbol]["legacy"].get(ts)
                    elif account_id.startswith("FILTER:"): sig=market[symbol]["filters"].get(ts)
                    else: sig=market[symbol]["evb"][account_id.split(":",1)[1]].get(ts)
                    if sig and _signal_pass(account_id,sig):
                        account["pending"][symbol]={"signal_ts":ts,"direction":sig["direction"],"atr":sig["atr"]}
            processed+=1
            for symbol in bt.SYMBOLS: account["cursors"][symbol]=ts
        # Keep only current UTC day counters; the original limit resets at UTC day boundary.
        today=datetime.now(timezone.utc).date().isoformat()
        account["daily_entries"]={k:v for k,v in account["daily_entries"].items() if k>=today}
    accounts={k:_metrics(k,a,marks,funding_by_symbol) for k,a in state["accounts"].items()}
    report={"schema_version":1,"mode":MODE,"generated_utc":datetime.now(timezone.utc).isoformat(),
        "status":"WARMUP_ONLY" if initialized and processed==0 else "LIVE_INCREMENTAL_PAPER",
        "initialized_cursors":initialized,"new_closed_candles_processed":processed,
        "account_count":len(accounts),"closed_trades":sum(x["closed_trades"] for x in accounts.values()),
        "notional_per_trade_usdt":10.0,"daily_entry_cap":15,
        "fee_per_side_pct":bt.FEE_SIDE*100,"slippage_per_side_pct":bt.SLIPPAGE_SIDE*100,
        "accounts":accounts,"safety":{"real_orders":False,"private_credentials":False,"telegram":False}}
    save_state(state_path,state); return report


def _bars_higher(rows,interval):
    out=[{"ts":int(x["ts"]),"o":float(x["open"]),"h":float(x["high"]),
        "l":float(x["low"]),"c":float(x["close"]),"v":float(x["volume"])} for x in rows]
    if len(out)<100 or any(b["ts"]-a["ts"]!=interval for a,b in zip(out,out[1:])):
        raise RuntimeError("Higher timeframe candle gap or insufficient warmup")
    return out
