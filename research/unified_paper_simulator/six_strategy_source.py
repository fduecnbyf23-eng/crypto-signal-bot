"""Verbatim audited source for six frozen strategy families.

Copied from branch six-strategy-comparison. Keep this module behaviorally
identical to the source; it contains the exact indicators, signal rules,
exits, fills, fees, funding, daily cap, and historical event simulation.
No network calls or private endpoints are present.
"""
#!/usr/bin/env python3
"""Frozen six-family OKX USDT-SWAP historical comparison. No order endpoints."""
import argparse, bisect, csv, json, os, statistics
from collections import defaultdict
from datetime import datetime, timezone

SYMBOLS = ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP", "BNB-USDT-SWAP", "XRP-USDT-SWAP"]
TIMEFRAMES = {"1H": 3600000, "4H": 14400000}
FEE = 0.0005
SLIPPAGE = 0.0002
NOTIONAL = 10.0
START_BALANCE = 1000.0
DAILY_ENTRY_CAP = 15
STRATEGIES = ["TURTLE_DONCHIAN", "VCP_BREAKOUT", "QUANT_CROSS_MOMENTUM",
              "REGIME_ADAPTIVE", "TIME_SERIES_MOMENTUM", "TREND_PULLBACK"]

def read_bars(path):
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.append({"ts":int(r["timestamp_ms"]), "o":float(r["open"]),
                        "h":float(r["high"]), "l":float(r["low"]),
                        "c":float(r["close"]), "v":float(r["volume_quote"])})
    out.sort(key=lambda x:x["ts"])
    if len({x["ts"] for x in out}) != len(out):
        raise RuntimeError(f"Duplicate candle timestamps in {path}")
    return out

def read_funding(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append((int(r["funding_time_ms"]), float(r["rate"])))
    rows.sort()
    if not rows:
        raise RuntimeError(f"Empty funding file: {path}")
    return rows

def ema(values, period):
    out=[None]*len(values)
    if len(values)<period: return out
    x=sum(values[:period])/period
    out[period-1]=x
    alpha=2.0/(period+1.0)
    for i in range(period,len(values)):
        x=alpha*values[i]+(1-alpha)*x
        out[i]=x
    return out

def wilder(values, period):
    out=[None]*len(values)
    if len(values)<=period: return out
    x=sum(values[1:period+1])/period
    out[period]=x
    for i in range(period+1,len(values)):
        x=(x*(period-1)+values[i])/period
        out[i]=x
    return out

def rsi(values, period):
    gains=[0.0]*len(values); losses=[0.0]*len(values)
    for i in range(1,len(values)):
        d=values[i]-values[i-1]
        gains[i]=max(d,0.0); losses[i]=max(-d,0.0)
    ag=wilder(gains,period); al=wilder(losses,period)
    out=[None]*len(values)
    for i in range(len(values)):
        if ag[i] is None or al[i] is None: continue
        if al[i]==0: out[i]=100.0 if ag[i]>0 else 50.0
        else: out[i]=100.0-100.0/(1.0+ag[i]/al[i])
    return out

def indicators(bars):
    h=[x["h"] for x in bars]; l=[x["l"] for x in bars]
    c=[x["c"] for x in bars]; v=[x["v"] for x in bars]
    tr=[0.0]*len(bars); pdm=[0.0]*len(bars); mdm=[0.0]*len(bars)
    for i in range(1,len(bars)):
        tr[i]=max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))
        up=h[i]-h[i-1]; down=l[i-1]-l[i]
        pdm[i]=up if up>down and up>0 else 0.0
        mdm[i]=down if down>up and down>0 else 0.0
    atr=wilder(tr,20)
    smtr=wilder(tr,14); sp=wilder(pdm,14); sm=wilder(mdm,14)
    dx=[None]*len(bars)
    for i in range(len(bars)):
        if smtr[i] is None or smtr[i]==0 or sp[i] is None or sm[i] is None: continue
        pdi=100.0*sp[i]/smtr[i]; mdi=100.0*sm[i]/smtr[i]
        den=pdi+mdi
        dx[i]=100.0*abs(pdi-mdi)/den if den else 0.0
    adx=[None]*len(bars)
    valid=[i for i,x in enumerate(dx) if x is not None]
    if len(valid)>=14:
        seed=valid[13]; val=sum(dx[i] for i in valid[:14])/14.0
        adx[seed]=val
        for i in range(seed+1,len(bars)):
            if dx[i] is not None:
                val=(val*13.0+dx[i])/14.0
                adx[i]=val
    e20=ema(c,20); e50=ema(c,50); e100=ema(c,100); e200=ema(c,200)
    r2=rsi(c,2); r14=rsi(c,14)
    avgvol=[None]*len(bars)
    for i in range(20,len(bars)):
        avgvol[i]=sum(v[i-20:i])/20.0
    ret20=[None]*len(bars); ret50=[None]*len(bars); ret60=[None]*len(bars)
    for i in range(60,len(bars)):
        ret20[i]=c[i]/c[i-20]-1.0
        ret50[i]=c[i]/c[i-50]-1.0
        ret60[i]=c[i]/c[i-60]-1.0
    hi20=[None]*len(bars); lo20=[None]*len(bars)
    hi10=[None]*len(bars); lo10=[None]*len(bars)
    for i in range(20,len(bars)):
        hi20[i]=max(h[i-20:i]); lo20[i]=min(l[i-20:i])
    for i in range(10,len(bars)):
        hi10[i]=max(h[i-10:i]); lo10[i]=min(l[i-10:i])
    vcp=[False]*len(bars)
    for i in range(35,len(bars)):
        blocks=[bars[i-15:i-10],bars[i-10:i-5],bars[i-5:i]]
        ranges=[max(x["h"] for x in b)-min(x["l"] for x in b) for b in blocks]
        vols=[sum(x["v"] for x in b)/5.0 for b in blocks]
        if (ranges[0]>0 and vols[0]>0 and ranges[0]>ranges[1]>ranges[2]
            and vols[0]>vols[1]>vols[2]
            and ranges[2]<=0.65*ranges[0] and vols[2]<=0.80*vols[0]):
            vcp[i]=True
    return {"atr":atr,"adx":adx,"ema20":e20,"ema50":e50,"ema100":e100,"ema200":e200,
            "rsi2":r2,"rsi14":r14,"avgvol":avgvol,"ret20":ret20,"ret50":ret50,"ret60":ret60,
            "hi20":hi20,"lo20":lo20,"hi10":hi10,"lo10":lo10,"vcp":vcp}

