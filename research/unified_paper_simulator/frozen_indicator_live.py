"""Forward-only incremental PAPER monitor for the frozen indicator engine."""
from __future__ import annotations
import json, os
from datetime import datetime, timezone
from typing import Callable

from . import frozen_indicator_engine as engine
from .indicator_features import build_features, apply_timeframe_scope
from .okx_public_data import fetch_latest_confirmed_candles, fetch_funding
from .live_state import MODE

VERSION=1
WARMUP=300
SYMBOLS=("BTC","ETH","SOL","BNB","XRP")
MARKETS=("SPOT","SWAP")
TIMEFRAMES=("15m","1H","4H","1Dutc")


def _account_ids():
    out=[]
    for market in MARKETS:
        for symbol in SYMBOLS:
            for tf in TIMEFRAMES:
                for strategy,spec in engine.STRATEGIES.items():
                    allowed=spec[:-2] if strategy!="vwap_ema" else (spec[0],)
                    if tf not in allowed: continue
                    modes=("base","rsi_extreme") if strategy in engine.RSI_EXIT_STRATEGIES else ("base",)
                    for mode in modes:
                        out.append("|".join((market,symbol,tf,strategy,mode)))
    return tuple(out)


ACCOUNT_IDS=_account_ids()


def _fresh_state():
    return {"schema_version":VERSION,"mode":MODE,"strategy_id":"FROZEN_INDICATORS_FORWARD",
        "accounts":{key:{"market":key.split("|")[0],"symbol":key.split("|")[1],
            "timeframe":key.split("|")[2],"strategy":key.split("|")[3],"exit_mode":key.split("|")[4],
            "cursor":None,"position":None,"pending_entry":None,"trades":[]} for key in ACCOUNT_IDS}}


def load_state(path):
    if not os.path.exists(path): return _fresh_state()
    with open(path,encoding="utf-8") as f: state=json.load(f)
    if (state.get("schema_version")!=VERSION or state.get("mode")!=MODE
        or state.get("strategy_id")!="FROZEN_INDICATORS_FORWARD"
        or set(state.get("accounts",{}))!=set(ACCOUNT_IDS)):
        raise ValueError("Frozen-indicator state mismatch; refusing reset")
    for key,a in state["accounts"].items():
        if not isinstance(a.get("trades"),list): raise ValueError("Invalid frozen-indicator account "+key)
    return state


def save_state(path,state):
    if state.get("mode")!=MODE or state.get("schema_version")!=VERSION:
        raise ValueError("Refusing non-PAPER frozen-indicator state")
    folder=os.path.dirname(path)
    if folder: os.makedirs(folder,exist_ok=True)
    tmp=path+".tmp"
    with open(tmp,"w",encoding="utf-8") as f:
        json.dump(state,f,ensure_ascii=False,indent=2,allow_nan=False); f.write("\n")
    os.replace(tmp,path)


def _account_key(market,symbol,tf,strategy,mode):
    return "|".join((market,symbol,tf,strategy,mode))


def _funding_context(rows):
    items={int(x["ts"]):float(x["rate"]) for x in rows}
    stamps=sorted(items)
    contiguous=bool(stamps) and all(b-a==engine.FUNDING_INTERVAL_MS for a,b in zip(stamps,stamps[1:]))
    return items,(stamps[0] if stamps else None),contiguous


def _funding_r(account,pos,exit_ts,funding_context):
    fmap,first,contiguous=funding_context
    if account["market"]!="SWAP": return 0.0,True
    value,valid=engine.funding_r_for_interval(
        fmap,first,int(pos["direction"]),float(pos["entry_price"]),
        float(pos["risk_dist"]),int(pos["entry_ts"]),int(exit_ts))
    return value,(valid and contiguous)


def _finish(account,pos,exit_ts,raw_exit,reason,funding_context,closed=True):
    direction=int(pos["direction"])
    gross=direction*(float(raw_exit)-float(pos["entry_price"]))/float(pos["risk_dist"])
    exit_factor=float(raw_exit)/float(pos["risk_dist"])
    entry_factor=float(pos["entry_price"])/float(pos["risk_dist"])
    cost=(engine.FEE_PER_SIDE+engine.SLIPPAGE_PER_SIDE)*(entry_factor+exit_factor)
    funding_r,funding_valid=_funding_r(account,pos,exit_ts,funding_context)
    net=gross-cost+funding_r
    trade={
        "market":account["market"],"symbol":account["symbol"],
        "timeframe":account["timeframe"],"strategy":account["strategy"],
        "exit_mode":account["exit_mode"],"direction":"LONG" if direction==1 else "SHORT",
        "signal_time_ms":int(pos["signal_ts"]),"entry_time_ms":int(pos["entry_ts"]),
        "exit_time_ms":int(exit_ts) if closed else None,
        "entry_price":float(pos["entry_price"]),"exit_price":float(raw_exit),
        "stop_price":float(pos["stop"]),"target_price":pos["target"],
        "risk_distance":float(pos["risk_dist"]),"exit_reason":reason,
        "gross_R":gross,"cost_R":cost,"funding_R":funding_r,"net_R":net,
        "funding_valid":funding_valid,"closed":closed,
        "status":"CLOSED" if closed else "OPEN"}
    return trade


