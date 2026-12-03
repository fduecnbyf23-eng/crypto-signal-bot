"""Public-data orchestration for the exact six-strategy historical source engine.

The source engine uses one portfolio ledger per strategy across the five-symbol,
1H+4H universe and enforces its original shared 15-entry daily cap. This runner
preserves that portfolio scope instead of silently splitting or changing it.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Callable

from . import six_strategy_source as source
from .okx_public_data import fetch_candles, fetch_funding

WARMUP_BARS = 260
MAX_FUNDING_GAP_MS = 10 * 60 * 60 * 1000


def _utc_ms(value: str) -> int:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Dates must include timezone")
    return int(parsed.astimezone(timezone.utc).timestamp() * 1000)


def _to_source_bars(rows: list[dict]) -> list[dict]:
    bars = [{
        "ts": int(x["ts"]), "o": float(x["open"]), "h": float(x["high"]),
        "l": float(x["low"]), "c": float(x["close"]),
        "v": float(x["volume_currency"]),
    } for x in rows]
    if len(bars) < 200:
        raise ValueError("Six-strategy engine requires at least 200 warmup candles")
    return bars


def _portfolio_report(strategy: str, result: dict) -> dict:
    trades = list(result["trades"])
    wins = [t for t in trades if float(t["net_pnl_usdt"]) > 1e-12]
    losses = [t for t in trades if float(t["net_pnl_usdt"]) < -1e-12]
    draws = len(trades) - len(wins) - len(losses)
    gross_profit = sum(float(t["net_pnl_usdt"]) for t in wins)
    gross_loss = abs(sum(float(t["net_pnl_usdt"]) for t in losses))
    balance = float(result["balance_usdt"])
    unrealized = sum(float(x["mark_to_market_net_usdt"]) for x in result["open_positions"])
    peak, max_dd = float(result["starting_balance_usdt"]), 0.0
    for trade in trades:
        current = float(trade["balance_after_usdt"])
        peak = max(peak, current)
        max_dd = max(max_dd, peak - current)
    return {
        "strategy_id": strategy, "account_scope": "SOURCE_PORTFOLIO_5_SYMBOLS_X_1H_4H",
        "mode": "PAPER_ONLY_NO_ORDERS",
        "starting_balance_usdt": float(result["starting_balance_usdt"]),
        "balance_usdt": round(balance, 10),
        "realized_pnl_usdt": round(balance - float(result["starting_balance_usdt"]), 10),
        "unrealized_pnl_usdt_estimate": round(unrealized, 10),
        "equity_estimate_usdt": round(balance + unrealized, 10),
        "closed_trades": len(trades), "open_positions": result["open_positions"],
        "wins": len(wins), "losses": len(losses), "draws": draws,
        "win_rate_pct": round(100 * len(wins) / len(trades), 4) if trades else None,
        "profit_factor": round(gross_profit / gross_loss, 6) if gross_loss else
                         ("INF" if gross_profit else None),
        "max_drawdown_usdt": round(max_dd, 10),
        "trades": trades,
    }


def run_six_strategy_batch(start_utc: str, end_utc: str, *,
                           symbols: tuple[str, ...] = tuple(source.SYMBOLS),
                           strategies: tuple[str, ...] = tuple(source.STRATEGIES),
                           candle_fetcher: Callable = fetch_candles,
                           funding_fetcher: Callable = fetch_funding) -> dict:
    start_ms, end_ms = _utc_ms(start_utc), _utc_ms(end_utc)
    if end_ms <= start_ms:
        raise ValueError("end_utc must be after start_utc")
    if tuple(symbols) != tuple(source.SYMBOLS):
        raise ValueError("Cross-sectional source engine requires its exact five-symbol universe")
    unknown = set(strategies) - set(source.STRATEGIES)
    if unknown:
        raise ValueError(f"Unknown six-strategy IDs: {sorted(unknown)}")

    data = {}
    for symbol in symbols:
        instrument = symbol
        earliest_warmup = max(0, start_ms - WARMUP_BARS * max(source.TIMEFRAMES.values()))
        funding_rows = funding_fetcher(instrument, earliest_warmup - MAX_FUNDING_GAP_MS, end_ms + MAX_FUNDING_GAP_MS)
        funding = sorted((int(x["ts"]), float(x["rate"])) for x in funding_rows)
        if not funding:
            raise ValueError(f"Missing funding archive for {instrument}; refusing to fabricate")
        if any(b[0] - a[0] > MAX_FUNDING_GAP_MS for a, b in zip(funding, funding[1:])):
            raise ValueError(f"Funding archive gap exceeds 10h for {instrument}")
        for tf, interval in source.TIMEFRAMES.items():
            warm_start = max(0, start_ms - WARMUP_BARS * interval)
            rows = candle_fetcher(instrument, tf, warm_start, end_ms, price_type="trade")
            bars = _to_source_bars(rows)
            if any(b["ts"] - a["ts"] != interval for a, b in zip(bars, bars[1:])):
                raise ValueError(f"Missing {tf} candle for {instrument}")
            data[(symbol, tf)] = {
                "bars": bars, "ind": source.indicators(bars),
                "funding": funding, "key": (symbol, tf),
            }

    common_start = max(x["bars"][0]["ts"] for x in data.values())
    common_end = min(
        x["bars"][-1]["ts"] + source.TIMEFRAMES[key[1]]
        for key, x in data.items()
    )
    if common_end <= common_start:
        raise ValueError("No common candle interval across all instruments/timeframes")
    for tf in source.TIMEFRAMES:
        reference = [x["ts"] for x in data[(symbols[0], tf)]["bars"]]
        for symbol in symbols[1:]:
            observed = [x["ts"] for x in data[(symbol, tf)]["bars"]]
            if observed != reference:
                raise ValueError(f"Cross-sectional timestamps are not aligned: {symbol} {tf}")
    for symbol in symbols:
        funding = data[(symbol, "1H")]["funding"]
        if funding[0][0] > common_start + MAX_FUNDING_GAP_MS or funding[-1][0] < common_end - MAX_FUNDING_GAP_MS:
            raise ValueError(f"Funding does not cover full common interval for {symbol}")

    cross_maps = {
        tf: source.cross_section_ranks(data, tf)
        for tf in source.TIMEFRAMES
    }
    accounts = []
    for strategy in strategies:
        result = source.simulate(
            strategy, data, cross_maps, start_ms, end_ms, "unified_forward"
        )
        accounts.append(_portfolio_report(strategy, result))
    return {
        "schema_version": 1, "mode": "PAPER_ONLY_NO_ORDERS",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "start_utc": datetime.fromtimestamp(start_ms / 1000, timezone.utc).isoformat(),
        "end_utc_exclusive": datetime.fromtimestamp(end_ms / 1000, timezone.utc).isoformat(),
        "symbols": list(symbols), "timeframes": list(source.TIMEFRAMES),
        "strategy_ids": list(strategies),
        "account_policy": "Source-faithful: one 1,000 USDT portfolio account per strategy across the five symbols and both timeframes; source daily entry cap preserved.",
        "accounts": accounts,
    }


def save_report(path: str, report: dict) -> None:
    if report.get("mode") != "PAPER_ONLY_NO_ORDERS":
        raise ValueError("Refusing to save non-paper report")
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    os.replace(temp, path)


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Six-strategy source-faithful PAPER batch")
    parser.add_argument("--start-utc", required=True)
    parser.add_argument("--end-utc", required=True)
    parser.add_argument("--output", default="reports/unified_six_strategy_report.json")
    args = parser.parse_args()
    report = run_six_strategy_batch(args.start_utc, args.end_utc)
    save_report(args.output, report)
    print(f"SIX_STRATEGY_PAPER_COMPLETE accounts={len(report['accounts'])}")
    print("No orders generated; report written to " + args.output)


if __name__ == "__main__":
    main()