def load_universe(folder):
    data={}
    funding_by_symbol={}
    for symbol in SYMBOLS:
        funding=read_funding(os.path.join(folder,symbol.replace("-","_")+"_funding.csv"))
        if any(b[0]-a[0] > 10*3600000 for a,b in zip(funding,funding[1:])):
            raise RuntimeError(f"Funding archive has an unexplained gap over 10h for {symbol}")
        funding_by_symbol[symbol]=funding
        for tf in TIMEFRAMES:
            name=f"{symbol.replace('-','_')}_{tf}.csv"
            bars=read_bars(os.path.join(folder,name))
            if len(bars)<200: raise RuntimeError(f"Insufficient bars: {name}")
            # Check continuity. A missing bar invalidates the comparison rather than silently filling it.
            step=TIMEFRAMES[tf]
            gaps=[i for i in range(1,len(bars)) if bars[i]["ts"]-bars[i-1]["ts"] != step]
            if gaps: raise RuntimeError(f"Missing/irregular {tf} candles in {name}: {len(gaps)} gaps")
            data[(symbol,tf)]={"bars":bars,"ind":indicators(bars),"funding":funding}
    for tf in TIMEFRAMES:
        reference=[b["ts"] for b in data[(SYMBOLS[0],tf)]["bars"]]
        for symbol in SYMBOLS[1:]:
            observed=[b["ts"] for b in data[(symbol,tf)]["bars"]]
            if observed != reference:
                raise RuntimeError(f"Timestamp alignment mismatch for {symbol} {tf}; cross-sectional ranking is invalid")
    starts=[x["bars"][0]["ts"] for x in data.values()]
    common_start=max(starts)
    common_end=min(data[k]["bars"][-1]["ts"]+TIMEFRAMES[k[1]] for k in data)
    if common_end<=common_start: raise RuntimeError("No common candle interval across the universe")
    for symbol in SYMBOLS:
        funding=funding_by_symbol[symbol]
        if funding[0][0] > common_start+10*3600000 or funding[-1][0] < common_end-10*3600000:
            raise RuntimeError(f"Funding archive does not cover the full common candle interval for {symbol}")
    for k,x in data.items(): x["key"]=k
    return data,common_start,common_end

