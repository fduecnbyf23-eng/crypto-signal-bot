#!/usr/bin/env python3
"""Download fixed-window OKX SWAP funding archive for independent validation."""
import argparse, csv, json, os
from datetime import datetime, timezone
import download_okx_funding_archive as source

def to_ms(value):
    dt=datetime.fromisoformat(value.replace("Z","+00:00"))
    if dt.tzinfo is None: raise ValueError("UTC timezone is required")
    return int(dt.astimezone(timezone.utc).timestamp()*1000)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--start-utc",default="2024-11-26T00:00:00Z")
    ap.add_argument("--end-utc",default="2025-11-26T00:00:00Z")
    ap.add_argument("--out",default="independent-regime-data")
    a=ap.parse_args(); start=to_ms(a.start_utc); end=to_ms(a.end_utc)
    if end-start!=365*86400000: raise SystemExit("Independent funding window must be exactly 365 days.")
    os.makedirs(a.out,exist_ok=True)
    manifest={"source":"OKX public monthly market-data-history funding archive",
              "start_utc":datetime.fromtimestamp(start/1000,timezone.utc).isoformat(),
              "end_utc_exclusive":datetime.fromtimestamp(end/1000,timezone.utc).isoformat(),
              "archive_timezone":"UTC+8","instruments":{}}
    for inst in source.SYMBOLS:
        print(f"Downloading funding archive {inst}",flush=True)
        rates={}; source.add_archive_rates(inst,start,end,rates)
        rows=[rates[k] for k in sorted(rates)]
        expected=(end-start)/(8*3600000)
        coverage=len(rows)/expected if expected else 0
        if coverage<0.90: raise RuntimeError(f"Funding coverage too low for {inst}: {coverage:.1%}")
        name=inst.replace("-","_")+"_funding.csv"
        with open(os.path.join(a.out,name),"w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=["funding_time_ms","utc_time","rate","rate_field"])
            w.writeheader(); w.writerows(rows)
        manifest["instruments"][inst]={"file":name,"records":len(rows),"approx_8h_coverage":round(coverage,4),
            "first_ms":rows[0]["funding_time_ms"],"last_ms":rows[-1]["funding_time_ms"]}
    with open(os.path.join(a.out,"funding_manifest.json"),"w",encoding="utf-8") as f:
        json.dump(manifest,f,ensure_ascii=False,indent=2)
    print("Independent funding archive complete.",flush=True)

if __name__=="__main__": main()
