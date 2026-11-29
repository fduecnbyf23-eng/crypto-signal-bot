#!/usr/bin/env python3
"""Fail-closed audit that Mark Price candles align exactly with Trade Price candles."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

SYMBOLS = ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP", "BNB-USDT-SWAP", "XRP-USDT-SWAP"]
BARS = {"1H": 3_600_000, "4H": 14_400_000}

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", default="chart-pattern-data")
    args = parser.parse_args()
    root = Path(args.directory)
    report_path = root / "audit_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    errors = []
    checks = []
    for symbol in SYMBOLS:
        stem = symbol.replace("-", "_")
        for bar, step in BARS.items():
            trade_name = f"{stem}_{bar}.json"
            mark_name = f"{stem}_{bar}_mark.json"
            trade = json.loads((root / trade_name).read_text(encoding="utf-8"))
            mark = json.loads((root / mark_name).read_text(encoding="utf-8"))
            trade_ts = [int(x[0]) for x in trade]
            mark_ts = [int(x[0]) for x in mark]
            local = []
            if mark_ts != sorted(set(mark_ts)):
                local.append("Mark Price timestamps are not strictly increasing and unique")
            gaps = [(mark_ts[i-1], mark_ts[i]) for i in range(1, len(mark_ts)) if mark_ts[i] - mark_ts[i-1] != step]
            if gaps:
                local.append(f"Mark Price has {len(gaps)} candle gaps; first={gaps[0]}")
            if mark_ts != trade_ts:
                missing = sorted(set(trade_ts) - set(mark_ts))
                extra = sorted(set(mark_ts) - set(trade_ts))
                local.append(f"Mark/Trade timestamps do not align exactly (missing_mark={len(missing)}, extra_mark={len(extra)})")
            if any(len(x) < 6 or x[5] != "1" for x in mark):
                local.append("Mark Price archive contains an incomplete or malformed candle")
            item = {"file": mark_name, "count": len(mark), "trade_count": len(trade), "gap_count": len(gaps), "errors": local}
            checks.append(item)
            errors.extend(f"{mark_name}: {e}" for e in local)
    report["mark_price_checks"] = checks
    report["errors"].extend(errors)
    report["passed"] = not report["errors"]
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"mark_price_checks": len(checks), "errors": errors, "passed": report["passed"]}, indent=2))
    if errors:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