def cross_section_ranks(data, tf):
    times=[b["ts"] for b in data[(SYMBOLS[0],tf)]["bars"]]
    timestamp_indices={symbol:{b["ts"]:i for i,b in enumerate(data[(symbol,tf)]["bars"])} for symbol in SYMBOLS}
    maps={}
    for ts in times:
        vals=[]
        for symbol in SYMBOLS:
            x=data[(symbol,tf)]
            idx=timestamp_indices[symbol].get(ts)
            if idx is None: continue
            ind=x["ind"]; r20=ind["ret20"][idx]; r60=ind["ret60"][idx]
            if r20 is not None and r60 is not None:
                vals.append((symbol,r20,r60))
        vals.sort(key=lambda z:(-z[1],z[0]))
        rank={z[0]:i+1 for i,z in enumerate(vals)}
        maps[ts]={z[0]:{"rank":rank[z[0]],"ret20":z[1],"ret60":z[2],"count":len(vals)} for z in vals}
    return maps

def make_signal(strategy, bars, ind, i, cross=None):
    b=bars[i]; c=b["c"]; h=b["h"]; l=b["l"]
    atr=ind["atr"][i]; adx=ind["adx"][i]
    e20=ind["ema20"][i]; e50=ind["ema50"][i]; e100=ind["ema100"][i]; e200=ind["ema200"][i]
    if atr is None or atr<=0: return None
    def sig(direction, stop_mult, target_r=None, exit_kind="FIXED", exit_period=0):
        return {"direction":direction,"atr":atr,"stop_mult":stop_mult,"target_r":target_r,
                "exit_kind":exit_kind,"exit_period":exit_period}
    if strategy=="TURTLE_DONCHIAN":
        if ind["hi20"][i] is None: return None
        if c>ind["hi20"][i]: return sig("LONG",2.0,None,"CHANNEL",10)
        if c<ind["lo20"][i]: return sig("SHORT",2.0,None,"CHANNEL",10)
    elif strategy=="VCP_BREAKOUT":
        if e50 is not None and e200 is not None and ind["avgvol"][i] is not None:
            if c>e50>e200 and ind["vcp"][i] and ind["hi20"][i] is not None and c>ind["hi20"][i] and b["v"]>=1.5*ind["avgvol"][i]:
                return sig("LONG",1.5,2.0)
    elif strategy=="REGIME_ADAPTIVE":
        if adx is None or e50 is None or e200 is None or ind["hi20"][i] is None: return None
        if adx>=25 and c>e50>e200 and c>ind["hi20"][i]:
            return sig("LONG",1.5,2.0,"CHANNEL",10)
        if adx>=25 and c<e50<e200 and c<ind["lo20"][i]:
            return sig("SHORT",1.5,2.0,"CHANNEL",10)
        if adx<=18 and ind["rsi2"][i] is not None:
            if ind["rsi2"][i]<=10: return sig("LONG",1.5,2.0)
            if ind["rsi2"][i]>=90: return sig("SHORT",1.5,2.0)
    elif strategy=="TIME_SERIES_MOMENTUM":
        r=ind["ret50"][i]
        if r is not None and e100 is not None:
            if r>0 and c>e100: return sig("LONG",2.5,None,"MOMENTUM")
            if r<0 and c<e100: return sig("SHORT",2.5,None,"MOMENTUM")
    elif strategy=="TREND_PULLBACK":
        if adx is None or adx<20 or e20 is None or e50 is None or e200 is None or i<1: return None
        if c>e20>e50>e200 and l<=e20 and c>bars[i-1]["h"]:
            return sig("LONG",1.5,2.0)
        if c<e20<e50<e200 and h>=e20 and c<bars[i-1]["l"]:
            return sig("SHORT",1.5,2.0)
    elif strategy=="QUANT_CROSS_MOMENTUM":
        if cross is None: return None
        if cross["ret20"]>0 and cross["ret60"]>0 and cross["rank"]<=2:
            return sig("LONG",2.5,None,"QUANT")
        if cross["ret20"]<0 and cross["ret60"]<0 and cross["rank"]>cross["count"]-2:
            return sig("SHORT",2.5,None,"QUANT")
    return None