def _process_candle(account,row,feature,funding_context,interval):
    """Apply the frozen engine's exact stop/RSI/target priority to one candle."""
    ts=int(row["timestamp_ms"]); op=float(row["open"])
    hi=float(row["high"]); lo=float(row["low"])
    position=account.get("position")
    if position is None:
        pending=account.get("pending_entry")
        if pending is None: return
        if int(pending["signal_ts"])+interval!=ts:
            if ts>int(pending["signal_ts"])+interval:
                raise RuntimeError("Frozen indicator pending entry missed its next candle; refusing late fill")
            return
        direction=int(pending["direction"])
        if account["market"]=="SPOT" and direction<0:
            account["pending_entry"]=None
            return
        entry=op; atr=float(pending["atr14"])
        risk=1.5*atr
        if risk<=0 or entry<=0:
            account["pending_entry"]=None
            return
        position={"direction":direction,"signal_ts":int(pending["signal_ts"]),
            "entry_ts":ts,"entry_price":entry,"risk_dist":risk,
            "stop":entry-direction*risk,
            "target":None if account["exit_mode"]=="rsi_extreme" else entry+direction*2*risk,
            "pending_rsi_exit":False}
        account["position"]=position
        account["pending_entry"]=None

    pos=account["position"]; d=int(pos["direction"])
    # Priority exactly follows frozen_indicator_engine.simulate().
    if (d==1 and op<=pos["stop"]) or (d==-1 and op>=pos["stop"]):
        trade=_finish(account,pos,ts,op,"STOP_GAP",funding_context)
        account["trades"].append(trade); account["position"]=None
        return
    if pos.get("pending_rsi_exit"):
        trade=_finish(account,pos,ts,op,"RSI_EXTREME_NEXT_OPEN",funding_context)
        account["trades"].append(trade); account["position"]=None
        return
    target=pos.get("target")
    if target is not None and ((d==1 and op>=target) or (d==-1 and op<=target)):
        trade=_finish(account,pos,ts,target,"TARGET_GAP",funding_context)
        account["trades"].append(trade); account["position"]=None
        return
    hit_stop=(lo<=pos["stop"]) if d==1 else (hi>=pos["stop"])
    hit_target=False if target is None else ((hi>=target) if d==1 else (lo<=target))
    if hit_stop:
        trade=_finish(account,pos,ts,pos["stop"],"STOP",funding_context)
        account["trades"].append(trade); account["position"]=None
        return
    if hit_target:
        trade=_finish(account,pos,ts,target,"TARGET",funding_context)
        account["trades"].append(trade); account["position"]=None
        return
    if account["exit_mode"]=="rsi_extreme":
        rsi=feature.get("rsi14")
        if rsi is not None and ((d==1 and float(rsi)>=70) or (d==-1 and float(rsi)<=30)):
            pos["pending_rsi_exit"]=True


def _summary(account,funding_context,last_row,interval):
    trades=account["trades"][:]
    opened=account.get("position")
    if opened is not None:
        end_ts=int(last_row["timestamp_ms"])+interval-1
        mark=float(last_row["close"])
        trades.append(_finish(account,opened,end_ts,mark,"OPEN_AT_DATA_END",funding_context,closed=False))
    closed=[x for x in trades if x["closed"]]
    valid=[x for x in closed if x["funding_valid"]]
    invalid=sum(1 for x in trades if not x["funding_valid"])
    wins=[float(x["net_R"]) for x in valid if float(x["net_R"])>0]
    losses=[float(x["net_R"]) for x in valid if float(x["net_R"])<0]
    gp=sum(wins); gl=abs(sum(losses)); total=sum(float(x["net_R"]) for x in valid)
    equity=peak=dd=0.0
    for t in sorted(valid,key=lambda x:x["exit_time_ms"] or 0):
        equity+=float(t["net_R"]); peak=max(peak,equity); dd=max(dd,peak-equity)
    all_funding_ok=invalid==0
    pf=(gp/gl if gl else ("INF" if gp else None)) if all_funding_ok else None
    open_net_r=(float(trades[-1]["net_R"]) if opened is not None else None)
    return {"market":account["market"],"symbol":account["symbol"],
        "timeframe":account["timeframe"],"strategy":account["strategy"],
        "exit_mode":account["exit_mode"],"mode":MODE,
        "closed_trades":len(closed),"open_trades":int(opened is not None),
        "wins":len(wins) if all_funding_ok else None,
        "losses":len(losses) if all_funding_ok else None,
        "draws":len(valid)-len(wins)-len(losses) if all_funding_ok else None,
        "win_rate_pct":100*len(wins)/len(valid) if valid and all_funding_ok else None,
        "net_R":total if all_funding_ok else None,
        "profit_factor":pf,
        "max_drawdown_R":dd if all_funding_ok else None,
        "invalid_funding_trades":invalid,"funding_valid":all_funding_ok,
        "pending_entry":account.get("pending_entry") is not None,
        "open_position":trades[-1] if opened is not None else None,"open_net_R":open_net_r,
        "trades":trades}


