#!/usr/bin/env python3
"""Download 365 days of closed OKX USDT-SWAP 1H/4H candles for six-family research."""
import argparse, csv, json, os, time, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta

BASE = "https://www.okx.com/api/v5/market/history-candles"
SYMBOLS = ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP", "BNB-USDT-SWAP", "XRP-USDT-SWAP"]
TIMEFRAMES = {"1H": 3600000, "4H": 14400000}
FIELDS = ["timestamp_ms", "utc_time", "open", "high", "low", "close", "volume_quote", "confirm"]
last_request = 0.0

def get_page(params):
    global last_request
    wait = 0.12 - (time.monotonic() - last_request)
    if wait > 0: time.sleep(wait)
    url = BASE + "?" + urllib.parse.urlencode(params)
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "CryptoSignalAI-SixFamilyResearch/1.0"})
            with urllib.request.urlopen(req, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
            last_request = time.monotonic()
            if payload.get("code") != "0":
                raise RuntimeError(f"OKX error {payload.get('code')}: {payload.get('msg')}")
            return payload.get("data", [])
        except Exception:
            if attempt == 5: raise
            time.sleep(min(2 ** attempt, 20))
    return []

def download(inst_id, bar, cutoff_ms):
    rows, cursor, pages = {}, None, 0
    while True:
        params = {"instId": inst_id, "bar": bar, "limit": "100"}
        if cursor is not None: params["after"] = str(cursor)
        batch = get_page(params)
        pages += 1
        if not batch: break
        oldest = min(int(row[0]) for row in batch)
        for row in batch:
            ts = int(row[0])
            if ts >= cutoff_ms and row[8] == "1": rows[ts] = row
        if oldest <= cutoff_ms: break
        if cursor is not None and oldest >= cursor:
            raise RuntimeError(f"Pagination did not move backward: {inst_id} {bar}")
        cursor = oldest
        if pages > 2000: raise RuntimeError("Safety stop: too many pages")
    return [rows[k] for k in sorted(rows)], pages

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--out", default="six-family-data")
    args = ap.parse_args()
    if args.days != 365: raise SystemExit("This frozen comparison requires exactly 365 days.")
    os.makedirs(args.out, exist_ok=True)
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=365)
    cutoff = int(start.timestamp() * 1000)
    manifest = {"source":"OKX public history-candles API","market":"USDT-SWAP","downloaded_at_utc":end.isoformat(),
                "start_utc":start.isoformat(),"end_utc":end.isoformat(),"closed_candles_only":True,"instruments":{}}
    for n, inst in enumerate(SYMBOLS, 1):
        for tf in TIMEFRAMES:
            print(f"[{n}/5] {inst} {tf}", flush=True)
            candles, pages = download(inst, tf, cutoff)
            if len(candles) < (8000 if tf == "1H" else 1900):
                raise RuntimeError(f"Insufficient closed candles for {inst} {tf}: {len(candles)}")
            name = f"{inst.replace('-', '_')}_{tf}.csv"
            with open(os.path.join(args.out, name), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f); w.writerow(FIELDS)
                for row in candles:
                    ts = int(row[0])
                    w.writerow([ts, datetime.fromtimestamp(ts/1000, timezone.utc).isoformat(),
                                row[1],row[2],row[3],row[4],row[7],row[8]])
            manifest["instruments"][f"{inst}:{tf}"] = {"file":name,"candles":len(candles),"pages":pages,
                "first_timestamp_ms":int(candles[0][0]),"last_timestamp_ms":int(candles[-1][0])}
    with open(os.path.join(args.out,"manifest.json"),"w",encoding="utf-8") as f:
        json.dump(manifest,f,ensure_ascii=False,indent=2)
    print("Closed candle archive complete.",flush=True)

if __name__ == "__main__": main()