def should_exit(strategy, pos, bars, ind, i, cross=None):
    c=bars[i]["c"]; d=pos["direction"]
    if pos["exit_kind"]=="CHANNEL":
        n=pos["exit_period"]
        if d=="LONG" and ind["lo10"][i] is not None and c<ind["lo10"][i]: return True
        if d=="SHORT" and ind["hi10"][i] is not None and c>ind["hi10"][i]: return True
    if pos["exit_kind"]=="MOMENTUM":
        r=ind["ret20"][i]; e20=ind["ema20"][i]
        if r is not None and ((d=="LONG" and (r<=0 or (e20 is not None and c<e20))) or
                              (d=="SHORT" and (r>=0 or (e20 is not None and c>e20)))): return True
    if pos["exit_kind"]=="QUANT":
        if cross is None: return False
        if d=="LONG" and not (cross["ret20"]>0 and cross["ret60"]>0 and cross["rank"]<=2): return True
        if d=="SHORT" and not (cross["ret20"]<0 and cross["ret60"]<0 and cross["rank"]>cross["count"]-2): return True
    return False

def funding_cash(funding, entry_ts, exit_ts, direction):
    times=[x[0] for x in funding]
    left=bisect.bisect_right(times,entry_ts)
    right=bisect.bisect_right(times,exit_ts)
    rows=funding[left:right]
    # A short holding period may legitimately contain no funding settlement.
    # Archive-wide coverage and gap checks are performed before any replay.
    for a,b in zip(rows,rows[1:]):
        if b[0]-a[0]>10*3600000:
            raise RuntimeError("Funding history has a gap greater than 10 hours during an open position")
    return sum((-1 if direction=="LONG" else 1)*NOTIONAL*r for _,r in rows), len(rows)

def close_position(account, key, pos, raw_exit, ts, reason, funding):
    direction=1 if pos["direction"]=="LONG" else -1
    exit_fill=raw_exit*(1-SLIPPAGE if direction==1 else 1+SLIPPAGE)
    gross=direction*(exit_fill-pos["entry_fill"])*pos["qty"]
    funding_pnl, funding_count=funding_cash(funding,pos["entry_ts"],ts,pos["direction"])
    exit_fee=exit_fill*pos["qty"]*FEE
    fees=pos["entry_fee"]+exit_fee
    net=gross+funding_pnl-fees
    risk_usdt=pos["qty"]*pos["risk_distance"]
    trade={"strategy":pos["strategy"],"symbol":key[0],"timeframe":key[1],"direction":pos["direction"],
           "entry_time_utc":datetime.fromtimestamp(pos["entry_ts"]/1000,timezone.utc).isoformat(),
           "exit_time_utc":datetime.fromtimestamp(ts/1000,timezone.utc).isoformat(),
           "entry_price":pos["entry_fill"],"exit_price":exit_fill,"exit_reason":reason,
           "gross_pnl_usdt":gross,"fees_usdt":fees,"funding_pnl_usdt":funding_pnl,
           "net_pnl_usdt":net,"net_R":net/risk_usdt if risk_usdt else 0.0,
           "funding_settlements":funding_count,"balance_after_usdt":None}
    account["balance"]+=net
    trade["balance_after_usdt"]=account["balance"]
    account["trades"].append(trade)
    return trade

