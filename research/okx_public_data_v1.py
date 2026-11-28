"""Read-only OKX public historical-data ingestion primitives.

No credentials, private endpoints, trading endpoints, or Telegram integration.
All downloaded source responses are preserved verbatim in immutable snapshots.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Mapping, Sequence

BASE_URL = "https://www.okx.com"
ENDPOINTS = {
    "mark_price_candles": "/api/v5/market/history-mark-price-candles",
    "funding_history": "/api/v5/public/funding-rate-history",
    "instruments": "/api/v5/public/instruments",
}
SCHEMA_VERSION = "okx-public-snapshot-v1"
_ALLOWED_BARS = {"1m", "3m", "5m", "15m", "30m", "1H", "2H", "4H",
                 "6H", "12H", "1D", "1W", "1M", "6Hutc", "12Hutc",
                 "1Dutc", "1Wutc", "1Mutc"}


class DataQualityError(ValueError):
    """Raised when source data cannot safely support deterministic research."""


def _positive_int(value: object, field: str) -> int:
    try:
        result = int(str(value))
    except (TypeError, ValueError):
        raise DataQualityError(f"{field} must be an integer timestamp") from None
    if result <= 0:
        raise DataQualityError(f"{field} must be positive")
    return result


def _positive_decimal_string(value: object, field: str) -> str:
    try:
        number = float(str(value))
    except (TypeError, ValueError):
        raise DataQualityError(f"{field} must be numeric") from None
    if not math.isfinite(number) or number <= 0:
        raise DataQualityError(f"{field} must be finite and positive")
    return str(value)


def validate_envelope(payload: object) -> list:
    if not isinstance(payload, dict):
        raise DataQualityError("response must be a JSON object")
    if str(payload.get("code")) != "0":
        raise DataQualityError(
            f"OKX API error code={payload.get('code')!r} msg={payload.get('msg')!r}"
        )
    rows = payload.get("data")
    if not isinstance(rows, list):
        raise DataQualityError("response data must be a list")
    return rows


def parse_mark_price_candles(rows: Sequence[Sequence], start_ms: int,
                             end_ms: int, expected_interval_ms: int | None = None
                             ) -> tuple[list[dict], list[tuple[int, int]]]:
    if start_ms <= 0 or end_ms <= start_ms:
        raise DataQualityError("invalid requested time window")
    parsed = {}
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 6:
            raise DataQualityError("mark-price candle must contain 6 fields")
        ts = _positive_int(row[0], "candle timestamp")
        values = {k: _positive_decimal_string(row[i], k)
                  for k, i in (("open", 1), ("high", 2), ("low", 3), ("close", 4))}
        if str(row[5]) != "1":
            continue
        if ts in parsed:
            raise DataQualityError(f"duplicate mark-price candle timestamp: {ts}")
        if float(values["high"]) < max(float(values["open"]), float(values["close"]),
                                       float(values["low"])):
            raise DataQualityError(f"invalid candle high at {ts}")
        if float(values["low"]) > min(float(values["open"]), float(values["close"]),
                                      float(values["high"])):
            raise DataQualityError(f"invalid candle low at {ts}")
        if start_ms <= ts < end_ms:
            parsed[ts] = {"timestamp_ms": ts, **values, "confirm": "1"}
    ordered = [parsed[k] for k in sorted(parsed)]
    if expected_interval_ms is not None:
        gaps = find_timestamp_gaps(
            [row["timestamp_ms"] for row in ordered], expected_interval_ms
        )
    else:
        gaps = []
    return ordered, gaps


def validate_funding_history(rows: Sequence[Mapping], start_ms: int,
                             end_ms: int, inst_id: str) -> list[dict]:
    if start_ms <= 0 or end_ms <= start_ms:
        raise DataQualityError("invalid requested time window")
    parsed = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise DataQualityError("funding row must be an object")
        if row.get("instId") != inst_id:
            raise DataQualityError("funding row instrument mismatch")
        ts = _positive_int(row.get("fundingTime"), "fundingTime")
        if ts in parsed:
            raise DataQualityError(f"duplicate funding timestamp: {ts}")
        # Historical realizedRate is required; predicted fundingRate is not a substitute.
        rate = row.get("realizedRate")
        if rate is None:
            raise DataQualityError(f"missing realizedRate at {ts}")
        try:
            numeric_rate = float(rate)
        except (TypeError, ValueError):
            raise DataQualityError(f"invalid realizedRate at {ts}") from None
        if not math.isfinite(numeric_rate):
            raise DataQualityError(f"invalid realizedRate at {ts}")
        if start_ms <= ts < end_ms:
            parsed[ts] = {
                "instId": inst_id, "fundingTime": ts,
                "realizedRate": str(rate),
                "formulaType": row.get("formulaType"),
                "method": row.get("method"),
                "instType": row.get("instType"),
            }
    return [parsed[k] for k in sorted(parsed)]


_REQUIRED_CONTRACT_FIELDS = (
    "instId", "instType", "ctType", "ctVal", "ctMult", "ctValCcy",
    "settleCcy", "uly", "instFamily", "listTime", "state", "tickSz", "lotSz",
)


def validate_swap_instrument(row: Mapping) -> dict:
    if not isinstance(row, Mapping) or row.get("instType") != "SWAP":
        raise DataQualityError("instrument metadata must describe a SWAP")
    missing = [key for key in _REQUIRED_CONTRACT_FIELDS
               if key not in row or row[key] is None]
    if missing:
        raise DataQualityError("missing contract metadata fields: " + ", ".join(missing))
    if not row.get("instId") or not row.get("settleCcy"):
        raise DataQualityError("instrument ID and settlement currency are required")
    for key in ("ctVal", "tickSz", "lotSz"):
        _positive_decimal_string(row[key], key)
    if str(row["ctMult"]).strip():
        _positive_decimal_string(row["ctMult"], "ctMult")
    _positive_int(row["listTime"], "listTime")
    return dict(row)


def validate_position_tiers(rows: Sequence[Mapping], inst_id: str) -> list[dict]:
    raise DataQualityError(
        "position tiers are not exposed by the documented public OKX API; "
        "the account/position-tiers endpoint is private and is not a historical "
        "maintenance-tier archive"
    )
    if not rows:
        raise DataQualityError("position tier response is empty")
    parsed = []
    seen = set()
    for row in rows:
        if not isinstance(row, Mapping):
            raise DataQualityError("position tier row must be an object")
        if row.get("instId") not in (None, "", inst_id):
            continue
        tier = str(row.get("tier", ""))
        if not tier or tier in seen:
            raise DataQualityError("missing or duplicate position tier")
        seen.add(tier)
        for key in ("mmr", "imr", "maxLever", "maxSz"):
            if key not in row or row[key] in (None, ""):
                raise DataQualityError(f"missing {key} in position tier {tier}")
        parsed.append(dict(row))
    if not parsed:
        raise DataQualityError("no position tiers matched instrument")
    try:
        return sorted(parsed, key=lambda x: int(x["tier"]))
    except (TypeError, ValueError):
        raise DataQualityError("position tier must be an integer") from None


def find_timestamp_gaps(timestamps: Iterable[int], interval_ms: int) -> list[tuple[int, int]]:
    if interval_ms <= 0:
        raise DataQualityError("interval_ms must be positive")
    ordered = sorted(_positive_int(ts, "timestamp") for ts in timestamps)
    if len(ordered) != len(set(ordered)):
        raise DataQualityError("duplicate timestamps")
    return [(a, b) for a, b in zip(ordered, ordered[1:])
            if b - a != interval_ms]


def paginate_backward(fetch_page: Callable[[str | None], Sequence],
                      timestamp_of: Callable[[object], int],
                      max_pages: int = 100) -> list:
    """Fetch older pages with OKX 'after'; stop only on a short/empty page."""
    if max_pages < 1:
        raise DataQualityError("max_pages must be positive")
    all_rows = []
    cursor = None
    seen_cursors = set()
    for _ in range(max_pages):
        page = list(fetch_page(cursor))
        if not page:
            break
        stamps = [_positive_int(timestamp_of(row), "pagination timestamp") for row in page]
        oldest = min(stamps)
        all_rows.extend(page)
        if len(page) < 100:
            break
        next_cursor = str(oldest)
        if next_cursor in seen_cursors or next_cursor == cursor:
            raise DataQualityError("pagination cursor did not advance")
        seen_cursors.add(next_cursor)
        cursor = next_cursor
    else:
        raise DataQualityError("pagination reached max_pages; dataset may be incomplete")
    unique = {}
    for row in all_rows:
        ts = _positive_int(timestamp_of(row), "pagination timestamp")
        if ts in unique and unique[ts] != row:
            raise DataQualityError(f"conflicting duplicate timestamp across pages: {ts}")
        unique[ts] = row
    return [unique[k] for k in sorted(unique)]


class OkxPublicClient:
    """Small unauthenticated GET client. A requester can be injected in tests."""

    def __init__(self, requester: Callable[[str, Mapping[str, str]], dict] | None = None,
                 timeout_seconds: int = 20):
        self.requester = requester or self._request
        self.timeout_seconds = timeout_seconds

    def _request(self, path: str, params: Mapping[str, str]) -> dict:
        query = urllib.parse.urlencode(params)
        request = urllib.request.Request(
            BASE_URL + path + ("?" + query if query else ""),
            headers={"User-Agent": "CryptoSignalAI-research-data/1.0"},
            method="GET",
        )
        with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
            if response.status != 200:
                raise DataQualityError(f"HTTP status {response.status}")
            raw = response.read()
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise DataQualityError("response is not valid UTF-8 JSON") from None

    def get(self, dataset: str, params: Mapping[str, str]) -> dict:
        if dataset not in ENDPOINTS:
            raise DataQualityError("unsupported public dataset")
        if any("api-key" in str(k).lower() or "secret" in str(k).lower()
               for k in params):
            raise DataQualityError("credentials are not accepted")
        response = self.requester(ENDPOINTS[dataset], dict(params))
        validate_envelope(response)
        return response


def build_manifest(dataset: str, endpoint: str, params: Mapping[str, str],
                   raw_response: Mapping, retrieved_at: str | None = None) -> dict:
    if dataset not in ENDPOINTS or ENDPOINTS[dataset] != endpoint:
        raise DataQualityError("dataset/endpoint mismatch")
    if retrieved_at is None:
        retrieved_at = datetime.now(timezone.utc).isoformat()
    raw_bytes = json.dumps(raw_response, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode("utf-8")
    return {
        "schema_version": SCHEMA_VERSION,
        "dataset": dataset,
        "endpoint": endpoint,
        "request_params": dict(params),
        "retrieved_at_utc": retrieved_at,
        "source_code": str(raw_response.get("code", "")),
        "record_count": len(validate_envelope(dict(raw_response))),
        "raw_response_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "historical_tier_coverage": "NOT_AVAILABLE_FROM_PUBLIC_ENDPOINTS",
    }


def write_immutable_snapshot(root: str | Path, name: str, raw_response: Mapping,
                             manifest: Mapping) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
        raise DataQualityError("snapshot name contains unsafe characters")
    target = Path(root) / name
    if target.exists():
        raise FileExistsError(f"immutable snapshot already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(raw_response, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    meta = json.dumps(manifest, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    # Stage in the same filesystem and publish only after both files are complete.
    staging = Path(tempfile.mkdtemp(prefix=".okx-stage-", dir=str(target.parent)))
    try:
        (staging / "response.json").write_text(raw, encoding="utf-8")
        (staging / "manifest.json").write_text(meta, encoding="utf-8")
        os.replace(staging, target)
    except Exception:
        if staging.exists():
            for child in staging.iterdir():
                child.unlink()
            staging.rmdir()
        raise
    return target


def fetch_historical_pages(client: OkxPublicClient, dataset: str,
                           params: Mapping[str, str], start_ms: int, end_ms: int,
                           timestamp_of: Callable[[object], int],
                           page_size: int, max_pages: int = 100) -> tuple[list, list[dict]]:
    """Fetch a bounded historical window using OKX's backward 'after' cursor.

    Returns normalized raw rows plus every raw API page for archival. The caller
    must still run dataset-specific validation and check expected timestamp gaps.
    """
    if dataset not in ("mark_price_candles", "funding_history"):
        raise DataQualityError("historical pagination is unsupported for this dataset")
    if start_ms <= 0 or end_ms <= start_ms or max_pages < 1:
        raise DataQualityError("invalid historical range or max_pages")
    maximum = 100 if dataset == "mark_price_candles" else 400
    if page_size < 1 or page_size > maximum:
        raise DataQualityError(f"page_size must be between 1 and {maximum}")
    cursor = str(end_ms + 1)
    seen_cursors = set()
    rows_by_ts = {}
    raw_pages = []
    for _ in range(max_pages):
        request_params = dict(params)
        request_params.update({"after": cursor, "limit": str(page_size)})
        response = client.get(dataset, request_params)
        page = validate_envelope(response)
        raw_pages.append(response)
        if not page:
            break
        stamps = [_positive_int(timestamp_of(row), "pagination timestamp") for row in page]
        oldest = min(stamps)
        for row, ts in zip(page, stamps):
            if start_ms <= ts < end_ms:
                if ts in rows_by_ts and rows_by_ts[ts] != row:
                    raise DataQualityError(f"conflicting duplicate timestamp across pages: {ts}")
                rows_by_ts[ts] = row
        if oldest <= start_ms or len(page) < page_size:
            break
        next_cursor = str(oldest)
        if next_cursor in seen_cursors or next_cursor == cursor:
            raise DataQualityError("historical pagination cursor did not advance")
        seen_cursors.add(next_cursor)
        cursor = next_cursor
    else:
        raise DataQualityError("historical pagination reached max_pages; window may be incomplete")
    return [rows_by_ts[k] for k in sorted(rows_by_ts)], raw_pages


def ensure_fresh(latest_timestamp_ms: int, now_ms: int, max_age_ms: int) -> None:
    latest = _positive_int(latest_timestamp_ms, "latest_timestamp_ms")
    now = _positive_int(now_ms, "now_ms")
    if max_age_ms < 0:
        raise DataQualityError("max_age_ms must not be negative")
    if latest > now:
        raise DataQualityError("latest data timestamp is in the future")
    if now - latest > max_age_ms:
        raise DataQualityError("data is stale for the requested freshness limit")


def require_expected_timestamps(actual: Iterable[int],
                                expected: Iterable[int]) -> None:
    actual_values = [_positive_int(x, "actual timestamp") for x in actual]
    expected_values = [_positive_int(x, "expected timestamp") for x in expected]
    if len(actual_values) != len(set(actual_values)):
        raise DataQualityError("duplicate actual timestamps")
    if len(expected_values) != len(set(expected_values)):
        raise DataQualityError("duplicate expected timestamps")
    actual_set = set(actual_values)
    expected_set = set(expected_values)
    if actual_set != expected_set:
        missing = sorted(expected_set - actual_set)
        unexpected = sorted(actual_set - expected_set)
        raise DataQualityError(
            f"timestamp coverage mismatch: missing={missing[:10]}, "
            f"unexpected={unexpected[:10]}"
        )
