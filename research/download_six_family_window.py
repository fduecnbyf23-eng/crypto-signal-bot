#!/usr/bin/env python3
"""Download fixed-window OKX SWAP 1H/4H candles for independent candidate validation."""
import argparse, csv, json, os
from datetime import datetime, timezone
from download_okx_candles import get_page, SWAPS, FIELDS

TIMEFRAMES={"1H":3600000,"4H":14400000}

def to_ms(value):
    dt=datetime.fromisoformat(value.replace("Z","+00:00"))
    if dt.tzinfo is None: raise ValueError("UTC timezone is required")
    return int(dt.astimezone(timezone.utc).timestamp()*1000)

def download(inst,tf,start_ms,end_ms):
    rows={}; cursor=None; pages=0
    while True:
        params={"instId":inst,"bar":tf,"limit":"100"}
        if cursor is not None: params["after"]=str(cursor)
        batch=get_page(params); pages+=1
        if not batch: break
        oldest=min(int(x[0]) for x in batch)
        for row in batch:
            ts=int(row[0])
            if start_ms<=ts<end_ms and row[8]=="1": rows[ts]=row
        if oldest<=start_ms: break
        if cursor is not None and oldest>=cursor: raise RuntimeError(f"Pagination stalled for {inst} {tf}")
        cursor=oldest
        if pages>2000: raise RuntimeError("Safety stop: too many pages")
    return [rows[k] for k in sorted(rows)],pages

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--start-utc",default="2024-11-26T00:00:00Z")
    ap.add_argument("--end-utc",default="2025-11-26T00:00:00Z")
    ap.add_argument("--out",default="independent-regime-data")
    a=ap.parse_args(); start=to_ms(a.start_utc); end=to_ms(a.end_utc)
    if end-start!=365*86400000: raise SystemExit("Independent validation window must be exactly 365 days.")
    os.makedirs(a.out,exist_ok=True)
    manifest={"source":"OKX public history-candles API","market":"USDT-SWAP",
              "start_utc":datetime.fromtimestamp(start/1000,timezone.utc).isoformat(),
              "end_utc_exclusive":datetime.fromtimestamp(end/1000,timezone.utc).isoformat(),
              "closed_candles_only":True,"instruments":{}}
    for inst in SWAPS:
        for tf in TIMEFRAMES:
            print(f"Downloading {inst} {tf}",flush=True)
            rows,pages=download(inst,tf,start,end)
            minimum=8500 if tf=="1H" else 2100
            if len(rows)<minimum: raise RuntimeError(f"Insufficient independent candles: {inst} {tf} {len(rows)}")
            name=f"{inst.replace('-','_')}_{tf}.csv"
            with open(os.path.join(a.out,name),"w",newline="",encoding="utf-8") as f:
                w=csv.writer(f); w.writerow(FIELDS)
                for row in rows:
                    ts=int(row[0])
                    w.writerow([ts,datetime.fromtimestamp(ts/1000,timezone.utc).isoformat(),*row[1:8],row[8]])
            manifest["instruments"][f"{inst}:{tf}"]={"file":name,"candles":len(rows),"pages":pages,
                "first_timestamp_ms":int(rows[0][0]),"last_timestamp_ms":int(rows[-1][0])}
    with open(os.path.join(a.out,"manifest.json"),"w",encoding="utf-8") as f:
        json.dump(manifest,f,ensure_ascii=False,indent=2)
    print("Independent fixed-window candle archive complete.",flush=True)

if __name__=="__main__": main()