def simulate(strategy, data, cross_maps, start_ms, end_ms, segment_name):
    account={"balance":START_BALANCE,"trades":[],"open":{},"pending_entry":{},"pending_exit":set()}
    bars_by_key={k:x["bars"] for k,x in data.items()}
    events=[]
    for key,bars in bars_by_key.items():
        step=TIMEFRAMES[key[1]]
        # Include the single pre-boundary candle needed to form a signal at the segment boundary.
        for i,b in enumerate(bars):
            if start_ms-step <= b["ts"] and b["ts"]+step <= end_ms:
                events.append((b["ts"],key,i))
    events.sort(key=lambda z:(z[0],z[1][0],z[1][1]))
    daily=defaultdict(int)
    last_close={}
    for ts,key,i in events:
        bars=bars_by_key[key]; ind=data[key]["ind"]; funding=data[key]["funding"]
        b=bars[i]; step=TIMEFRAMES[key[1]]
        # First candle at segment boundary may only seed a signal; no pre-boundary position is carried.
        if ts<start_ms:
            cross=cross_maps[key[1]].get(ts,{}).get(key[0])
            s=make_signal(strategy,bars,ind,i,cross)
            if s: account["pending_entry"][key]={"signal_ts":ts,"signal":s}
            continue
        # Pending exits are executed at the current candle open.
        if key in account["open"] and key in account["pending_exit"]:
            pos=account["open"].pop(key)
            close_position(account,key,pos,b["o"],ts,"RULE_EXIT_NEXT_OPEN",funding)
            account["pending_exit"].discard(key)
        # Pending entry generated by the previous closed candle; enforce portfolio daily cap.
        pending=account["pending_entry"].get(key)
        if pending and pending["signal_ts"]+step==ts and key not in account["open"]:
            day=datetime.fromtimestamp(ts/1000,timezone.utc).date().isoformat()
            if daily[day]<DAILY_ENTRY_CAP:
                s=pending["signal"]; direction=s["direction"]
                entry=b["o"]*(1+SLIPPAGE if direction=="LONG" else 1-SLIPPAGE)
                risk=s["atr"]*s["stop_mult"]
                if risk>0 and entry>0:
                    stop=entry-risk
                    if direction=="SHORT": stop=entry+risk
                    target=None
                    if s["target_r"] is not None:
                        target=entry+risk*s["target_r"]*(1 if direction=="LONG" else -1)
                    account["open"][key]={"strategy":strategy,"direction":direction,"entry_ts":ts,
                        "entry_fill":entry,"qty":NOTIONAL/entry,"stop":stop,"target":target,
                        "risk_distance":risk,"entry_fee":NOTIONAL*FEE,"exit_kind":s["exit_kind"],
                        "exit_period":s.get("exit_period",0)}
                    daily[day]+=1
            account["pending_entry"].pop(key,None)
        # Protective stop/target checks use the full candle range; stop wins ambiguous candles.
        if key in account["open"]:
            pos=account["open"][key]; d=pos["direction"]
            stop_hit=(b["l"]<=pos["stop"]) if d=="LONG" else (b["h"]>=pos["stop"])
            target_hit=pos["target"] is not None and ((b["h"]>=pos["target"]) if d=="LONG" else (b["l"]<=pos["target"]))
            if stop_hit:
                raw=min(b["o"],pos["stop"]) if d=="LONG" else max(b["o"],pos["stop"])
                close_position(account,key,pos,raw,ts+step,"STOP_FIRST" if target_hit else "STOP",funding)
                del account["open"][key]
            elif target_hit:
                close_position(account,key,pos,pos["target"],ts+step,"TARGET",funding)
                del account["open"][key]
        # Evaluate close-confirmed exits and entries after this candle has closed.
        if ts+step>=start_ms and ts+step<end_ms:
            cross=cross_maps[key[1]].get(ts,{}).get(key[0])
            if key in account["open"]:
                if should_exit(strategy,account["open"][key],bars,ind,i,cross):
                    account["pending_exit"].add(key)
            elif key not in account["pending_entry"]:
                s=make_signal(strategy,bars,ind,i,cross)
                if s: account["pending_entry"][key]={"signal_ts":ts,"signal":s}
        last_close[key]=(b["c"],ts+step)
    # Mark remaining positions to market; keep them separate from closed-trade statistics.
    open_marks=[]
    for key,pos in list(account["open"].items()):
        if key not in last_close: continue
        raw,ts=last_close[key]
        direction=1 if pos["direction"]=="LONG" else -1
        mark=raw*(1-SLIPPAGE if direction==1 else 1+SLIPPAGE)
        gross=direction*(mark-pos["entry_fill"])*pos["qty"]
        fee=pos["entry_fee"]+mark*pos["qty"]*FEE
        funding_pnl,_=funding_cash(data[key]["funding"],pos["entry_ts"],ts,pos["direction"])
        open_marks.append({"symbol":key[0],"timeframe":key[1],"direction":pos["direction"],
                           "mark_to_market_net_usdt":gross+funding_pnl-fee})
    return {"strategy":strategy,"segment":segment_name,"starting_balance_usdt":START_BALANCE,
            "balance_usdt":account["balance"],"realized_pnl_usdt":account["balance"]-START_BALANCE,
            "trades":account["trades"],"open_positions":open_marks}

