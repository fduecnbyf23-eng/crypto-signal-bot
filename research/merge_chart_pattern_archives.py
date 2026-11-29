#!/usr/bin/env python3
"""Merge a verified 85-day OKX extension into the verified multi-year archive.

All overlapping Trade/Mark candles and funding records must match exactly
(numeric funding rates within 1e-12). Only new timestamps are appended.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path


def timestamp(row: list | dict) -> int:
    return int(row["fundingTime"] if isinstance(row, dict) else row[0])


def merge_rows(base_rows: list, extension_rows: list, *, funding: bool = False) -> list:
    base_by_ts = {timestamp(row): row for row in base_rows}
    ext_by_ts = {timestamp(row): row for row in extension_rows}
    for ts in set(base_by_ts).intersection(ext_by_ts):
        a, b = base_by_ts[ts], ext_by_ts[ts]
        if funding:
            if abs(float(a["fundingRate"]) - float(b["fundingRate"])) > 1e-12:
                raise ValueError(f"Funding-rate mismatch at {ts}: {a} != {b}")
        elif a != b:
            raise ValueError(f"Candle mismatch at {ts}: {a} != {b}")
    merged = dict(base_by_ts)
    for ts, row in ext_by_ts.items():
        if ts > max(base_by_ts):
            merged[ts] = row
    return [merged[ts] for ts in sorted(merged)]


def merge_archives(base_dir: Path, extension_dir: Path) -> dict:
    base_manifest_path = base_dir / "manifest.json"
    ext_manifest_path = extension_dir / "manifest.json"
    base_manifest = json.loads(base_manifest_path.read_text(encoding="utf-8"))
    ext_manifest = json.loads(ext_manifest_path.read_text(encoding="utf-8"))
    if base_manifest.get("symbols") != ext_manifest.get("symbols"):
        raise ValueError("Symbol universes differ between archives")
    if base_manifest.get("timeframes") != ext_manifest.get("timeframes"):
        raise ValueError("Timeframe universes differ between archives")

    appended = {}
    for filename in sorted(base_manifest["files"]):
        base_path, ext_path = base_dir / filename, extension_dir / filename
        if not base_path.is_file() or not ext_path.is_file():
            raise FileNotFoundError(f"Missing archive member: {filename}")
        base_rows = json.loads(base_path.read_text(encoding="utf-8"))
        ext_rows = json.loads(ext_path.read_text(encoding="utf-8"))
        is_funding = filename.endswith("_funding.json")
        merged = merge_rows(base_rows, ext_rows, funding=is_funding)
        if not merged:
            raise ValueError(f"Empty merged archive member: {filename}")
        base_path.write_text(json.dumps(merged, separators=(",", ":")), encoding="utf-8")
        entry = base_manifest["files"][filename]
        entry["count"] = len(merged)
        if is_funding:
            entry["first_ts"] = timestamp(merged[0])
            entry["last_ts"] = timestamp(merged[-1])
        else:
            entry["first_ts"] = int(merged[0][0])
            entry["last_ts"] = int(merged[-1][0])
        appended[filename] = len(merged) - len(base_rows)

    hourly_ends = [
        int(info["last_ts"])
        for name, info in base_manifest["files"].items()
        if name.endswith("_1H.json")
    ]
    if len(set(hourly_ends)) != 1:
        raise ValueError(f"1H symbols do not end at one timestamp: {hourly_ends}")
    end_ms = hourly_ends[0]
    start_ms = int(base_manifest["start_ms"])
    base_manifest["end_ms"] = end_ms
    base_manifest["end_utc"] = datetime.fromtimestamp(end_ms / 1000, timezone.utc).isoformat()
    base_manifest["days_requested"] = math.ceil((end_ms - start_ms + 1) / 86_400_000)
    base_manifest["generated_at_utc"] = datetime.now(timezone.utc).isoformat()
    base_manifest["extension"] = {
        "source": "verified OKX public REST 85-day archive",
        "workflow_run_id": 46248844994,
        "archive_name": "chart-pattern-okx-replay-85-days",
        "overlap_policy": "all overlapping candles and funding rates checked; mismatches fail",
        "appended_rows_by_file": appended,
        "end_utc": base_manifest["end_utc"],
    }
    base_manifest_path.write_text(
        json.dumps(base_manifest, indent=2), encoding="utf-8"
    )
    audit_path = base_dir / "audit_report.json"
    if audit_path.exists():
        audit_path.unlink()
    return {
        "start_utc": base_manifest.get("start_utc"),
        "end_utc": base_manifest["end_utc"],
        "days": base_manifest["days_requested"],
        "appended_rows": sum(appended.values()),
        "appended_by_file": appended,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--extension", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(merge_archives(args.base, args.extension), indent=2))


if __name__ == "__main__":
    main()
