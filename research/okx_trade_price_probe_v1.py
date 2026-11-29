"""Read-only probe for OKX historical trade-price OHLC candles.

Uses only the public GET /api/v5/market/history-candles endpoint.
No credentials, private endpoints, trading, Telegram, or backtests.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_URL = "https://www.okx.com"
ENDPOINT = "/api/v5/market/history-candles"
SYMBOLS = ("BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
           "BNB-USDT-SWAP", "XRP-USDT-SWAP")
START = datetime(2025, 8, 25, tzinfo=timezone.utc)
END = datetime(2025, 11, 24, tzinfo=timezone.utc)  # exclusive
BAR = "4H"
INTERVAL_MS = 4 * 60 * 60 * 1000
PAGE_SIZE = 100
MAX_PAGES = 12
OUT = Path("okx_trade_price_probe_artifacts")


class ProbeError(RuntimeError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def request_page(inst_id: str, after: str) -> dict:
    params = urllib.parse.urlencode({
        "instId": inst_id, "bar": BAR, "after": after, "limit": str(PAGE_SIZE)
    })
    request = urllib.request.Request(
        BASE_URL + ENDPOINT + "?" + params,
        headers={"User-Agent": "CryptoSignalAI-research-trade-data/1.0"},
        method="GET",
    )
    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status != 200:
                    raise ProbeError(f"HTTP status {response.status}")
                raw = response.read()
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict) or str(payload.get("code")) != "0":
                raise ProbeError(
                    f"OKX API error code={payload.get('code') if isinstance(payload, dict) else None!r} "
                    f"msg={payload.get('msg') if isinstance(payload, dict) else None!r}"
                )
            if not isinstance(payload.get("data"), list):
                raise ProbeError("OKX response data is not a list")
            return payload
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(2 ** attempt)
    raise ProbeError(f"request failed after 3 attempts: {type(last_error).__name__}: {last_error}")


def parse_row(row: object) -> tuple[int, dict]:
    if not isinstance(row, (list, tuple)) or len(row) != 9:
        raise ProbeError("trade-price candle must contain exactly 9 fields")
    try:
        ts = int(str(row[0]))
    except (TypeError, ValueError):
        raise ProbeError("invalid candle timestamp") from None
    if ts <= 0:
        raise ProbeError("non-positive candle timestamp")
    values = {}
    for key, index in (("open", 1), ("high", 2), ("low", 3), ("close", 4)):
        try:
            number = float(str(row[index]))
        except (TypeError, ValueError):
            raise ProbeError(f"invalid {key} at {ts}") from None
        if not math.isfinite(number) or number <= 0:
            raise ProbeError(f"non-finite or non-positive {key} at {ts}")
        values[key] = str(row[index])
    for key, index in (("vol", 5), ("vol_ccy", 6), ("vol_ccy_quote", 7)):
        try:
            number = float(str(row[index]))
        except (TypeError, ValueError):
            raise ProbeError(f"invalid {key} at {ts}") from None
        if not math.isfinite(number) or number < 0:
            raise ProbeError(f"invalid {key} at {ts}")
        values[key] = str(row[index])
    if float(values["high"]) < max(float(values["open"]), float(values["close"]),
                                    float(values["low"])):
        raise ProbeError(f"invalid high at {ts}")
    if float(values["low"]) > min(float(values["open"]), float(values["close"]),
                                   float(values["high"])):
        raise ProbeError(f"invalid low at {ts}")
    if str(row[8]) != "1":
        raise ProbeError(f"unconfirmed candle at {ts}")
    values["confirm"] = "1"
    return ts, values


def save_raw(inst_id: str, page_no: int, params: dict, payload: dict) -> dict:
    folder = OUT / "raw" / inst_id.lower() / f"page_{page_no:02d}"
    folder.mkdir(parents=True, exist_ok=False)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode("utf-8")
    (folder / "response.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    manifest = {
        "schema_version": "okx-trade-price-probe-v1",
        "dataset": "trade_price_candles",
        "endpoint": ENDPOINT,
        "request_params": params,
        "retrieved_at_utc": utc_now(),
        "record_count": len(payload.get("data", [])),
        "raw_response_sha256": hashlib.sha256(canonical).hexdigest(),
    }
    (folder / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def probe_symbol(inst_id: str, start_ms: int, end_ms: int,
                 expected: list[int]) -> dict:
    collected: dict[int, tuple[list, dict]] = {}
    pages_saved = 0
    cursor = str(end_ms + 1)
    error = None
    for page_no in range(1, MAX_PAGES + 1):
        params = {"instId": inst_id, "bar": BAR, "after": cursor,
                  "limit": str(PAGE_SIZE)}
        try:
            payload = request_page(inst_id, cursor)
            save_raw(inst_id, page_no, params, payload)
            pages_saved += 1
            rows = payload["data"]
            if not rows:
                break
            stamps = []
            for raw_row in rows:
                ts, parsed = parse_row(raw_row)
                stamps.append(ts)
                if start_ms <= ts < end_ms:
                    if ts in collected and collected[ts][0] != raw_row:
                        raise ProbeError(f"conflicting duplicate timestamp {ts}")
                    collected[ts] = (raw_row, parsed)
            oldest = min(stamps)
            if oldest <= start_ms or len(rows) < PAGE_SIZE:
                break
            cursor = str(oldest)
            time.sleep(0.15)
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            break
    else:
        error = "MAX_PAGES_REACHED_WINDOW_MAY_BE_INCOMPLETE"

    actual = sorted(collected)
    expected_set = set(expected)
    actual_set = set(actual)
    missing = sorted(expected_set - actual_set)
    extra = sorted(actual_set - expected_set)
    gaps = sum(1 for left, right in zip(actual, actual[1:])
               if right - left != INTERVAL_MS)
    complete = not error and not missing and not extra and not gaps and len(actual) == len(expected)
    return {
        "status": "COMPLETE" if complete else ("PARTIAL" if actual else "NO_DATA"),
        "instId": inst_id,
        "bar": BAR,
        "price_basis": "TRADE_PRICE",
        "pages_saved": pages_saved,
        "confirmed_rows": len(actual),
        "expected_rows": len(expected),
        "coverage_fraction": round(len(actual_set) / len(expected_set), 6),
        "missing_intervals": len(missing),
        "unexpected_timestamps": len(extra),
        "gaps_between_rows": gaps,
        "first_timestamp_ms": actual[0] if actual else None,
        "last_timestamp_ms": actual[-1] if actual else None,
        "first_20_missing_timestamps_ms": missing[:20],
        "pagination_or_validation_error": error,
        "volume_fields_validated": True,
    }


def main() -> int:
    OUT.mkdir(exist_ok=False)
    start_ms = int(START.timestamp() * 1000)
    end_ms = int(END.timestamp() * 1000)
    expected = list(range(start_ms, end_ms, INTERVAL_MS))
    summary = {
        "probe_version": "okx-trade-price-probe-v1",
        "started_at_utc": utc_now(),
        "target_window_utc": {
            "start_inclusive": START.isoformat(),
            "end_exclusive": END.isoformat(),
        },
        "endpoint": ENDPOINT,
        "bar": BAR,
        "price_basis": "TRADE_PRICE",
        "expected_rows_per_symbol": len(expected),
        "symbols": {},
        "important_limitations": [
            "OHLC trade-price candles are market aggregates, not guaranteed executable fills.",
            "No bid/ask spread, order-book depth, slippage, or intrabar fill sequence is inferred.",
            "This probe does not run a strategy or backtest.",
            "No credentials, private endpoints, orders, positions, or Telegram are used.",
        ],
    }
    for inst_id in SYMBOLS:
        result = probe_symbol(inst_id, start_ms, end_ms, expected)
        summary["symbols"][inst_id] = result
        print(f"{inst_id}: {result['status']} "
              f"{result['confirmed_rows']}/{result['expected_rows']} "
              f"rows; pages={result['pages_saved']}; "
              f"gaps={result['gaps_between_rows']}")
    statuses = [item["status"] for item in summary["symbols"].values()]
    summary["overall_status"] = "COMPLETE" if all(s == "COMPLETE" for s in statuses) else "INCOMPLETE"
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("OVERALL:", summary["overall_status"])
    return 0 if summary["overall_status"] == "COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