def words_under_1000(n):
    units=["ноль","один","два","три","четыре","пять","шесть","семь","восемь","девять"]
    teens=["десять","одиннадцать","двенадцать","тринадцать","четырнадцать","пятнадцать","шестнадцать","семнадцать","восемнадцать","девятнадцать"]
    tens=["","","двадцать","тридцать","сорок","пятьдесят","шестьдесят","семьдесят","восемьдесят","девяносто"]
    hundreds=["","сто","двести","триста","четыреста","пятьсот","шестьсот","семьсот","восемьсот","девятьсот"]
    if n>=100: return " ".join(x for x in [hundreds[n//100],words_under_1000(n%100)] if x and x!="ноль")
    if n>=20: return " ".join(x for x in [tens[n//10],units[n%10] if n%10 else ""] if x)
    if n>=10: return teens[n-10]
    return units[n]

def amount_words(n):
    n=max(0,int(round(n)))
    if n<1000: return words_under_1000(n)+" долларов"
    th=n//1000; rest=n%1000
    if th%10==1 and th%100!=11: form="тысяча"
    elif th%10 in (2,3,4) and th%100 not in (12,13,14): form="тысячи"
    else: form="тысяч"
    # Feminine forms for one/two thousands.
    if th==1: thw="одна"
    elif th==2: thw="две"
    else: thw=words_under_1000(th)
    tail=words_under_1000(rest) if rest else ""
    return " ".join(x for x in [thw,form,tail,"долларов"] if x)

def summarize(result):
    trades=result["trades"]; wins=[t for t in trades if t["net_pnl_usdt"]>0]; losses=[t for t in trades if t["net_pnl_usdt"]<0]
    gp=sum(t["net_pnl_usdt"] for t in wins); gl=abs(sum(t["net_pnl_usdt"] for t in losses))
    eq=peak=START_BALANCE; maxdd=0.0
    monthly=defaultdict(lambda:{"trades":0,"net_pnl_usdt":0.0,"net_R":0.0})
    for t in sorted(trades,key=lambda x:x["exit_time_utc"]):
        eq+=t["net_pnl_usdt"]; peak=max(peak,eq)
        if peak>0: maxdd=max(maxdd,(peak-eq)/peak)
        month=t["exit_time_utc"][:7]; monthly[month]["trades"]+=1
        monthly[month]["net_pnl_usdt"]+=t["net_pnl_usdt"]; monthly[month]["net_R"]+=t["net_R"]
    closed=len(trades); netr=sum(t["net_R"] for t in trades)
    balance=result["balance_usdt"]
    return {"strategy":result["strategy"],"segment":result["segment"],"starting_balance_usdt":START_BALANCE,
        "balance_usdt":round(balance,4),"balance_line_ru":f"ИТОГ: {balance:,.2f} USDT ({amount_words(balance)})".replace(","," "),
        "realized_pnl_usdt":round(result["realized_pnl_usdt"],4),"closed_trades":closed,
        "wins":len(wins),"losses":len(losses),"win_rate_pct":round(100*len(wins)/closed,2) if closed else None,
        "net_R":round(netr,4),"expectancy_R":round(netr/closed,4) if closed else None,
        "profit_factor":round(gp/gl,4) if gl else ("INF" if gp>0 else None),
        "max_drawdown_pct":round(maxdd*100,2),"open_positions":len(result["open_positions"]),
        "open_mark_to_market_net_usdt":round(sum(x["mark_to_market_net_usdt"] for x in result["open_positions"]),4),
        "monthly":{k:{kk:round(vv,4) if isinstance(vv,float) else vv for kk,vv in v.items()} for k,v in sorted(monthly.items())}}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--data",default="six-family-data"); ap.add_argument("--out",default="six-family-results")
    args=ap.parse_args(); os.makedirs(args.out,exist_ok=True)
    data,start_ms,end_ms=load_universe(args.data)
    split=start_ms+int((end_ms-start_ms)*0.70)
    cross={tf:cross_section_ranks(data,tf) for tf in TIMEFRAMES}
    summary=[]; all_trades=[]; detail={}
    for strategy in STRATEGIES:
        for segment,lo,hi in [("DEVELOPMENT",start_ms,split),("UNTOUCHED_HOLDOUT",split,end_ms)]:
            result=simulate(strategy,data,cross,lo,hi,segment)
            metrics=summarize(result); summary.append(metrics); detail[f"{strategy}:{segment}"]=metrics
            for t in result["trades"]:
                t["segment"]=segment; all_trades.append(t)
            print(f"{strategy} {segment}: {metrics['closed_trades']} closed, Net R {metrics['net_R']}, PF {metrics['profit_factor']}, {metrics['balance_line_ru']}",flush=True)
    # Per symbol/timeframe breakdown for each strategy and segment.
    breakdown={}
    for strategy in STRATEGIES:
        for segment in ("DEVELOPMENT","UNTOUCHED_HOLDOUT"):
            subset=[t for t in all_trades if t["strategy"]==strategy and t["segment"]==segment]
            groups=defaultdict(list)
            for t in subset: groups[f"{t['symbol']}|{t['timeframe']}|{t['direction']}"].append(t)
            breakdown[f"{strategy}:{segment}"]={}
            for key,ts in sorted(groups.items()):
                gp=sum(t["net_pnl_usdt"] for t in ts if t["net_pnl_usdt"]>0)
                gl=abs(sum(t["net_pnl_usdt"] for t in ts if t["net_pnl_usdt"]<0))
                breakdown[f"{strategy}:{segment}"][key]={"trades":len(ts),"net_pnl_usdt":round(sum(t["net_pnl_usdt"] for t in ts),4),
                    "net_R":round(sum(t["net_R"] for t in ts),4),"profit_factor":round(gp/gl,4) if gl else ("INF" if gp>0 else None)}
    report={"spec":"research/SIX_STRATEGY_COMPARISON_SPEC.md","market":"OKX USDT perpetual swaps",
        "period_start_utc":datetime.fromtimestamp(start_ms/1000,timezone.utc).isoformat(),
        "period_end_utc_exclusive":datetime.fromtimestamp(end_ms/1000,timezone.utc).isoformat(),
        "holdout_start_utc":datetime.fromtimestamp(split/1000,timezone.utc).isoformat(),
        "holdout_fraction":0.30,"fee_per_side_pct":FEE*100,"slippage_per_side_pct":SLIPPAGE*100,
        "notional_usdt":NOTIONAL,"starting_balance_per_strategy_usdt":START_BALANCE,
        "daily_entry_cap_per_strategy":DAILY_ENTRY_CAP,"mode":"HISTORICAL_OFFLINE_SIMULATION_NO_ORDERS",
        "summary":summary,"per_symbol_timeframe_direction":breakdown}
    with open(os.path.join(args.out,"six_strategy_summary.json"),"w",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    if all_trades:
        with open(os.path.join(args.out,"six_strategy_trades.csv"),"w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(all_trades[0].keys())); w.writeheader(); w.writerows(all_trades)
    lines=["# Six strategy families — historical comparison","",
        f"Period: {report['period_start_utc']} to {report['period_end_utc_exclusive']} (UTC)",
        f"Untouched holdout starts: {report['holdout_start_utc']}","",
        "All results are offline historical simulations, not live or paper orders.","",
        "| Strategy | Segment | Closed | Wins | Losses | Win rate | Net R | PF | Max DD | Balance |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for m in summary:
        lines.append(f"| {m['strategy']} | {m['segment']} | {m['closed_trades']} | {m['wins']} | {m['losses']} | {m['win_rate_pct']}% | {m['net_R']} | {m['profit_factor']} | {m['max_drawdown_pct']}% | {m['balance_line_ru']} |")
    lines += ["","## Preliminary holdout gate","A strategy is only a candidate if holdout has at least 100 closed trades, positive net expectancy, PF > 1.10, and acceptable non-concentrated drawdown. Low sample is inconclusive; no holdout retuning is allowed.",""]
    with open(os.path.join(args.out,"six_strategy_report.md"),"w",encoding="utf-8") as f: f.write("\n".join(lines))
    print("Completed six-family comparison. Results are saved in the workflow artifact.",flush=True)

if __name__=="__main__": main()
