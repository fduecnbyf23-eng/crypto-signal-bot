#!/usr/bin/env python3
"""Isolated historical replay: Trade Price entry, Mark Price stop/target exits."""
from __future__ import annotations
import argparse, csv, json, math
from pathlib import Path
from statistics import mean
try:
    from .chart_pattern_detectors import Candle, PATTERNS, detect
except ImportError:  # direct script execution from the research directory
    from chart_pattern_detectors import Candle, PATTERNS, detect

SYMBOLS = ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP", "BNB-USDT-SWAP", "XRP-USDT-SWAP"]
BARS = ["1H", "4H"]
DIRECTIONS = {
    "double_top": ["SHORT"], "head_and_shoulders": ["SHORT"],
    "ascending_wedge": ["SHORT"], "double_bottom": ["LONG"],
    "inverse_head_and_shoulders": ["LONG"], "descending_wedge": ["LONG"],
    "triple_top": ["SHORT"], "trend_reversal_structure_break": ["LONG", "SHORT"],
    "bearish_broadening": ["SHORT"], "rounding_top": ["SHORT"],
    "inverted_cup_and_handle": ["SHORT"], "diamond_top": ["SHORT"],
    "bullish_broadening": ["LONG"],
}
FEE_PER_SIDE = 0.0005
BASE_SLIPPAGE = 0.0002
STRESS_SLIPPAGE = 0.001

def load_rows(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))

def candles_from_rows(rows):
    return [Candle(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]),
                   float(r[5]) if len(r) > 5 else 0.0) for r in rows]

def adverse_fill(price: float, direction: str, is_entry: bool, slip: float) -> float:
    if is_entry:
        return price * (1 + slip if direction == "LONG" else 1 - slip)
    return price * (1 - slip if direction == "LONG" else 1 + slip)

