#!/usr/bin/env python3
"""Download closed OKX historical Mark Price candles matching the Trade Price archive."""
from __future__ import annotations
import json, time, urllib.parse, urllib.request
from pathlib import Path

BASE = "https://www.okx.com"
SYMBOLS = ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP", "BNB-USDT-SWAP", "XRP-USDT-SWAP"]
BARS = {"1H": 3_600_000, "4H": 14_400_000}

def get_json(path: str, params: dict) -> dict:
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "chart-pattern-research/1.0"})
    last_error = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if payload.get("code") != "0":
                raise RuntimeError(f"OKX API error: {payload}")
            return payload
        except Exception as exc:
            last_error = exc
            time.sleep(1.0 + attempt * 1.5)
    raise RuntimeError(f"Request failed after retries: {url}: {last_error}")

def download_mark(inst_id: str, bar: str, start_ms: int, end_ms: int) -> list[list]:
    rows: dict[int, list] = {}
    cursor = end_ms + BARS[bar]
    while True:
        payload = get_json("/api/v5/market/history-mark-price-candles", {
            "instId": inst_id, "bar": bar, "after": str(cursor), "limit": "100"
        })
        batch = payload.get("data", [])
        if not batch:
            break
        oldest = min(int(x[0]) for x in batch)
        for row in batch:
            ts = int(row[0])
            if start_ms <= ts <= end_ms and len(row) >= 6 and row[5] == "1":
                rows[ts] = row
        if oldest <= start_ms or oldest >= cursor:
            break
        cursor = oldest
        time.sleep(0.12)
    return [rows[k] for k in sorted(rows)]

def main() -> None:
    root = Path("chart-pattern-data")
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    start_ms, end_ms = int(manifest["start_ms"]), int(manifest["end_ms"])
    for symbol in SYMBOLS:
        stem = symbol.replace("-", "_")
        for bar in BARS:
            rows = download_mark(symbol, bar, start_ms, end_ms)
            name = f"{stem}_{bar}_mark.json"
            (root / name).write_text(json.dumps(rows, separators=(",", ":")), encoding="utf-8")
            manifest["files"][name] = {
                "kind": "closed_mark_price_candles", "symbol": symbol, "bar": bar,
                "count": len(rows),
                "first_ts": int(rows[0][0]) if rows else None,
                "last_ts": int(rows[-1][0]) if rows else None,
            }
            print(f"{name}: {len(rows)}")
    manifest["mark_price_source"] = "OKX GET /api/v5/market/history-mark-price-candles"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
