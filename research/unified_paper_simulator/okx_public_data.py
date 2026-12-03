"""Public, read-only OKX market-data provider for unified PAPER research.

No API keys, private endpoints, order placement, or Telegram integration.
All timestamps are UTC milliseconds. Only confirmed candles are returned.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from typing import Callable, Any

BASE_URL = "https://www.okx.com"
USER_AGENT = "UnifiedPaperSimulator/1.0 (public market data only)"
MAX_PAGE = 100
MAX_LATEST_CANDLES = 300


class OKXPublicDataError(RuntimeError):
    pass


def _request_json(path: str, params: dict[str, Any], opener: Callable = urllib.request.urlopen,
                  timeout: int = 20, retries: int = 3) -> dict:
    query = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    url = BASE_URL + path + ("?" + query if query else "")
    last_error = None
    for attempt in range(retries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with opener(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if payload.get("code") != "0":
                raise OKXPublicDataError(f"OKX {path} returned code={payload.get('code')}: {payload.get('msg')}")
            return payload
        except Exception as exc:
            last_error = exc
            if attempt + 1 < retries:
                time.sleep(0.25 * (attempt + 1))
    raise OKXPublicDataError(f"Public OKX request failed: {path}") from last_error


def _normalize_candle(row: list, instrument: str, bar: str, price_type: str) -> dict:
    # Trade candles include OHLCV + confirm (9 fields). OKX mark-price
    # candles are OHLC + confirm (6 fields) and have no volume series.
    minimum = 9 if price_type == "trade" else 6
    if len(row) < minimum:
        raise OKXPublicDataError("Malformed OKX candle row")
    try:
        ts = int(row[0])
        op, hi, lo, cl = map(float, row[1:5])
        if price_type == "trade":
            volume, volume_currency, volume_quote = map(float, row[5:8])
            confirmed = str(row[8]) == "1"
        else:
            volume = volume_currency = volume_quote = 0.0
            confirmed = str(row[5]) == "1"
    except (TypeError, ValueError, IndexError) as exc:
        raise OKXPublicDataError("Non-numeric OKX candle data") from exc
    values = (op, hi, lo, cl, volume, volume_currency, volume_quote)
    if ts < 0 or any(x <= 0 for x in (op, hi, lo, cl)) or not all(__import__("math").isfinite(x) for x in values):
        raise OKXPublicDataError("Invalid OHLCV values")
    if hi < max(op, lo, cl) or lo > min(op, hi, cl):
        raise OKXPublicDataError("Invalid OHLC candle range")
    return {
        "ts": ts, "timestamp_ms": ts, "open": op, "high": hi, "low": lo,
        "close": cl, "volume": volume, "volume_currency": volume_currency,
        "volume_quote": volume_quote, "confirm": confirmed,
        "instrument": instrument, "timeframe": bar, "price_type": price_type,
    }


def fetch_candles(instrument: str, bar: str, start_ms: int, end_ms: int, *,
                  price_type: str = "trade", opener: Callable = urllib.request.urlopen,
                  page_limit: int = MAX_PAGE) -> list[dict]:
    """Fetch a complete [start_ms,end_ms) candle range, paginating backwards."""
    if not instrument or not bar or start_ms < 0 or end_ms <= start_ms:
        raise ValueError("Invalid instrument, timeframe, or UTC range")
    if price_type not in ("trade", "mark"):
        raise ValueError("price_type must be 'trade' or 'mark'")
    if not 1 <= page_limit <= MAX_PAGE:
        raise ValueError("page_limit must be between 1 and 100")
    path = ("/api/v5/market/history-candles" if price_type == "trade"
            else "/api/v5/market/history-mark-price-candles")
    cursor = end_ms
    rows: dict[int, dict] = {}
    for _ in range(10000):
        payload = _request_json(path, {
            "instId": instrument, "bar": bar, "after": cursor, "limit": page_limit
        }, opener=opener)
        batch = payload.get("data") or []
        if not batch:
            break
        oldest = None
        for raw in batch:
            item = _normalize_candle(raw, instrument, bar, price_type)
            ts = item["ts"]
            oldest = ts if oldest is None else min(oldest, ts)
            if start_ms <= ts < end_ms and item["confirm"]:
                rows[ts] = item
        if oldest is None or oldest >= cursor or oldest <= start_ms:
            break
        cursor = oldest
    else:
        raise OKXPublicDataError("Candle pagination exceeded safety limit")
    result = [rows[k] for k in sorted(rows)]
    if not result:
        raise OKXPublicDataError(f"No confirmed candles for {instrument} {bar} in requested range")
    interval = _bar_ms(bar)
    for left, right in zip(result, result[1:]):
        if right["ts"] - left["ts"] != interval:
            raise OKXPublicDataError(
                f"Candle gap for {instrument} {bar}: {left['ts']} -> {right['ts']}"
            )
    if result[0]["ts"] > start_ms + interval or result[-1]["ts"] + interval < end_ms:
        raise OKXPublicDataError(f"Incomplete candle coverage for {instrument} {bar}")
    return result


def _bar_ms(bar: str) -> int:
    if bar == "1Dutc":
        return 86_400_000
    units = {"m": 60_000, "H": 3_600_000, "D": 86_400_000, "W": 604_800_000}
    try:
        if bar.endswith("m"):
            return int(bar[:-1]) * units["m"]
        if bar.endswith("H"):
            return int(bar[:-1]) * units["H"]
        if bar.endswith("D"):
            return int(bar[:-1]) * units["D"]
        if bar.endswith("W"):
            return int(bar[:-1]) * units["W"]
    except (TypeError, ValueError):
        pass
    raise ValueError(f"Unsupported OKX candle timeframe: {bar}")


def fetch_funding(instrument: str, start_ms: int, end_ms: int, *,
                  opener: Callable = urllib.request.urlopen, page_limit: int = MAX_PAGE) -> list[dict]:
    """Fetch historical SWAP funding records; missing/empty coverage is not fabricated."""
    if not instrument or start_ms < 0 or end_ms <= start_ms:
        raise ValueError("Invalid instrument or funding range")
    cursor = end_ms
    rows: dict[int, dict] = {}
    for _ in range(10000):
        payload = _request_json("/api/v5/public/funding-rate-history", {
            "instId": instrument, "after": cursor, "limit": page_limit
        }, opener=opener)
        batch = payload.get("data") or []
        if not batch:
            break
        oldest = None
        for raw in batch:
            try:
                ts = int(raw["fundingTime"])
                rate = float(raw["realizedRate"])
            except (KeyError, TypeError, ValueError) as exc:
                raise OKXPublicDataError("Malformed funding record") from exc
            if not __import__("math").isfinite(rate):
                raise OKXPublicDataError("Non-finite funding rate")
            oldest = ts if oldest is None else min(oldest, ts)
            if start_ms < ts <= end_ms:
                rows[ts] = {"ts": ts, "funding_time_ms": ts, "rate": rate, "instrument": instrument}
        if oldest is None or oldest >= cursor or oldest <= start_ms:
            break
        cursor = oldest
    else:
        raise OKXPublicDataError("Funding pagination exceeded safety limit")
    return [rows[k] for k in sorted(rows)]


def fetch_ticker(instrument: str, *, price_type: str = "trade",
                 opener: Callable = urllib.request.urlopen) -> dict:
    """Fetch one current public trade ticker or SWAP mark-price quote."""
    if not instrument:
        raise ValueError("instrument is required")
    if price_type == "trade":
        payload = _request_json("/api/v5/market/ticker", {"instId": instrument}, opener=opener)
        rows = payload.get("data") or []
        if not rows:
            raise OKXPublicDataError("Empty ticker response")
        row = rows[0]
        price, ts = float(row["last"]), int(row["ts"])
    elif price_type == "mark":
        if not instrument.endswith("-SWAP"):
            raise ValueError("mark ticker is only available for SWAP instruments")
        payload = _request_json("/api/v5/public/mark-price", {
            "instType": "SWAP", "instId": instrument
        }, opener=opener)
        rows = payload.get("data") or []
        if not rows:
            raise OKXPublicDataError("Empty mark-price response")
        row = rows[0]
        price, ts = float(row["markPx"]), int(row["ts"])
    else:
        raise ValueError("price_type must be trade or mark")
    if price <= 0 or ts <= 0 or not __import__("math").isfinite(price):
        raise OKXPublicDataError("Invalid public ticker quote")
    return {"instrument": instrument, "price": price, "ts": ts, "price_type": price_type}


def fetch_latest_confirmed_candles(instrument: str, bar: str, *,
                                   price_type: str = "trade", limit: int = 100,
                                   opener: Callable = urllib.request.urlopen) -> list[dict]:
    """Fetch the latest confirmed candles from OKX's current-candles endpoint.

    The current, still-forming candle is discarded. Returned candles are oldest
    first so callers can process them incrementally using a persisted cursor.
    """
    if not instrument:
        raise ValueError("instrument is required")
    if price_type not in ("trade", "mark"):
        raise ValueError("price_type must be 'trade' or 'mark'")
    if not 1 <= limit <= MAX_LATEST_CANDLES:
        raise ValueError("limit must be between 1 and 300")
    if price_type == "mark":
        # OKX exposes mark-price candle history separately; do not silently
        # substitute trade-price candles for a mark-price strategy.
        raise ValueError("latest mark-price candles are not supported by this endpoint")
    payload = _request_json("/api/v5/market/candles", {
        "instId": instrument, "bar": bar, "limit": limit
    }, opener=opener)
    raw_rows = payload.get("data") or []
    rows = []
    for raw in raw_rows:
        item = _normalize_candle(raw, instrument, bar, "trade")
        if item["confirm"]:
            rows.append(item)
    rows.sort(key=lambda x: x["ts"])
    # Duplicate timestamps are a provider/data-integrity failure, not a reason
    # to silently choose one row.
    timestamps = [x["ts"] for x in rows]
    if len(timestamps) != len(set(timestamps)):
        raise OKXPublicDataError("Duplicate timestamps in latest candle response")
    interval = _bar_ms(bar)
    for left, right in zip(rows, rows[1:]):
        if right["ts"] - left["ts"] != interval:
            raise OKXPublicDataError(
                f"Candle gap in latest response for {instrument} {bar}: "
                f"{left['ts']} -> {right['ts']}"
            )
    return rows
