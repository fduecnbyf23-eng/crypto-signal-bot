"""Read-only OKX historical candle probe for the frozen all_filters timeframe set."""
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
SYMBOLS = ("BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
           "BNB-USDT-SWAP", "XRP-USDT-SWAP")
START = datetime(2025, 11, 9, tzinfo=timezone.utc)
END = datetime(2026, 2, 21, tzinfo=timezone.utc)
TRADE_BARS = {"15m": 900_000, "1H": 3_600_000, "4H": 14_400_000}
MARK_BARS = {"15m": 900_000}
PAGE_SIZE = 100
OUT = Path("okx_all_filters_data_probe_v2_artifacts")


class ProbeError(RuntimeError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def request_page(endpoint: str, inst_id: str, bar: str, cursor: str) -> dict:
    params = urllib.parse.urlencode({
        "instId": inst_id, "bar": bar, "after": cursor, "limit": str(PAGE_SIZE)
    })
    request = urllib.request.Request(
        BASE_URL + endpoint + "?" + params,
        headers={"User-Agent": "CryptoSignalAI-frozen-all-filters-research/1.0"},
        method="GET",
    )
    last_error = None
    for attempt in range(4):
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
            if attempt < 3:
                time.sleep(2 ** attempt)
    raise ProbeError(f"request failed after retries: {type(last_error).__name__}: {last_error}")


def parse_row(row: object, basis: str) -> tuple[int, dict]:
    expected_len = 9 if basis == "TRADE_PRICE" else 6
    if not isinstance(row, (list, tuple)) or len(row) != expected_len:
        raise ProbeError(f"{basis} candle must contain exactly {expected_len} fields")
    try:
        ts = int(str(row[0]))
    except (TypeError, ValueError):
        raise ProbeError("invalid candle timestamp") from None
    if ts <= 0 or str(row[-1]) != "1":
        raise ProbeError(f"invalid timestamp or unconfirmed candle at {ts}")
    values = {}
    for key, index in (("open", 1), ("high", 2), ("low", 3), ("close", 4)):
        try:
            number = float(str(row[index]))
        except (TypeError, ValueError):
            raise ProbeError(f"invalid {key} at {ts}") from None
        if not math.isfinite(number) or number <= 0:
            raise ProbeError(f"invalid {key} at {ts}")
        values[key] = str(row[index])
    if float(values["high"]) < max(float(values["open"]), float(values["close"]), float(values["low"])):
        raise ProbeError(f"invalid high at {ts}")
    if float(values["low"]) > min(float(values["open"]), float(values["close"]), float(values["high"])):
        raise ProbeError(f"invalid low at {ts}")
    if basis == "TRADE_PRICE":
        try:
            volume = float(str(row[5]))
        except (TypeError, ValueError):
            raise ProbeError(f"invalid volume at {ts}") from None
        if not math.isfinite(volume) or volume < 0:
            raise ProbeError(f"invalid volume at {ts}")
        values["volume"] = str(row[5])
    return ts, values


def save_raw(inst_id: str, basis: str, bar: str, page_no: int,
             endpoint: str, params: dict, payload: dict) -> None:
    folder = OUT / "raw" / inst_id.lower() / basis.lower() / bar / f"page_{page_no:03d}"
    folder.mkdir(parents=True, exist_ok=False)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode("utf-8")
    (folder / "response.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    manifest = {
        "schema_version": "okx-all-filters-probe-v1",
        "dataset": basis.lower(), "endpoint": endpoint,
        "instId": inst_id, "bar": bar, "request_params": params,
        "retrieved_at_utc": utc_now(), "record_count": len(payload.get("data", [])),
        "raw_response_sha256": hashlib.sha256(canonical).hexdigest(),
    }
    (folder / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def probe_series(inst_id: str, basis: str, bar: str, interval_ms: int,
                 start_ms: int, end_ms: int) -> dict:
    endpoint = ("/api/v5/market/history-candles" if basis == "TRADE_PRICE"
                else "/api/v5/market/history-mark-price-candles")
    expected = list(range(start_ms, end_ms, interval_ms))
    collected: dict[int, tuple[list, dict]] = {}
    pages_saved = 0
    cursor = str(end_ms + 1)
    error = None
    max_pages = (len(expected) + PAGE_SIZE - 1) // PAGE_SIZE + 3
    for page_no in range(1, max_pages + 1):
        params = {"instId": inst_id, "bar": bar, "after": cursor, "limit": str(PAGE_SIZE)}
        try:
            payload = request_page(endpoint, inst_id, bar, cursor)
            save_raw(inst_id, basis, bar, page_no, endpoint, params, payload)
            pages_saved += 1
            rows = payload["data"]
            if not rows:
                break
            stamps = []
            for raw_row in rows:
                ts, parsed = parse_row(raw_row, basis)
                stamps.append(ts)
                if start_ms <= ts < end_ms:
                    if ts in collected and collected[ts][0] != raw_row:
                        raise ProbeError(f"conflicting duplicate timestamp {ts}")
                    collected[ts] = (raw_row, parsed)
            oldest = min(stamps)
            if oldest <= start_ms or len(rows) < PAGE_SIZE:
                break
            cursor = str(oldest)
            time.sleep(0.12)
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            break
    else:
        error = "MAX_PAGES_REACHED_WINDOW_MAY_BE_INCOMPLETE"

    actual = sorted(collected)
    expected_set, actual_set = set(expected), set(actual)
    missing = sorted(expected_set - actual_set)
    extra = sorted(actual_set - expected_set)
    gaps = sum(1 for left, right in zip(actual, actual[1:]) if right-left != interval_ms)
    complete = not error and not missing and not extra and not gaps and actual == expected
    return {
        "status": "COMPLETE" if complete else ("PARTIAL" if actual else "NO_DATA"),
        "instId": inst_id, "price_basis": basis, "bar": bar,
        "endpoint": endpoint, "pages_saved": pages_saved,
        "confirmed_rows": len(actual), "expected_rows": len(expected),
        "missing_timestamps": len(missing), "unexpected_timestamps": len(extra),
        "gaps_between_rows": gaps, "first_timestamp_ms": actual[0] if actual else None,
        "last_timestamp_ms": actual[-1] if actual else None,
        "first_20_missing_timestamps_ms": missing[:20],
        "pagination_or_validation_error": error,
    }


def main() -> int:
    OUT.mkdir(exist_ok=False)
    start_ms, end_ms = int(START.timestamp()*1000), int(END.timestamp()*1000)
    summary = {
        "probe_version": "okx-all-filters-data-probe-v2",
        "started_at_utc": utc_now(),
        "target_window_utc": {
            "start_inclusive": START.isoformat(),
            "end_exclusive": END.isoformat(),
        },
        "symbols": {},
        "important_limitations": [
            "This probe only collects public historical candles; it does not run a strategy.",
            "Trade OHLC is a market aggregate, not a guaranteed executable fill.",
            "Historical funding and maintenance-margin tiers are not included.",
            "No credentials, private endpoints, orders, positions, Telegram, or live/paper trading are used.",
        ],
    }
    for symbol in SYMBOLS:
        series = {}
        for bar, interval in TRADE_BARS.items():
            series[f"TRADE_PRICE_{bar}"] = probe_series(
                symbol, "TRADE_PRICE", bar, interval, start_ms, end_ms
            )
            item = series[f"TRADE_PRICE_{bar}"]
            print(f"{symbol} TRADE {bar}: {item['status']} "
                  f"{item['confirmed_rows']}/{item['expected_rows']} "
                  f"pages={item['pages_saved']} gaps={item['gaps_between_rows']}", flush=True)
        for bar, interval in MARK_BARS.items():
            series[f"MARK_PRICE_{bar}"] = probe_series(
                symbol, "MARK_PRICE", bar, interval, start_ms, end_ms
            )
            item = series[f"MARK_PRICE_{bar}"]
            print(f"{symbol} MARK {bar}: {item['status']} "
                  f"{item['confirmed_rows']}/{item['expected_rows']} "
                  f"pages={item['pages_saved']} gaps={item['gaps_between_rows']}", flush=True)
        summary["symbols"][symbol] = series
    statuses = [v["status"] for x in summary["symbols"].values() for v in x.values()]
    summary["overall_status"] = "COMPLETE" if statuses and all(x == "COMPLETE" for x in statuses) else "INCOMPLETE"
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("OVERALL:", summary["overall_status"])
    return 0 if summary["overall_status"] == "COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