def simulate_signal(signal, entry_bars, trigger_bars, funding_bars, funding, segment_end, slip):
    direction = signal.direction
    entry_i = signal.entry_index
    if entry_i >= segment_end or entry_i >= len(entry_bars):
        return None
    entry_trade = entry_bars[entry_i].open
    stop = float(signal.invalidation)
    risk = stop - entry_trade if direction == "SHORT" else entry_trade - stop
    if not math.isfinite(risk) or risk <= 0 or entry_trade <= 0:
        return None
    target = entry_trade - 2.0 * risk if direction == "SHORT" else entry_trade + 2.0 * risk
    entry_fill = adverse_fill(entry_trade, direction, True, slip)
    risk_unit = abs(entry_fill - stop)
    if risk_unit <= 0:
        return None

    exit_i = None
    exit_mark = None
    exit_reason = None
    for i in range(entry_i, segment_end):
        m = trigger_bars[i]
        if direction == "LONG":
            stop_hit, target_hit = m.low <= stop, m.high >= target
            if m.open <= stop:
                exit_i, exit_mark, exit_reason = i, m.open, "STOP_GAP"
                break
            if m.open >= target:
                exit_i, exit_mark, exit_reason = i, m.open, "TARGET_GAP"
                break
        else:
            stop_hit, target_hit = m.high >= stop, m.low <= target
            if m.open >= stop:
                exit_i, exit_mark, exit_reason = i, m.open, "STOP_GAP"
                break
            if m.open <= target:
                exit_i, exit_mark, exit_reason = i, m.open, "TARGET_GAP"
                break
        if stop_hit and target_hit:
            exit_i, exit_mark, exit_reason = i, stop, "STOP_BOTH_TOUCHED"
            break
        if stop_hit:
            exit_i, exit_mark, exit_reason = i, stop, "STOP"
            break
        if target_hit:
            exit_i, exit_mark, exit_reason = i, target, "TARGET"
            break
    if exit_i is None:
        exit_i, exit_mark, exit_reason = segment_end - 1, trigger_bars[segment_end - 1].close, "SEGMENT_END"

    exit_fill = adverse_fill(float(exit_mark), direction, False, slip)
    side = 1.0 if direction == "LONG" else -1.0
    gross = side * (exit_fill - entry_fill)
    fees = FEE_PER_SIDE * (abs(entry_fill) + abs(exit_fill))

    # Funding is charged at exact OKX settlement timestamps only while already open.
    funding_cost, funding_count, funding_ambiguous_count = 0.0, 0, 0
    entry_ts, exit_ts = entry_bars[entry_i].ts, trigger_bars[exit_i].ts
    mark_by_ts = {b.ts: b for b in funding_bars}
    if len(funding_bars) < 2:
        raise ValueError("At least two Mark Price candles are required to map funding settlements")
    bar_ms = funding_bars[1].ts - funding_bars[0].ts
    if bar_ms <= 0:
        raise ValueError("Mark Price candle timestamps are not increasing")
    for ts, rate in funding.items():
        if ts <= entry_ts:
            continue
        # Funding is mapped to the Mark Price interval containing its exact
        # settlement timestamp (OKX may use HH:00:01). For an intrabar exit,
        # OHLC cannot reveal whether settlement preceded the trigger. Charge
        # settlements in that exit candle conservatively, except gap exits,
        # which occur at the candle open before a later HH:00:01 settlement.
        certain = ts <= exit_ts
        # The right boundary is the simulated candle close. A settlement at
        # exactly that timestamp occurs after the position is closed.
        ambiguous = (exit_ts < ts < exit_ts + bar_ms
                     and exit_reason not in ("STOP_GAP", "TARGET_GAP"))
        if certain or ambiguous:
            candle_ts = (int(ts) // bar_ms) * bar_ms
            bar = mark_by_ts.get(candle_ts)
            if bar is None or not (bar.ts <= ts < bar.ts + bar_ms):
                raise ValueError(
                    f"Funding timestamp {ts} falls in a missing Mark Price candle interval "
                    f"starting at {candle_ts}"
                )
            funding_cost += side * float(rate) * float(bar.open)
            funding_count += 1
            if ambiguous:
                funding_ambiguous_count += 1
    net = gross - fees - funding_cost
    return {
        "signal_ts": entry_bars[signal.signal_index].ts,
        "entry_ts": entry_ts, "exit_ts": exit_ts, "direction": direction,
        "entry_price": entry_trade, "entry_fill_after_slippage": entry_fill,
        "stop_price": stop, "target_price": target,
        "exit_price": float(exit_mark), "exit_reason": exit_reason,
        "hold_bars": exit_i - entry_i + 1, "gross_pnl_per_unit": gross,
        "fees_per_unit": fees, "funding_cost_per_unit": funding_cost,
        "funding_events": funding_count, "funding_ambiguous_events": funding_ambiguous_count, "net_pnl_per_unit": net,
        "net_r": net / risk_unit,
    }

def metrics(trades):
    rs = [float(t["net_r"]) for t in trades]
    wins, losses = [x for x in rs if x > 0], [x for x in rs if x < 0]
    gross_win, gross_loss = sum(wins), abs(sum(losses))
    curve = peak = max_dd = 0.0
    for r in rs:
        curve += r
        peak = max(peak, curve)
        max_dd = max(max_dd, peak - curve)
    return {
        "trades": len(rs), "wins": len(wins), "losses": len(losses),
        "win_rate_pct": round(100 * len(wins) / len(rs), 2) if rs else None,
        "net_r": round(sum(rs), 4), "expectancy_r": round(mean(rs), 4) if rs else None,
        "profit_factor": round(gross_win / gross_loss, 4) if gross_loss else (None if not wins else "INF"),
        "max_drawdown_r": round(max_dd, 4),
        "avg_hold_bars": round(mean([t["hold_bars"] for t in trades]), 2) if trades else None,
        "status": "RANKABLE" if len(rs) >= 30 else "INCONCLUSIVE_LOW_SAMPLE",
    }

def run_one(entry_bars, trigger_bars, funding_bars, signals, funding, start_i, end_i, slip):
    candidates = sorted((s for s in signals if start_i <= s.entry_index < end_i),
                        key=lambda s: (s.entry_index, s.signal_index))
    trades, next_free, collisions = [], start_i, 0
    index_by_ts = {b.ts: i for i, b in enumerate(trigger_bars)}
    for signal in candidates:
        if signal.entry_index < next_free:
            collisions += 1
            continue
        trade = simulate_signal(signal, entry_bars, trigger_bars, funding_bars, funding, end_i, slip)
        if trade is None:
            continue
        trades.append(trade)
        next_free = index_by_ts[trade["exit_ts"]] + 1
    return trades, collisions

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="chart-pattern-data")
    parser.add_argument("--out", default="chart-pattern-results")
    args = parser.parse_args()
    root, out = Path(args.data), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = load_rows(root / "manifest.json")
    all_groups, all_trades = [], []
    for symbol in SYMBOLS:
        stem = symbol.replace("-", "_")
        for timeframe in BARS:
            trade_rows = load_rows(root / f"{stem}_{timeframe}.json")
            mark_rows = load_rows(root / f"{stem}_{timeframe}_mark.json")
            trade_bars, mark_bars = candles_from_rows(trade_rows), candles_from_rows(mark_rows)
            if [b.ts for b in trade_bars] != [b.ts for b in mark_bars]:
                raise SystemExit(f"Trade/Mark timestamps misaligned: {symbol} {timeframe}")
            if len(trade_bars) < 100:
                raise SystemExit(f"Insufficient candles: {symbol} {timeframe}")
            funding_rows = load_rows(root / f"{stem}_funding.json")
            funding = {}
            for row in funding_rows:
                raw = row.get("realizedRate")
                if raw in (None, ""):
                    raw = row.get("fundingRate")
                if raw in (None, ""):
                    raise SystemExit(f"Missing funding rate: {symbol} {row.get('fundingTime')}")
                funding[int(row["fundingTime"])] = float(raw)
            n = len(trade_bars)
            splits = [("train", 0, int(n * .60)), ("validation", int(n * .60), int(n * .80)), ("holdout", int(n * .80), n)]
            price_bases = (
                ("trade_price", trade_bars, trade_bars, trade_bars),
                ("mark_price", mark_bars, mark_bars, mark_bars),
                ("trade_signal_mark_execution", trade_bars, trade_bars, mark_bars),
            )
            for price_basis, signal_bars, entry_bars, trigger_bars in price_bases:
                signals = detect(signal_bars, max_span=120 if timeframe == "1H" else 90)
                for pattern in PATTERNS:
                    for direction in DIRECTIONS[pattern]:
                        own = [s for s in signals if s.pattern == pattern and s.direction == direction]
                        for split, start_i, end_i in splits:
                            for cost_name, slip in (("baseline", BASE_SLIPPAGE), ("stress", STRESS_SLIPPAGE)):
                                trades, collisions = run_one(entry_bars, trigger_bars, mark_bars, own, funding, start_i, end_i, slip)
                                all_groups.append({
                                    "symbol": symbol, "timeframe": timeframe, "price_basis": price_basis,
                                    "pattern": pattern, "direction": direction, "split": split,
                                    "cost_scenario": cost_name, "collisions_skipped": collisions, **metrics(trades),
                                })
                                for t in trades:
                                    all_trades.append({"symbol": symbol, "timeframe": timeframe,
                                        "price_basis": price_basis, "pattern": pattern, "split": split,
                                        "cost_scenario": cost_name, **t})
    summary = {
        "generated_at_utc": manifest.get("generated_at_utc"),
        "data_days": manifest.get("days_requested"),
        "price_model": {
            "entry": "next-candle open of selected price basis",
            "price_basis_modes": ["Trade Price signals/entry/exits", "Mark Price signals/entry/exits", "Trade Price signals/entry with Mark Price exits"],
            "exit_valuation": "trigger/open/close of selected price basis",
            "fee_per_side": FEE_PER_SIDE,
            "baseline_slippage_per_side": BASE_SLIPPAGE,
            "stress_slippage_per_side": STRESS_SLIPPAGE,
            "funding": "exact OKX settlement timestamps; Mark Price open notional; conservative charge for settlement in intrabar exit candle",
        },
        "split_policy": "chronological 60% train / 20% validation / 20% holdout; detector parameters frozen",
        "minimum_sample_for_ranking": 30,
        "groups": all_groups,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    if all_trades:
        with (out / "trades.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(all_trades[0]))
            writer.writeheader()
            writer.writerows(all_trades)
    print(json.dumps({
        "groups": len(all_groups), "trade_rows": len(all_trades),
        "rankable_holdout_groups": sum(g["split"] == "holdout" and g["cost_scenario"] == "baseline"
                                       and g["status"] == "RANKABLE" for g in all_groups),
    }, indent=2))

if __name__ == "__main__":
    main()
