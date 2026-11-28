"""Read-only live availability probe for OKX public historical data.

No credentials, private endpoints, trading endpoints, Telegram, or backtests.
Raw responses and SHA-256 manifests are written as a CI artifact only.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from okx_public_data_v1 import (
    BASE_URL, ENDPOINTS, OkxPublicClient, DataQualityError,
    parse_mark_price_candles, validate_envelope, validate_funding_history,
    validate_swap_instrument,
)

SYMBOLS = ("BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
           "BNB-USDT-SWAP", "XRP-USDT-SWAP")
START = datetime(2025, 8, 25, tzinfo=timezone.utc)
END = datetime(2025, 11, 24, tzinfo=timezone.utc)  # exclusive; includes Nov 23
INTERVAL_MS = 4 * 60 * 60 * 1000
OUT = Path("okx_probe_artifacts")
MARK_PAGE_SIZE = 100
FUNDING_PAGE_SIZE = 400
MAX_MARK_PAGES = 12


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_snapshot(name: str, dataset: str, params: dict, response: dict) -> dict:
    folder = OUT / "raw" / name
    folder.mkdir(parents=True, exist_ok=False)
    canonical = json.dumps(response, sort_keys=True, separators=(",", ":"),
                            ensure_ascii=False).encode("utf-8")
    (folder / "response.json").write_text(
        json.dumps(response, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    manifest = {
        "schema_version": "okx-availability-probe-v1",
        "dataset": dataset,
        "endpoint": ENDPOINTS[dataset],
        "base_url": BASE_URL,
        "request_params": params,
        "retrieved_at_utc": utc_now(),
        "http_payload_code": response.get("code") if isinstance(response, dict) else None,
        "http_payload_message": response.get("msg") if isinstance(response, dict) else None,
        "record_count": len(response.get("data", [])) if isinstance(response, dict)
                        and isinstance(response.get("data"), list) else None,
        "raw_response_sha256": hashlib.sha256(canonical).hexdigest(),
    }
    (folder / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def fetch_and_save(client: OkxPublicClient, dataset: str, params: dict,
                   name: str, delay: float = 0.25) -> dict:
    time.sleep(delay)
    try:
        response = client.get(dataset, params)
        error = None
    except Exception as exc:  # retain a structured error; continue other symbols
        response = {"probe_error": type(exc).__name__, "message": str(exc),
                    "request_params": params}
        error = f"{type(exc).__name__}: {exc}"
    manifest = save_snapshot(name, dataset, params, response)
    return {"response": response, "manifest": manifest, "error": error}


def main() -> int:
    OUT.mkdir(exist_ok=False)
    client = OkxPublicClient(timeout_seconds=30)
    summary = {
        "probe_version": "okx-availability-probe-v1",
        "started_at_utc": utc_now(),
        "target_window_utc": {"start_inclusive": START.isoformat(),
                              "end_exclusive": END.isoformat()},
        "mark_price_bar": "4H",
        "mark_price_interval_ms": INTERVAL_MS,
        "symbols": {},
        "important_limitations": [
            "This probe does not run a strategy or backtest.",
            "Funding endpoint retention is limited; old target-window funding may be unavailable.",
            "Current instrument metadata is not historical point-in-time metadata.",
            "Public historical maintenance margin tiers are not available through the documented public API.",
            "Mark-price coverage is assessed at 4H granularity, not at intrabar execution granularity.",
        ],
    }

    # One current public SWAP instrument metadata response, then select requested IDs.
    instruments = fetch_and_save(
        client, "instruments", {"instType": "SWAP"}, "instruments_all_swaps"
    )
    instrument_rows = []
    if not instruments["error"]:
        try:
            instrument_rows = validate_envelope(instruments["response"])
        except DataQualityError as exc:
            instruments["error"] = str(exc)
    instrument_map = {}
    for row in instrument_rows:
        if isinstance(row, dict) and row.get("instId") in SYMBOLS:
            try:
                instrument_map[row["instId"]] = validate_swap_instrument(row)
            except DataQualityError:
                pass

    start_ms = int(START.timestamp() * 1000)
    end_ms = int(END.timestamp() * 1000)
    expected = list(range(start_ms, end_ms, INTERVAL_MS))

    for inst_id in SYMBOLS:
        item = {
            "current_instrument_metadata": instrument_map.get(inst_id),
            "instrument_metadata_found": inst_id in instrument_map,
            "mark_price_recent": {},
            "mark_price_target_window": {},
            "funding_recent": {},
            "funding_target_window": {},
        }

        # Recent mark-price sample: latest 100 4H candles.
        recent = fetch_and_save(
            client, "mark_price_candles",
            {"instId": inst_id, "bar": "4H", "limit": str(MARK_PAGE_SIZE)},
            f"{inst_id.lower()}_mark_recent",
        )
        if recent["error"]:
            item["mark_price_recent"] = {"status": "REQUEST_ERROR", "error": recent["error"]}
        else:
            try:
                rows = validate_envelope(recent["response"])
                parsed, _ = parse_mark_price_candles(
                    rows, max(1, int(START.timestamp() * 1000) - 10**12),
                    int(datetime.now(timezone.utc).timestamp() * 1000) + 1,
                )
                item["mark_price_recent"] = {
                    "status": "OK" if parsed else "EMPTY",
                    "confirmed_rows": len(parsed),
                    "oldest_timestamp_ms": parsed[0]["timestamp_ms"] if parsed else None,
                    "newest_timestamp_ms": parsed[-1]["timestamp_ms"] if parsed else None,
                }
            except DataQualityError as exc:
                item["mark_price_recent"] = {"status": "VALIDATION_ERROR", "error": str(exc)}

        # Target 2025 window: bounded backward pagination, 4H bars, 100 rows/page.
        target_rows = {}
        page_count = 0
        cursor = str(end_ms + 1)
        target_error = None
        for page_no in range(MAX_MARK_PAGES):
            params = {"instId": inst_id, "bar": "4H", "after": cursor,
                      "limit": str(MARK_PAGE_SIZE)}
            page = fetch_and_save(
                client, "mark_price_candles", params,
                f"{inst_id.lower()}_mark_target_page_{page_no + 1:02d}",
            )
            page_count += 1
            if page["error"]:
                target_error = page["error"]
                break
            try:
                raw_rows = validate_envelope(page["response"])
                if not raw_rows:
                    break
                stamps = []
                for row in raw_rows:
                    if not isinstance(row, (list, tuple)) or len(row) != 6:
                        raise DataQualityError("malformed mark-price candle row")
                    ts = int(row[0])
                    stamps.append(ts)
                    if start_ms <= ts < end_ms:
                        if ts in target_rows and target_rows[ts] != row:
                            raise DataQualityError(f"conflicting duplicate candle timestamp {ts}")
                        target_rows[ts] = row
                oldest = min(stamps)
                if oldest <= start_ms or len(raw_rows) < MARK_PAGE_SIZE:
                    break
                cursor = str(oldest)
            except (DataQualityError, TypeError, ValueError) as exc:
                target_error = str(exc)
                break
        else:
            target_error = "MAX_MARK_PAGES_REACHED_WINDOW_MAY_BE_INCOMPLETE"

        try:
            ordered, gaps = parse_mark_price_candles(
                list(target_rows.values()), start_ms, end_ms, INTERVAL_MS
            )
            actual = {r["timestamp_ms"] for r in ordered}
            missing = sorted(set(expected) - actual)
            extra = sorted(actual - set(expected))
            coverage = len(actual) / len(expected) if expected else 0.0
            status = "COMPLETE" if not missing and not extra and not target_error else (
                "PARTIAL" if ordered else "NO_DATA"
            )
            item["mark_price_target_window"] = {
                "status": status, "bar": "4H", "pages_saved": page_count,
                "confirmed_rows": len(ordered), "expected_rows": len(expected),
                "coverage_fraction": round(coverage, 6),
                "missing_intervals": len(missing), "unexpected_timestamps": len(extra),
                "first_timestamp_ms": ordered[0]["timestamp_ms"] if ordered else None,
                "last_timestamp_ms": ordered[-1]["timestamp_ms"] if ordered else None,
                "first_20_missing_timestamps_ms": missing[:20],
                "pagination_or_validation_error": target_error,
                "gaps_between_rows": len(gaps),
            }
        except DataQualityError as exc:
            item["mark_price_target_window"] = {
                "status": "VALIDATION_ERROR", "pages_saved": page_count,
                "pagination_or_validation_error": str(exc),
            }

        # Recent funding: latest page, and the old target window (expected to be
        # outside the documented retention window). Both raw responses are retained.
        funding_recent = fetch_and_save(
            client, "funding_history",
            {"instId": inst_id, "limit": str(FUNDING_PAGE_SIZE)},
            f"{inst_id.lower()}_funding_recent",
        )
        if funding_recent["error"]:
            item["funding_recent"] = {"status": "REQUEST_ERROR", "error": funding_recent["error"]}
        else:
            try:
                raw = validate_envelope(funding_recent["response"])
                valid = validate_funding_history(
                    raw, max(1, int(datetime.now(timezone.utc).timestamp() * 1000) - 100*86400000),
                    int(datetime.now(timezone.utc).timestamp() * 1000) + 1, inst_id
                )
                item["funding_recent"] = {
                    "status": "OK" if valid else "EMPTY", "rows_in_recent_100d": len(valid),
                    "oldest_funding_time_ms": valid[0]["fundingTime"] if valid else None,
                    "newest_funding_time_ms": valid[-1]["fundingTime"] if valid else None,
                }
            except DataQualityError as exc:
                item["funding_recent"] = {"status": "VALIDATION_ERROR", "error": str(exc)}

        funding_target = fetch_and_save(
            client, "funding_history",
            {"instId": inst_id, "after": str(end_ms + 1),
             "limit": str(FUNDING_PAGE_SIZE)},
            f"{inst_id.lower()}_funding_target",
        )
        if funding_target["error"]:
            item["funding_target_window"] = {
                "status": "REQUEST_ERROR", "error": funding_target["error"]
            }
        else:
            try:
                raw = validate_envelope(funding_target["response"])
                valid = validate_funding_history(raw, start_ms, end_ms, inst_id)
                item["funding_target_window"] = {
                    "status": "OK" if valid else "NO_ROWS_RETURNED",
                    "rows_in_target_window": len(valid),
                    "first_funding_time_ms": valid[0]["fundingTime"] if valid else None,
                    "last_funding_time_ms": valid[-1]["fundingTime"] if valid else None,
                    "note": "No rows does not prove historical funding never existed; endpoint retention applies.",
                }
            except DataQualityError as exc:
                item["funding_target_window"] = {"status": "VALIDATION_ERROR", "error": str(exc)}

        summary["symbols"][inst_id] = item

    summary["finished_at_utc"] = utc_now()
    summary["historical_position_tiers"] = {
        "status": "NOT_AVAILABLE_FROM_DOCUMENTED_PUBLIC_ENDPOINTS",
        "note": "No private account endpoint is queried."
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
