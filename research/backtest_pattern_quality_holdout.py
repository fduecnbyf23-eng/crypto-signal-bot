#!/usr/bin/env python3
"""Independent chronological holdout test for paper chart-pattern quality gates.

Downloads public OKX USDT-SWAP candles, uses earlier history as context and
evaluates only the most recent HOLDOUT_DAYS. No credentials or orders are used.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

from research.chart_pattern_detectors import Candle, detect
from research.pattern_quality import evaluate_quality

SYMBOLS = ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
           "BNB-USDT-SWAP", "XRP-USDT-SWAP"]
TIMEFRAMES = ["1H", "4H"]
SELECTED = {"ascending_wedge", "rounding_top", "double_top", "triple_top"}
FEE_AND_SLIPPAGE_PER_SIDE = 0.0007


def fetch_candles(symbol: str, bar: str, start_ms: int, end_ms: int) -> list[Candle]:
    rows: dict[int, list[str]] = {}
    cursor = None
    for _ in range(80):
        params = {"instId": symbol, "bar": bar, "limit": "100"}
        if cursor is not None:
            params["after"] = str(cursor)
        url = "https://www.okx.com/api/v5/market/history-candles?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "CryptoSignalBot-HoldoutResearch/1.0"})
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if payload.get("code") != "0":
            raise RuntimeError(f"OKX API error {symbol} {bar}: {payload}")
        batch = payload.get("data", [])
        if not batch:
            break
        for row in batch:
            ts = int(row[0])
            if start_ms <= ts <= end_ms and row[8] == "1":
                rows[ts] = row
        oldest = min(int(row[0]) for row in batch)
        if oldest <= start_ms or cursor == oldest:
            break
        cursor = oldest
        time.sleep(0.12)
    return [Candle(ts, float(row[1]), float(row[2]), float(row[3]),
                   float(row[4]), float(row[5]))
            for ts, row in sorted(rows.items())]


def outcome(signal, bars: list[Candle]) -> dict:
    entry_i = signal.entry_index
    if entry_i >= len(bars):
        return {"status": "NO_ENTRY", "net_r": None, "exit_ts": None}
    entry = bars[entry_i].open
    stop = signal.invalidation
    risk = abs(entry - stop)
    if risk <= 0:
        return {"status": "INVALID_RISK", "net_r": None, "exit_ts": None}
    target = entry - 2*risk if signal.direction == "SHORT" else entry + 2*risk
    for bar in bars[entry_i:]:
        if signal.direction == "SHORT":
            stop_hit, target_hit = bar.high >= stop, bar.low <= target
            gap_stop = bar.open >= stop
        else:
            stop_hit, target_hit = bar.low <= stop, bar.high >= target
            gap_stop = bar.open <= stop
        if stop_hit:
            exit_price = bar.open if gap_stop else stop
            gross = (entry-exit_price)/risk if signal.direction == "SHORT" else (exit_price-entry)/risk
            cost = FEE_AND_SLIPPAGE_PER_SIDE * (entry+exit_price)/risk
            return {"status": "LOSS", "net_r": gross-cost, "exit_ts": bar.ts}
        if target_hit:
            exit_price = target
            gross = (entry-exit_price)/risk if signal.direction == "SHORT" else (exit_price-entry)/risk
            cost = FEE_AND_SLIPPAGE_PER_SIDE * (entry+exit_price)/risk
            return {"status": "WIN", "net_r": gross-cost, "exit_ts": bar.ts}
    return {"status": "OPEN", "net_r": None, "exit_ts": None}


def summarize(trades: list[dict]) -> dict:
    closed = [x for x in trades if x["status"] in ("WIN", "LOSS")]
    wins = [x for x in closed if x["status"] == "WIN"]
    net = sum(x["net_r"] for x in closed)
    gross_win = sum(max(0.0, x["net_r"]) for x in closed)
    gross_loss = -sum(min(0.0, x["net_r"]) for x in closed)
    equity, peak, max_dd = 0.0, 0.0, 0.0
    for item in closed:
        equity += item["net_r"]
        peak = max(peak, equity)
        max_dd = max(max_dd, peak-equity)
    return {
        "signals": len(trades), "closed": len(closed),
        "open": sum(x["status"] == "OPEN" for x in trades),
        "wins": len(wins), "losses": sum(x["status"] == "LOSS" for x in closed),
        "win_rate_pct": round(100*len(wins)/len(closed), 2) if closed else None,
        "net_r": round(net, 4),
        "expectancy_r": round(net/len(closed), 4) if closed else None,
        "profit_factor": round(gross_win/gross_loss, 4) if gross_loss else None,
        "max_drawdown_r": round(max_dd, 4),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=105)
    parser.add_argument("--holdout-days", type=int, default=30)
    parser.add_argument("--end-date", help="UTC end date (YYYY-MM-DD); defaults to now")
    parser.add_argument("--output", default="pattern_quality_holdout")
    args = parser.parse_args()
    if args.days <= args.holdout_days + 10:
        raise SystemExit("--days must exceed --holdout-days by at least 10")
    if args.end_date:
        try:
            end = datetime.strptime(args.end_date, "%Y-%m-%d").replace(
                tzinfo=timezone.utc
            ) + timedelta(days=1) - timedelta(milliseconds=1)
        except ValueError as exc:
            raise SystemExit("--end-date must use YYYY-MM-DD") from exc
    else:
        end = datetime.now(timezone.utc)
    start = end - timedelta(days=args.days)
    holdout_start = end - timedelta(days=args.holdout_days)
    start_ms, end_ms = int(start.timestamp()*1000), int(end.timestamp()*1000)
    holdout_ms = int(holdout_start.timestamp()*1000)

    rows_out = []
    raw_groups = defaultdict(list)
    filtered_groups = defaultdict(list)
    errors = []
    candle_counts = {}
    for symbol in SYMBOLS:
        for tf in TIMEFRAMES:
            try:
                bars = fetch_candles(symbol, tf, start_ms, end_ms)
                candle_counts[f"{symbol}_{tf}"] = len(bars)
                if len(bars) < 100:
                    raise RuntimeError(f"Only {len(bars)} closed candles returned")
                signals = detect(bars)
                seen_structures = set()
                for sig in signals:
                    if sig.pattern not in SELECTED or sig.entry_index >= len(bars):
                        continue
                    if bars[sig.signal_index].ts < holdout_ms:
                        continue
                    structure = (sig.pattern, sig.direction, sig.pivot_indices)
                    if structure in seen_structures:
                        continue
                    seen_structures.add(structure)
                    previous = bars[sig.signal_index-1].close
                    from research.chart_pattern_detectors import _atr
                    current_atr = _atr(bars, sig.signal_index)
                    if not current_atr:
                        continue
                    buffer = 0.10 * current_atr
                    first_cross = (previous >= sig.boundary-buffer if sig.direction == "SHORT"
                                   else previous <= sig.boundary+buffer)
                    if not first_cross:
                        continue
                    result = outcome(sig, bars)
                    key = (sig.pattern, tf)
                    base = {"symbol": symbol, "timeframe": tf, "pattern": sig.pattern,
                            "direction": sig.direction, "signal_ts": bars[sig.signal_index].ts,
                            **result}
                    raw_groups[key].append(dict(base, cohort="RAW"))
                    quality = evaluate_quality(sig.pattern, sig.direction, bars,
                                               sig.signal_index, sig.pivot_indices, sig.boundary)
                    if quality["accepted"]:
                        filtered_groups[key].append(dict(base, cohort="QUALITY_FILTERED",
                                                          quality_score=quality["score"]))
                    rows_out.append({**base, "quality_score": quality["score"],
                                     "accepted": quality["accepted"],
                                     "quality_reasons": " | ".join(quality["reasons"])})
            except Exception as exc:
                errors.append({"symbol": symbol, "timeframe": tf, "error": str(exc)})

    summary = {
        "generated_utc": end.isoformat(),
        "requested_days": args.days,
        "holdout_days": args.holdout_days,
        "data_start_utc": start.isoformat(),
        "holdout_start_utc": holdout_start.isoformat(),
        "data_end_utc": end.isoformat(),
        "symbols": SYMBOLS, "timeframes": TIMEFRAMES,
        "quality_threshold": 70,
        "fees_slippage_per_side": FEE_AND_SLIPPAGE_PER_SIDE,
        "candle_counts": candle_counts,
        "errors": errors,
        "results": {},
    }
    for key in sorted(set(raw_groups) | set(filtered_groups)):
        label = f"{key[0]}_{key[1]}"
        summary["results"][label] = {
            "raw": summarize(raw_groups[key]),
            "quality_filtered": summarize(filtered_groups[key]),
        }
    Path(args.output + ".json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(args.output + ".csv", "w", newline="", encoding="utf-8") as f:
        fields = ["symbol","timeframe","pattern","direction","signal_ts","status","net_r","exit_ts",
                  "quality_score","accepted","quality_reasons"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows_out)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(f"Historical test incomplete: {len(errors)} symbol/timeframe fetch errors")


if __name__ == "__main__":
    main()
