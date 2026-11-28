"""Import validated 4H OKX mark-price candles from a probe artifact ZIP/folder.

This is a deterministic offline adapter: it performs no network requests and
never substitutes trade-price candles, predicted funding, or synthetic bars.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from research.okx_public_data_v1 import (
    DataQualityError, parse_mark_price_candles, validate_envelope,
)

SYMBOLS = ("BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
           "BNB-USDT-SWAP", "XRP-USDT-SWAP")
START_MS = int(datetime(2025, 8, 25, tzinfo=timezone.utc).timestamp() * 1000)
END_MS = int(datetime(2025, 11, 24, tzinfo=timezone.utc).timestamp() * 1000)
INTERVAL_MS = 4 * 60 * 60 * 1000
EXPECTED_PER_SYMBOL = (END_MS - START_MS) // INTERVAL_MS


def _canonical_sha(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _read_artifact(source: Path, destination: Path) -> Path:
    if source.is_dir():
        return source
    if not source.is_file() or source.suffix.lower() != ".zip":
        raise DataQualityError("input must be a probe artifact ZIP or extracted directory")
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(source) as archive:
        for member in archive.infolist():
            target = (destination / member.filename).resolve()
            if destination.resolve() not in target.parents and target != destination.resolve():
                raise DataQualityError("unsafe path in artifact ZIP")
        archive.extractall(destination)
    return destination


def import_probe_artifact(source: Path, output_csv: Path, output_manifest: Path) -> dict:
    root = _read_artifact(source, output_csv.parent / "_extracted_probe")
    summary_path = root / "summary.json"
    if not summary_path.is_file():
        raise DataQualityError("summary.json is missing from probe artifact")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    window = summary.get("target_window_utc", {})
    if window.get("start_inclusive") != "2025-08-25T00:00:00+00:00" or window.get("end_exclusive") != "2025-11-24T00:00:00+00:00":
        raise DataQualityError("probe artifact target window does not match the frozen 2025 period")

    all_rows = []
    per_symbol = {}
    raw_pages_verified = 0
    for symbol in SYMBOLS:
        symbol_summary = summary.get("symbols", {}).get(symbol, {})
        coverage = symbol_summary.get("mark_price_target_window", {})
        if coverage.get("status") != "COMPLETE" or coverage.get("confirmed_rows") != EXPECTED_PER_SYMBOL:
            raise DataQualityError(f"{symbol}: probe summary does not certify complete expected coverage")
        page_dirs = sorted((root / "raw").glob(f"{symbol.lower()}_mark_target_page_*"))
        if not page_dirs:
            raise DataQualityError(f"{symbol}: no raw target-window page snapshots found")
        raw = []
        for folder in page_dirs:
            response_path, manifest_path = folder / "response.json", folder / "manifest.json"
            if not response_path.is_file() or not manifest_path.is_file():
                raise DataQualityError(f"{folder.name}: response or manifest missing")
            response = json.loads(response_path.read_text(encoding="utf-8"))
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("dataset") != "mark_price_candles":
                raise DataQualityError(f"{folder.name}: wrong dataset in manifest")
            params = manifest.get("request_params", {})
            if params.get("instId") != symbol or params.get("bar") != "4H":
                raise DataQualityError(f"{folder.name}: symbol or bar mismatch")
            if manifest.get("raw_response_sha256") != _canonical_sha(response):
                raise DataQualityError(f"{folder.name}: raw response SHA-256 mismatch")
            rows = validate_envelope(response)
            raw.extend(rows)
            raw_pages_verified += 1
        parsed, gaps = parse_mark_price_candles(raw, START_MS, END_MS, INTERVAL_MS)
        expected = list(range(START_MS, END_MS, INTERVAL_MS))
        actual = [row["timestamp_ms"] for row in parsed]
        if gaps or actual != expected:
            raise DataQualityError(f"{symbol}: exact 4H timestamp sequence validation failed")
        if len(parsed) != EXPECTED_PER_SYMBOL:
            raise DataQualityError(f"{symbol}: unexpected candle count")
        for candle in parsed:
            all_rows.append({
                "symbol": symbol, "timestamp_ms": candle["timestamp_ms"],
                "open": candle["open"], "high": candle["high"],
                "low": candle["low"], "close": candle["close"],
                "bar": "4H", "price_basis": "MARK_PRICE",
            })
        per_symbol[symbol] = len(parsed)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = ["symbol", "timestamp_ms", "open", "high", "low", "close", "bar", "price_basis"]
    with output_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_rows)
    digest = hashlib.sha256(output_csv.read_bytes()).hexdigest()
    result = {
        "schema_version": "okx-mark-price-dataset-v1",
        "source_probe_version": summary.get("probe_version"),
        "window_start_utc": "2025-08-25T00:00:00+00:00",
        "window_end_exclusive_utc": "2025-11-24T00:00:00+00:00",
        "bar": "4H", "price_basis": "MARK_PRICE",
        "symbols": per_symbol, "total_rows": len(all_rows),
        "raw_pages_verified": raw_pages_verified,
        "csv_sha256": digest,
        "limitations": [
            "Funding history for this old window is unavailable from the public endpoint retention window.",
            "Historical maintenance-margin tiers and point-in-time contract metadata are not supplied.",
            "This dataset alone does not enable exchange-accurate liquidation simulation.",
        ],
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    output_manifest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                               encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True,
                        help="OKX probe artifact ZIP or extracted artifact directory")
    parser.add_argument("--output-dir", type=Path, default=Path("research/data/okx_mark_price_4h_2025"))
    args = parser.parse_args()
    result = import_probe_artifact(
        args.input, args.output_dir / "mark_price_4h.csv",
        args.output_dir / "manifest.json",
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
