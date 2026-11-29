"""Load and align verified OKX trade-price and mark-price 4H CSV datasets."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from datetime import datetime
from pathlib import Path

from research.portfolio_simulator_v2 import Candle, MarkPriceCandle

EXPECTED_SYMBOLS = (
    "BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
    "BNB-USDT-SWAP", "XRP-USDT-SWAP",
)
EXPECTED_BAR = "4H"
EXPECTED_START = "2025-08-25T00:00:00+00:00"
EXPECTED_END = "2025-11-24T00:00:00+00:00"
INTERVAL_MS = 14_400_000


class DualPriceDatasetError(ValueError):
    """Raised when two independently verified price bases cannot be safely aligned."""


def _load_manifest(path: Path, expected_basis: str, expected_schema: str) -> dict:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DualPriceDatasetError(f"cannot read {expected_basis} manifest: {exc}") from exc
    if manifest.get("schema_version") != expected_schema:
        raise DualPriceDatasetError(f"unexpected {expected_basis} manifest schema")
    if manifest.get("price_basis") != expected_basis:
        raise DualPriceDatasetError(f"manifest price_basis must be {expected_basis}")
    if manifest.get("bar") != EXPECTED_BAR:
        raise DualPriceDatasetError(f"{expected_basis} manifest bar must be 4H")
    if (manifest.get("window_start_utc") != EXPECTED_START
            or manifest.get("window_end_exclusive_utc") != EXPECTED_END):
        raise DualPriceDatasetError(f"{expected_basis} manifest window mismatch")
    if set(manifest.get("symbols", {})) != set(EXPECTED_SYMBOLS):
        raise DualPriceDatasetError(f"{expected_basis} manifest symbol set mismatch")
    return manifest


def _read_rows(path: Path, manifest: dict, basis: str) -> dict[tuple[str, int], dict]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise DualPriceDatasetError(f"cannot read {basis} CSV: {exc}") from exc
    digest = hashlib.sha256(raw).hexdigest()
    if digest != manifest.get("csv_sha256"):
        raise DualPriceDatasetError(f"{basis} CSV SHA-256 mismatch")
    expected_rows = sum(int(v) for v in manifest["symbols"].values())
    if manifest.get("total_rows") != expected_rows:
        raise DualPriceDatasetError(f"{basis} manifest row total mismatch")

    rows: dict[tuple[str, int], dict] = {}
    counts = {symbol: 0 for symbol in EXPECTED_SYMBOLS}
    try:
        text = raw.decode("utf-8-sig")
        reader = csv.DictReader(text.splitlines())
        required = {"symbol", "timestamp_ms", "open", "high", "low", "close",
                    "bar", "price_basis"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise DualPriceDatasetError(f"{basis} CSV is missing required columns")
        for row in reader:
            symbol = row["symbol"]
            if symbol not in counts:
                raise DualPriceDatasetError(f"{basis} CSV contains unexpected symbol {symbol}")
            if row["bar"] != EXPECTED_BAR or row["price_basis"] != basis:
                raise DualPriceDatasetError(f"{basis} CSV row has incorrect bar or price basis")
            try:
                timestamp = int(row["timestamp_ms"])
                prices = {key: float(row[key]) for key in ("open", "high", "low", "close")}
            except (TypeError, ValueError):
                raise DualPriceDatasetError(f"{basis} CSV contains invalid timestamp or OHLC") from None
            if timestamp <= 0 or any(not math.isfinite(v) or v <= 0 for v in prices.values()):
                raise DualPriceDatasetError(f"{basis} CSV contains non-positive or non-finite OHLC")
            if prices["high"] < max(prices["open"], prices["close"], prices["low"]):
                raise DualPriceDatasetError(f"{basis} CSV contains invalid high")
            if prices["low"] > min(prices["open"], prices["close"], prices["high"]):
                raise DualPriceDatasetError(f"{basis} CSV contains invalid low")
            key = (symbol, timestamp)
            if key in rows:
                raise DualPriceDatasetError(f"{basis} CSV contains duplicate candle key {key}")
            rows[key] = prices
            counts[symbol] += 1
    except UnicodeDecodeError as exc:
        raise DualPriceDatasetError(f"{basis} CSV is not valid UTF-8") from exc

    for symbol in EXPECTED_SYMBOLS:
        if counts[symbol] != int(manifest["symbols"][symbol]):
            raise DualPriceDatasetError(f"{basis} row count mismatch for {symbol}")
        stamps = sorted(ts for sym, ts in rows if sym == symbol)
        if len(stamps) != 546 or stamps != list(range(
                1756080000000, 1763942400000, INTERVAL_MS)):
            raise DualPriceDatasetError(f"{basis} timestamp coverage mismatch for {symbol}")
    if len(rows) != expected_rows:
        raise DualPriceDatasetError(f"{basis} total CSV row count mismatch")
    return rows


def load_dual_price_datasets(
    trade_csv: Path,
    trade_manifest_path: Path,
    mark_csv: Path,
    mark_manifest_path: Path,
) -> tuple[list[Candle], list[MarkPriceCandle], dict]:
    """Return exact-aligned trade and mark candle lists plus a validation summary."""
    trade_manifest = _load_manifest(
        trade_manifest_path, "TRADE_PRICE", "okx-trade-price-dataset-v1"
    )
    mark_manifest = _load_manifest(
        mark_manifest_path, "MARK_PRICE", "okx-mark-price-dataset-v1"
    )
    for field in ("window_start_utc", "window_end_exclusive_utc", "bar", "symbols", "total_rows"):
        if trade_manifest.get(field) != mark_manifest.get(field):
            raise DualPriceDatasetError(f"trade/mark manifest mismatch: {field}")

    trade_rows = _read_rows(trade_csv, trade_manifest, "TRADE_PRICE")
    mark_rows = _read_rows(mark_csv, mark_manifest, "MARK_PRICE")
    if set(trade_rows) != set(mark_rows):
        raise DualPriceDatasetError("trade and mark candle keys do not match exactly")

    ordered_keys = sorted(trade_rows, key=lambda item: (item[1], item[0]))
    trade_candles = [
        Candle(symbol, timestamp, **trade_rows[(symbol, timestamp)])
        for symbol, timestamp in ordered_keys
    ]
    mark_candles = [
        MarkPriceCandle(symbol, timestamp, **mark_rows[(symbol, timestamp)])
        for symbol, timestamp in ordered_keys
    ]
    summary = {
        "window_start_utc": EXPECTED_START,
        "window_end_exclusive_utc": EXPECTED_END,
        "bar": EXPECTED_BAR,
        "price_basis": ["TRADE_PRICE", "MARK_PRICE"],
        "symbols": {symbol: 546 for symbol in EXPECTED_SYMBOLS},
        "trade_rows": len(trade_candles),
        "mark_rows": len(mark_candles),
        "aligned_keys": len(ordered_keys),
        "trade_csv_sha256": trade_manifest["csv_sha256"],
        "mark_csv_sha256": mark_manifest["csv_sha256"],
    }
    return trade_candles, mark_candles, summary
