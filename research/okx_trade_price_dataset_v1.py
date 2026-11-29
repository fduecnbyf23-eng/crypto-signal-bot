"""Import validated 4H OKX trade-price candles from a probe artifact ZIP/folder.

Deterministic offline adapter. It performs no network requests and never
substitutes mark-price candles for trade-price OHLC.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import zipfile
from datetime import datetime, timezone
from pathlib import Path


SYMBOLS = ("BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
           "BNB-USDT-SWAP", "XRP-USDT-SWAP")
START_MS = int(datetime(2025, 8, 25, tzinfo=timezone.utc).timestamp() * 1000)
END_MS = int(datetime(2025, 11, 24, tzinfo=timezone.utc).timestamp() * 1000)
INTERVAL_MS = 4 * 60 * 60 * 1000
EXPECTED_PER_SYMBOL = (END_MS - START_MS) // INTERVAL_MS
ENDPOINT = "/api/v5/market/history-candles"


class DataQualityError(ValueError):
    """Raised when source data cannot safely support deterministic research."""


def _canonical_sha(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _read_artifact(source: Path, destination: Path) -> Path:
    if source.is_dir():
        return source
    if not source.is_file() or source.suffix.lower() != ".zip":
        raise DataQualityError("input must be a trade-price probe ZIP or extracted directory")
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(source) as archive:
        for member in archive.infolist():
            target = (destination / member.filename).resolve()
            if destination.resolve() not in target.parents and target != destination.resolve():
                raise DataQualityError("unsafe path in artifact ZIP")
        archive.extractall(destination)
    return destination


def _parse_candle(row: object) -> tuple[int, dict]:
    if not isinstance(row, (list, tuple)) or len(row) != 9:
        raise DataQualityError("trade-price candle must contain exactly 9 fields")
    try:
        ts = int(str(row[0]))
    except (TypeError, ValueError):
        raise DataQualityError("invalid candle timestamp") from None
    if ts <= 0:
        raise DataQualityError("non-positive candle timestamp")
    parsed = {}
    for key, index in (("open", 1), ("high", 2), ("low", 3), ("close", 4)):
        try:
            number = float(str(row[index]))
        except (TypeError, ValueError):
            raise DataQualityError(f"invalid {key} at {ts}") from None
        if not math.isfinite(number) or number <= 0:
            raise DataQualityError(f"non-finite or non-positive {key} at {ts}")
        parsed[key] = str(row[index])
    for key, index in (("vol", 5), ("vol_ccy", 6), ("vol_ccy_quote", 7)):
        try:
            number = float(str(row[index]))
        except (TypeError, ValueError):
            raise DataQualityError(f"invalid {key} at {ts}") from None
        if not math.isfinite(number) or number < 0:
            raise DataQualityError(f"invalid {key} at {ts}")
        parsed[key] = str(row[index])
    if float(parsed["high"]) < max(float(parsed["open"]), float(parsed["close"]),
                                    float(parsed["low"])):
        raise DataQualityError(f"invalid high at {ts}")
    if float(parsed["low"]) > min(float(parsed["open"]), float(parsed["close"]),
                                   float(parsed["high"])):
        raise DataQualityError(f"invalid low at {ts}")
    if str(row[8]) != "1":
        raise DataQualityError(f"unconfirmed candle at {ts}")
    return ts, parsed


def import_probe_artifact(source: Path, output_csv: Path, output_manifest: Path) -> dict:
    root = _read_artifact(source, output_csv.parent / "_extracted_trade_price_probe")
    summary_path = root / "summary.json"
    if not summary_path.is_file():
        raise DataQualityError("summary.json is missing from probe artifact")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    window = summary.get("target_window_utc", {})
    if (window.get("start_inclusive") != "2025-08-25T00:00:00+00:00"
            or window.get("end_exclusive") != "2025-11-24T00:00:00+00:00"):
        raise DataQualityError("probe artifact target window does not match the frozen 2025 period")
    if summary.get("endpoint") != ENDPOINT or summary.get("bar") != "4H":
        raise DataQualityError("probe endpoint or bar does not match the frozen dataset")
    if summary.get("price_basis") != "TRADE_PRICE":
        raise DataQualityError("probe is not explicitly marked as TRADE_PRICE")
    if summary.get("overall_status") != "COMPLETE":
        raise DataQualityError("probe summary does not certify complete overall coverage")

    expected = list(range(START_MS, END_MS, INTERVAL_MS))
    all_rows = []
    per_symbol = {}
    raw_pages_verified = 0
    for symbol in SYMBOLS:
        symbol_summary = summary.get("symbols", {}).get(symbol, {})
        if (symbol_summary.get("status") != "COMPLETE"
                or symbol_summary.get("price_basis") != "TRADE_PRICE"
                or symbol_summary.get("confirmed_rows") != EXPECTED_PER_SYMBOL):
            raise DataQualityError(f"{symbol}: probe summary does not certify complete expected coverage")
        page_dirs = sorted((root / "raw" / symbol.lower()).glob("page_*"))
        if len(page_dirs) != symbol_summary.get("pages_saved"):
            raise DataQualityError(f"{symbol}: raw page count does not match summary")
        seen = {}
        for folder in page_dirs:
            response_path = folder / "response.json"
            manifest_path = folder / "manifest.json"
            if not response_path.is_file() or not manifest_path.is_file():
                raise DataQualityError(f"{folder.name}: response or manifest missing")
            response = json.loads(response_path.read_text(encoding="utf-8"))
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("dataset") != "trade_price_candles":
                raise DataQualityError(f"{folder.name}: wrong dataset in manifest")
            if manifest.get("endpoint") != ENDPOINT:
                raise DataQualityError(f"{folder.name}: wrong endpoint in manifest")
            params = manifest.get("request_params", {})
            if params.get("instId") != symbol or params.get("bar") != "4H":
                raise DataQualityError(f"{folder.name}: symbol or bar mismatch")
            if params.get("limit") != "100" or not params.get("after"):
                raise DataQualityError(f"{folder.name}: pagination parameters mismatch")
            if manifest.get("raw_response_sha256") != _canonical_sha(response):
                raise DataQualityError(f"{folder.name}: raw response SHA-256 mismatch")
            if str(response.get("code")) != "0" or not isinstance(response.get("data"), list):
                raise DataQualityError(f"{folder.name}: invalid OKX response envelope")
            if manifest.get("record_count") != len(response["data"]):
                raise DataQualityError(f"{folder.name}: record count mismatch")
            for raw in response["data"]:
                ts, parsed = _parse_candle(raw)
                if ts in seen:
                    raise DataQualityError(f"{symbol}: duplicate timestamp {ts}")
                seen[ts] = parsed
            raw_pages_verified += 1
        actual = sorted(ts for ts in seen if START_MS <= ts < END_MS)
        if actual != expected:
            raise DataQualityError(f"{symbol}: exact 4H timestamp sequence validation failed")
        for ts in actual:
            candle = seen[ts]
            all_rows.append({
                "symbol": symbol, "timestamp_ms": ts,
                "open": candle["open"], "high": candle["high"],
                "low": candle["low"], "close": candle["close"],
                "vol": candle["vol"], "vol_ccy": candle["vol_ccy"],
                "vol_ccy_quote": candle["vol_ccy_quote"],
                "bar": "4H", "price_basis": "TRADE_PRICE",
            })
        per_symbol[symbol] = len(actual)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = ["symbol", "timestamp_ms", "open", "high", "low", "close",
              "vol", "vol_ccy", "vol_ccy_quote", "bar", "price_basis"]
    with output_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_rows)
    digest = hashlib.sha256(output_csv.read_bytes()).hexdigest()
    result = {
        "schema_version": "okx-trade-price-dataset-v1",
        "source_probe_version": summary.get("probe_version"),
        "window_start_utc": "2025-08-25T00:00:00+00:00",
        "window_end_exclusive_utc": "2025-11-24T00:00:00+00:00",
        "bar": "4H", "price_basis": "TRADE_PRICE",
        "symbols": per_symbol, "total_rows": len(all_rows),
        "raw_pages_verified": raw_pages_verified,
        "csv_sha256": digest,
        "limitations": [
            "OHLC trade-price candles are market aggregates, not guaranteed executable fills.",
            "Spread, order-book depth, slippage, and intrabar execution order are not supplied.",
            "Funding history and historical maintenance-margin tiers are separate datasets.",
        ],
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    output_manifest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                               encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True,
                        help="OKX trade-price probe artifact ZIP or extracted directory")
    parser.add_argument("--output-dir", type=Path,
                        default=Path("research/data/okx_trade_price_4h_2025"))
    args = parser.parse_args()
    result = import_probe_artifact(
        args.input, args.output_dir / "trade_price_4h.csv",
        args.output_dir / "manifest.json",
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
