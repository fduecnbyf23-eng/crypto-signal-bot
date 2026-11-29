"""Offline verifier/importer for the frozen all_filters multi-timeframe OKX archive."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

SYMBOLS = ("BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
           "BNB-USDT-SWAP", "XRP-USDT-SWAP")
START = datetime(2025, 8, 11, tzinfo=timezone.utc)
END = datetime(2025, 11, 24, tzinfo=timezone.utc)
BARS = {"15m": 900_000, "1H": 3_600_000, "4H": 14_400_000}
SERIES = {
    "trade_15m": ("TRADE_PRICE", "15m", "trade_price_15m.csv"),
    "trade_1h": ("TRADE_PRICE", "1H", "trade_price_1h.csv"),
    "trade_4h": ("TRADE_PRICE", "4H", "trade_price_4h.csv"),
    "mark_15m": ("MARK_PRICE", "15m", "mark_price_15m.csv"),
}


class DataQualityError(ValueError):
    pass


def canonical_sha(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def validate_envelope(payload: object) -> list:
    if not isinstance(payload, dict) or str(payload.get("code")) != "0":
        raise DataQualityError("raw OKX response envelope is invalid")
    if not isinstance(payload.get("data"), list):
        raise DataQualityError("raw OKX response data is not a list")
    return payload["data"]


def parse_row(row: object, basis: str) -> tuple[int, dict]:
    size = 9 if basis == "TRADE_PRICE" else 6
    if not isinstance(row, (list, tuple)) or len(row) != size:
        raise DataQualityError(f"{basis} raw candle field count mismatch")
    try:
        ts = int(str(row[0]))
        values = {k: float(str(row[i])) for k, i in
                  (("open", 1), ("high", 2), ("low", 3), ("close", 4))}
    except (TypeError, ValueError):
        raise DataQualityError("invalid timestamp or OHLC in raw candle") from None
    if ts <= 0 or str(row[-1]) != "1":
        raise DataQualityError("raw candle timestamp invalid or candle unconfirmed")
    if any(not math.isfinite(v) or v <= 0 for v in values.values()):
        raise DataQualityError("raw candle has non-positive or non-finite OHLC")
    if values["high"] < max(values["open"], values["close"], values["low"]):
        raise DataQualityError("raw candle high is invalid")
    if values["low"] > min(values["open"], values["close"], values["high"]):
        raise DataQualityError("raw candle low is invalid")
    result = {k: str(row[i]) for k, i in
              (("open", 1), ("high", 2), ("low", 3), ("close", 4))}
    if basis == "TRADE_PRICE":
        try:
            volume = float(str(row[5]))
        except (TypeError, ValueError):
            raise DataQualityError("invalid trade volume") from None
        if not math.isfinite(volume) or volume < 0:
            raise DataQualityError("invalid trade volume")
        result["volume"] = str(row[5])
    return ts, result


def import_archive(source: Path, output_dir: Path) -> dict:
    root = source
    summary_path = root / "summary.json"
    if not summary_path.is_file():
        raise DataQualityError("probe summary.json is missing")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    window = summary.get("target_window_utc", {})
    if window.get("start_inclusive") != START.isoformat() or window.get("end_exclusive") != END.isoformat():
        raise DataQualityError("probe window does not match frozen warm-up/test window")
    if summary.get("overall_status") != "COMPLETE":
        raise DataQualityError("probe summary does not certify complete overall coverage")

    output_dir.mkdir(parents=True, exist_ok=True)
    all_manifests = {}
    for key, (basis, bar, filename) in SERIES.items():
        interval = BARS[bar]
        start_ms, end_ms = int(START.timestamp()*1000), int(END.timestamp()*1000)
        expected = list(range(start_ms, end_ms, interval))
        all_rows = []
        symbol_counts = {}
        for symbol in SYMBOLS:
            item = summary.get("symbols", {}).get(symbol, {}).get(f"{basis}_{bar}", {})
            if item.get("status") != "COMPLETE" or item.get("confirmed_rows") != len(expected):
                raise DataQualityError(f"{symbol} {basis} {bar}: incomplete summary coverage")
            raw_dirs = sorted((root / "raw" / symbol.lower() / basis.lower() / bar).glob("page_*"))
            if not raw_dirs:
                raise DataQualityError(f"{symbol} {basis} {bar}: no raw pages")
            parsed_rows = {}
            for folder in raw_dirs:
                response_path, manifest_path = folder / "response.json", folder / "manifest.json"
                if not response_path.is_file() or not manifest_path.is_file():
                    raise DataQualityError(f"{folder}: raw response or manifest missing")
                response = json.loads(response_path.read_text(encoding="utf-8"))
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest.get("schema_version") != "okx-all-filters-probe-v1":
                    raise DataQualityError(f"{folder}: probe schema mismatch")
                if manifest.get("dataset") != basis.lower() or manifest.get("instId") != symbol or manifest.get("bar") != bar:
                    raise DataQualityError(f"{folder}: instrument, basis, or bar mismatch")
                if manifest.get("endpoint") != item.get("endpoint"):
                    raise DataQualityError(f"{folder}: endpoint mismatch")
                if manifest.get("raw_response_sha256") != canonical_sha(response):
                    raise DataQualityError(f"{folder}: raw response SHA-256 mismatch")
                raw_rows = validate_envelope(response)
                if manifest.get("record_count") != len(raw_rows):
                    raise DataQualityError(f"{folder}: raw record count mismatch")
                for raw in raw_rows:
                    ts, values = parse_row(raw, basis)
                    if start_ms <= ts < end_ms:
                        if ts in parsed_rows:
                            raise DataQualityError(f"{symbol} {bar}: duplicate timestamp {ts}")
                        parsed_rows[ts] = values
            actual = sorted(parsed_rows)
            if actual != expected:
                raise DataQualityError(f"{symbol} {basis} {bar}: exact timestamp sequence/gap validation failed")
            for ts in actual:
                row = {
                    "symbol": symbol, "timestamp_ms": ts,
                    **parsed_rows[ts], "bar": bar, "price_basis": basis,
                }
                all_rows.append(row)
            symbol_counts[symbol] = len(actual)

        fields = ["symbol", "timestamp_ms", "open", "high", "low", "close"]
        if basis == "TRADE_PRICE":
            fields.append("volume")
        fields += ["bar", "price_basis"]
        csv_path = output_dir / filename
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(all_rows)
        digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()
        manifest = {
            "schema_version": "okx-all-filters-dataset-v1",
            "price_basis": basis, "bar": bar,
            "window_start_utc": START.isoformat(),
            "window_end_exclusive_utc": END.isoformat(),
            "symbols": symbol_counts, "total_rows": len(all_rows),
            "raw_pages_verified": sum(
                len(list((root / "raw" / s.lower() / basis.lower() / bar).glob("page_*")))
                for s in SYMBOLS
            ),
            "csv_sha256": digest,
            "source_probe_version": summary.get("probe_version"),
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        manifest_path = output_dir / filename.replace(".csv", ".manifest.json")
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+"\n",
                                 encoding="utf-8")
        all_manifests[key] = manifest

    # Cross-timeframe alignment: all series must cover the same requested window,
    # and every 15m timestamp must have the corresponding 1H/4H closed context.
    result = {
        "schema_version": "okx-all-filters-datasets-v1",
        "window_start_utc": START.isoformat(),
        "window_end_exclusive_utc": END.isoformat(),
        "datasets": all_manifests,
        "limitations": [
            "The 2025 historical funding archive is not included; funding costs cannot be reconstructed from this source set.",
            "Historical maintenance-margin tiers and point-in-time contract metadata are not included.",
            "Trade OHLC candles do not prove executable fills; spread, depth, and exact intrabar ordering are unavailable.",
            "Mark Price is available at 15m resolution for valuation, but OHLC candles do not provide event-level liquidation prices.",
        ],
    }
    (output_dir / "manifest.json").write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n",
                                               encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True, help="Extracted probe artifact directory")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(import_archive(args.input, args.output_dir), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
