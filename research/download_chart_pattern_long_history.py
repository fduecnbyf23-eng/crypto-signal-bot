#!/usr/bin/env python3
"""Build a multi-year OKX Trade/Mark/funding archive for isolated chart-pattern replay.

Read-only public market-data endpoints and OKX's public historical funding ZIP archive.
No credentials, account endpoints, or order endpoints are used.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import time
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://www.okx.com"
SYMBOLS = ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP", "BNB-USDT-SWAP", "XRP-USDT-SWAP"]
FAMILIES = [x.removesuffix("-SWAP") for x in SYMBOLS]
BARS = {"1H": 3_600_000, "4H": 14_400_000}
START = datetime(2023, 7, 1, 0, 0, tzinfo=timezone.utc)
END = datetime(2026, 10, 31, 23, 0, tzinfo=timezone.utc)
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; chart-pattern-research/1.0)", "Accept": "application/json"}

def request_bytes(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    last = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return response.read()
        except Exception as exc:
            last = exc
            time.sleep(1.0 + attempt * 1.5)
    raise RuntimeError(f"Download failed after retries: {url}: {last}")

def get_json(path: str, params: dict) -> dict:
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    payload = json.loads(request_bytes(url, timeout=40).decode("utf-8"))
    if payload.get("code") != "0":
        raise RuntimeError(f"OKX API error: {payload}")
    return payload

def download_candles(inst_id: str, bar: str, start_ms: int, end_ms: int, mark: bool) -> list[list]:
    endpoint = ("/api/v5/market/history-mark-price-candles" if mark
                else "/api/v5/market/history-candles")
    rows: dict[int, list] = {}
    cursor = end_ms + BARS[bar]
    previous_oldest = math.inf
    pages = 0
    while cursor > start_ms and pages < 10000:
        payload = get_json(endpoint, {"instId": inst_id, "bar": bar, "after": str(cursor), "limit": "100"})
        batch = payload.get("data", [])
        if not batch:
            break
        oldest = min(int(x[0]) for x in batch)
        expected_len = 6 if mark else 9
        confirm_index = 5 if mark else 8
        for row in batch:
            ts = int(row[0])
            if start_ms <= ts <= end_ms and len(row) >= expected_len and row[confirm_index] == "1":
                rows[ts] = row
        if oldest <= start_ms:
            break
        if oldest >= previous_oldest:
            raise RuntimeError(f"Non-progressing candle pagination for {inst_id} {bar} mark={mark}")
        previous_oldest = oldest
        cursor = oldest
        pages += 1
        time.sleep(0.12)
    if pages >= 10000:
        raise RuntimeError(f"Candle pagination safety limit reached for {inst_id} {bar}")
    return [rows[k] for k in sorted(rows)]

def month_starts(start: datetime, end: datetime):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield y, m
        if m == 12:
            y, m = y + 1, 1
        else:
            m += 1

def parse_funding_zip(raw: bytes, expected_symbol: str) -> list[dict]:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        if len(members) != 1:
            raise RuntimeError(f"Expected exactly one CSV in funding ZIP; found {members}")
        text = archive.read(members[0]).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    required = {"instrument_name", "funding_rate", "funding_time"}
    if not reader.fieldnames or not required.issubset({x.strip() for x in reader.fieldnames}):
        raise RuntimeError(f"Unexpected OKX funding CSV columns: {reader.fieldnames}")
    rows = []
    for row in reader:
        if row.get("instrument_name") != expected_symbol:
            continue
        rate = row.get("funding_rate")
        ts = row.get("funding_time")
        if rate in (None, "") or ts in (None, ""):
            raise RuntimeError(f"Missing funding value in {expected_symbol} archive row")
        rows.append({"fundingTime": str(int(ts)), "fundingRate": str(float(rate))})
    return rows

def download_funding_month(symbol: str, year: int, month: int) -> tuple[list[dict], dict]:
    ym = f"{year}-{month:02d}"
    # Module 3 is funding. Module-3 monthly archive dates use UTC+8 calendar boundaries.
    month_start_utc8 = datetime(year, month, 1, 0, 0, tzinfo=timezone.utc).timestamp() * 1000 - 8 * 3_600_000
    params = {
        "module": "3", "instType": "SWAP", "dateAggrType": "monthly",
        "begin": str(int(month_start_utc8)), "end": str(int(month_start_utc8)),
        "instFamilyList": ",".join(FAMILIES),
    }
    listing = get_json("/api/v5/public/market-data-history", params)
    filename = f"{symbol}-fundingrates-{ym}.zip"
    groups = []
    for entry in listing.get("data", []):
        for detail in entry.get("details", []):
            groups.extend(detail.get("groupDetails", []))
    file_info = next((x for x in groups if x.get("filename") == filename), None)
    if not file_info or not file_info.get("url"):
        raise RuntimeError(f"OKX did not return expected funding file {filename}")
    raw = request_bytes(file_info["url"], timeout=180)
    digest = hashlib.sha256(raw).hexdigest()
    rows = parse_funding_zip(raw, symbol)
    receipt = {"filename": filename, "sha256": digest, "size_bytes": len(raw),
               "dateTs": file_info.get("dateTs", file_info.get("dataTs"))}
    return rows, receipt

def main() -> None:
    root = Path("chart-pattern-data-long")
    root.mkdir(parents=True, exist_ok=True)
    start_ms, end_ms = int(START.timestamp() * 1000), int(END.timestamp() * 1000)
    days = math.ceil((end_ms - start_ms + 1) / 86_400_000)
    manifest = {
        "source": "OKX public REST API v5 and official public historical funding archive",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "start_ms": start_ms, "end_ms": end_ms, "days_requested": days,
        "start_utc": START.isoformat(), "end_utc": END.isoformat(),
        "symbols": SYMBOLS, "timeframes": list(BARS), "files": {},
        "funding_archive_source": "GET /api/v5/public/market-data-history module=3 monthly; official OKX ZIP files",
        "funding_archive_receipts": [],
    }

    for symbol in SYMBOLS:
        stem = symbol.replace("-", "_")
        for bar in BARS:
            for is_mark in (False, True):
                rows = download_candles(symbol, bar, start_ms, end_ms, is_mark)
                suffix = "_mark" if is_mark else ""
                name = f"{stem}_{bar}{suffix}.json"
                (root / name).write_text(json.dumps(rows, separators=(",", ":")), encoding="utf-8")
                manifest["files"][name] = {
                    "kind": "closed_mark_price_candles" if is_mark else "closed_trade_price_candles",
                    "symbol": symbol, "bar": bar, "count": len(rows),
                    "first_ts": int(rows[0][0]) if rows else None,
                    "last_ts": int(rows[-1][0]) if rows else None,
                }
                print(f"{name}: {len(rows)}")

        funding_by_ts = {}
        for year, month in month_starts(START, END):
            rows, receipt = download_funding_month(symbol, year, month)
            manifest["funding_archive_receipts"].append({"symbol": symbol, **receipt})
            for row in rows:
                ts = int(row["fundingTime"])
                if start_ms <= ts <= end_ms:
                    funding_by_ts[ts] = row
            time.sleep(0.45)
        funding_rows = [funding_by_ts[k] for k in sorted(funding_by_ts)]
        name = f"{stem}_funding.json"
        (root / name).write_text(json.dumps(funding_rows, separators=(",", ":")), encoding="utf-8")
        manifest["files"][name] = {
            "kind": "funding", "symbol": symbol, "count": len(funding_rows),
            "first_ts": int(funding_rows[0]["fundingTime"]) if funding_rows else None,
            "last_ts": int(funding_rows[-1]["fundingTime"]) if funding_rows else None,
        }
        print(f"{name}: {len(funding_rows)}")

    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"days": days, "symbols": len(SYMBOLS), "timeframes": len(BARS),
                      "files": len(manifest["files"]), "out": str(root)}, indent=2))

if __name__ == "__main__":
    main()