def run_live_cycle(state_path,*,candle_fetcher:Callable=fetch_latest_confirmed_candles,
                   funding_fetcher:Callable=fetch_funding):
    state=load_state(state_path); data={}
    for market in MARKETS:
        for symbol in SYMBOLS:
            inst=symbol+"-USDT" if market=="SPOT" else symbol+"-USDT-SWAP"
            for tf in TIMEFRAMES:
                rows=candle_fetcher(inst,tf,price_type="trade",limit=WARMUP)
                if len(rows)<210: raise RuntimeError("Frozen indicators need 210 candles: "+inst+" "+tf)
                stamps=[int(x["ts"]) for x in rows]
                interval=engine.TF_MS[tf]
                if len(set(stamps))!=len(stamps) or any(b-a!=interval for a,b in zip(stamps,stamps[1:])):
                    raise RuntimeError("Frozen indicator candle gap/duplicate: "+inst+" "+tf)
                data[(market,symbol,tf)]={"rows":rows,"features":apply_timeframe_scope(build_features(rows),tf)}
    now=int(datetime.now(timezone.utc).timestamp()*1000)
    funding={}
    for symbol in SYMBOLS:
        open_entries=[int(a["position"]["entry_ts"]) for a in state["accounts"].values()
            if a["market"]=="SWAP" and a["symbol"]==symbol and a.get("position") is not None]
        start=min(open_entries)-engine.FUNDING_INTERVAL_MS if open_entries else max(0,now-WARMUP*engine.FUNDING_INTERVAL_MS)
        funding[symbol]=_funding_context(funding_fetcher(symbol+"-USDT-SWAP",start,now))
    initialized=processed=0; reports={}
    for key,account in state["accounts"].items():
        market,symbol,tf,strategy,mode=key.split("|")
        bundle=data[(market,symbol,tf)]; rows=bundle["rows"]; features=bundle["features"]
        cursor=account.get("cursor")
        if cursor is None:
            account["cursor"]=int(rows[-1]["ts"]); initialized+=1
        else:
            indices={int(x["ts"]):i for i,x in enumerate(rows)}
            if int(cursor) not in indices:
                raise RuntimeError("Frozen indicator cursor outside retained window: "+key)
            start_i=indices[int(cursor)]+1
            spec=engine.STRATEGIES[strategy]
            long_flag,short_flag=spec[-2],spec[-1]
            interval=engine.TF_MS[tf]
            context=funding[symbol] if market=="SWAP" else ({},None,True)
            for i in range(start_i,len(rows)):
                row=rows[i]; feature=features[i]
                had_position=account.get("position") is not None
                had_pending=account.get("pending_entry") is not None
                if had_position or had_pending:
                    _process_candle(account,row,feature,context,interval)
                # An exit candle cannot also open a new position, matching source continue.
                if account.get("position") is None and account.get("pending_entry") is None and not had_position and not had_pending:
                    long_signal=bool(feature.get(long_flag)); short_signal=bool(feature.get(short_flag))
                    direction=1 if long_signal and not short_signal else (-1 if short_signal and not long_signal else 0)
                    if market=="SPOT" and direction<0: direction=0
                    atr=feature.get("atr14")
                    if direction and atr is not None and float(atr)>0:
                        account["pending_entry"]={"signal_ts":int(row["ts"]),"direction":direction,"atr14":float(atr)}
                account["cursor"]=int(row["ts"]); processed+=1
        interval=engine.TF_MS[tf]
        context=funding[symbol] if market=="SWAP" else ({},None,True)
        reports[key]=_summary(account,context,rows[-1],interval)
    valid_funding=all(x["funding_valid"] for x in reports.values())
    report={"schema_version":1,"mode":MODE,"generated_utc":datetime.now(timezone.utc).isoformat(),
        "status":"WARMUP_ONLY" if initialized and processed==0 else "LIVE_INCREMENTAL_PAPER",
        "initialized_accounts":initialized,"new_closed_candles_processed":processed,
        "account_count":len(reports),"closed_trades":sum(x["closed_trades"] for x in reports.values()),
        "open_positions":sum(x["open_trades"] for x in reports.values()),
        "invalid_funding_accounts":sum(1 for x in reports.values() if not x["funding_valid"]),
        "funding_valid":valid_funding,"accounts":reports,
        "position_sizing":"NOT_DEFINED_BY_FROZEN_SOURCE; results remain in R, no USDT balance fabricated",
        "safety":{"real_orders":False,"private_credentials":False,"telegram":False}}
    save_state(state_path,state); return report
