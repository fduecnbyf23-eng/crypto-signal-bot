"""Public OKX Rubik 4H derivatives statistics. No credentials or order endpoints."""
from __future__ import annotations
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request

BASE="https://www.okx.com"
PERIOD_MS=14_400_000
PAGE_SIZE=100
SPECS={
    "oi":("/api/v5/rubik/stat/contracts/open-interest-history",{},lambda row:float(row[3])),
    "taker":("/api/v5/rubik/stat/taker-volume-contract",{"unit":"2"},
             lambda row:float(row[2])/max(float(row[1]),1e-12)),
    "top_position":("/api/v5/rubik/stat/contracts/long-short-position-ratio-contract-top-trader",{},
                    lambda row:float(row[1])),
    "top_account":("/api/v5/rubik/stat/contracts/long-short-account-ratio-contract-top-trader",{},
                   lambda row:float(row[1])),
    "all_account":("/api/v5/rubik/stat/contracts/long-short-account-ratio-contract",{},
                   lambda row:float(row[1])),
}


def normalize_metric_rows(metric, rows):
    if metric not in SPECS:
        raise ValueError("Unknown OKX derivatives metric: "+metric)
    out={}
    extractor=SPECS[metric][2]
    for row in rows or []:
        if not isinstance(row,list) or len(row)<2:
            raise ValueError("Malformed OKX derivatives metric row: "+metric)
        try:
            ts=int(row[0]); value=extractor(row)
        except (TypeError,ValueError,IndexError,OverflowError) as exc:
            raise ValueError("Invalid OKX derivatives metric value: "+metric) from exc
        if ts<0 or not math.isfinite(value) or value<0 or (metric!="taker" and value<=0):
            raise ValueError("Non-positive/non-finite OKX derivatives metric: "+metric)
        if ts in out:
            raise ValueError("Duplicate OKX derivatives metric timestamp: "+metric)
        out[ts]=value
    stamps=sorted(out)
    records=[(ts+PERIOD_MS,out[ts],ts) for ts in stamps]
    return {"rows":records,"available":[x[0] for x in records]}


def _request(url,opener=urllib.request.urlopen):
    request=urllib.request.Request(url,headers={
        "User-Agent":"UnifiedPaperSimulator/1.0 (public OKX data only)",
        "Accept":"application/json"})
    last=None
    for attempt in range(5):
        try:
            with opener(request,timeout=20) as response:
                payload=json.loads(response.read().decode("utf-8"))
            if payload.get("code")!="0":
                raise RuntimeError("OKX Rubik error "+str(payload.get("code"))+": "+str(payload.get("msg")))
            return payload.get("data") or []
        except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError,RuntimeError) as exc:
            last=exc
            if attempt==4: break
            time.sleep(min(2**attempt,8))
    raise RuntimeError("OKX derivatives public request failed: "+str(last))


def fetch_latest_derivatives_metrics(instrument,*,opener=urllib.request.urlopen):
    if not instrument or not instrument.endswith("-USDT-SWAP"):
        raise ValueError("Derivatives metrics require an OKX USDT-SWAP instrument")
    result={}
    for metric,(path,extra,_) in SPECS.items():
        params={"instId":instrument,"period":"4H","limit":str(PAGE_SIZE),**extra}
        query=urllib.parse.urlencode(params)
        raw=_request(BASE+path+"?"+query,opener=opener)
        result[metric]=normalize_metric_rows(metric,raw)
        if not result[metric]["rows"]:
            raise RuntimeError("OKX returned no "+metric+" data for "+instrument)
        time.sleep(0.12)
    oi=result["oi"]["rows"]
    if len(oi)<4:
        raise RuntimeError("Insufficient open-interest history for 12h comparison: "+instrument)
    return result
