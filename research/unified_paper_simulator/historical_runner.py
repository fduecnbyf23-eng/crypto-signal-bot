"""End-to-end historical PAPER batch runner for the frozen indicator engine.

This first orchestration slice deliberately runs the recovered frozen-indicator
families only. It preserves their original R-based execution engine and maps
each trade to a separate 1,000 USDT / 10 USDT-notional virtual ledger for
human-readable account reporting. Other strategy families are integrated by
their own source-faithful runners rather than forced through different rules.
"""
from __future__ import annotations

import json
import math
import os
from collections import defaultdict
from datetime import datetime, timezone
from typing import Callable, Any

from . import frozen_indicator_engine as engine
from .indicator_features import build_features, apply_timeframe_scope
from .okx_public_data import fetch_candles, fetch_funding, _bar_ms

SYMBOLS = ("BTC", "ETH", "SOL", "BNB", "XRP")
MARKETS = ("SPOT", "SWAP")
TIMEFRAMES = ("15m", "1H", "4H", "1Dutc")
NOTIONAL_USDT = 10.0
START_BALANCE_USDT = 1000.0
WARMUP_BARS = 260


def _utc_ms(value: str) -> int:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Dates must include a timezone (UTC recommended)")
    return int(parsed.astimezone(timezone.utc).timestamp() * 1000)


def _instrument(symbol: str, market: str) -> str:
    return f"{symbol}-USDT" if market == "SPOT" else f"{symbol}-USDT-SWAP"


def _allowed_timeframes(spec: tuple, strategy: str) -> tuple[str, ...]:
    values = (spec[0],) if strategy == "vwap_ema" else tuple(spec[:-2])
    return tuple(x for x in values if x in TIMEFRAMES)


def _trade_pnl_usdt(trade: dict) -> float:
    risk = float(trade["risk_distance"])
    entry = float(trade["entry_price"])
    net_r = float(trade["net_R"])
    if risk <= 0 or entry <= 0:
        raise ValueError("Invalid risk or entry price in frozen engine trade")
    quantity = NOTIONAL_USDT / entry
    return net_r * risk * quantity


def _account_report(strategy: str, market: str, symbol: str, timeframe: str,
                    exit_mode: str, period: str, trades: list[dict],
                    invalid_funding: int) -> dict:
    ordered = sorted(trades, key=lambda x: (x["entry_time_utc"], x["exit_time_utc"] or "9999"))
    balance = START_BALANCE_USDT
    peak = START_BALANCE_USDT
    max_dd = 0.0
    wins = losses = draws = 0
    gross_profit = gross_loss = 0.0
    closed_count = 0
    unrealized = 0.0
    normalized_trades = []
    for trade in ordered:
        pnl = _trade_pnl_usdt(trade)
        item = dict(trade)
        item["net_pnl_usdt_estimate"] = round(pnl, 10)
        item["notional_usdt"] = NOTIONAL_USDT
        if trade["closed"]:
            closed_count += 1
            balance += pnl
            if pnl > 1e-10:
                wins += 1
                gross_profit += pnl
            elif pnl < -1e-10:
                losses += 1
                gross_loss += abs(pnl)
            else:
                draws += 1
            peak = max(peak, balance)
            max_dd = max(max_dd, peak - balance)
        else:
            unrealized += pnl
            item["status"] = "OPEN"
        normalized_trades.append(item)
    equity = balance + unrealized
    valid = invalid_funding == 0
    return {
        "strategy_id": strategy, "market": market, "symbol": symbol,
        "timeframe": timeframe, "exit_mode": exit_mode, "period": period,
        "mode": "PAPER_ONLY_NO_ORDERS",
        "starting_balance_usdt": START_BALANCE_USDT,
        "balance_usdt": round(balance, 10),
        "realized_pnl_usdt": round(balance - START_BALANCE_USDT, 10),
        "unrealized_pnl_usdt_estimate": round(unrealized, 10),
        "equity_estimate_usdt": round(equity, 10),
        "notional_per_trade_usdt": NOTIONAL_USDT,
        "closed_trades": closed_count,
        "open_trades": sum(1 for t in normalized_trades if not t["closed"]),
        "wins": wins if valid else None, "losses": losses if valid else None,
        "draws": draws if valid else None,
        "win_rate_pct": round(100.0 * wins / closed_count, 4) if valid and closed_count else None,
        "profit_factor": round(gross_profit / gross_loss, 6) if valid and gross_loss else
                         ("INF" if valid and gross_profit else None),
        "max_drawdown_usdt": round(max_dd, 10) if valid else None,
        "invalid_funding_trades": invalid_funding,
        "funding_valid": valid,
        "trades": normalized_trades,
    }


def run_frozen_indicator_batch(start_utc: str, end_utc: str, *,
                               symbols: tuple[str, ...] = SYMBOLS,
                               markets: tuple[str, ...] = MARKETS,
                               timeframes: tuple[str, ...] = TIMEFRAMES,
                               strategies: tuple[str, ...] | None = None,
                               candle_fetcher: Callable = fetch_candles,
                               funding_fetcher: Callable = fetch_funding) -> dict:
    """Fetch public candles/funding and replay every selected frozen indicator config."""
    start_ms, end_ms = _utc_ms(start_utc), _utc_ms(end_utc)
    if end_ms <= start_ms:
        raise ValueError("end_utc must be after start_utc")
    if not symbols or not markets or not timeframes:
        raise ValueError("At least one symbol, market and timeframe are required")
    if any(m not in MARKETS for m in markets):
        raise ValueError("markets must be SPOT and/or SWAP")
    selected = tuple(strategies or engine.STRATEGIES.keys())
    unknown = set(selected) - set(engine.STRATEGIES)
    if unknown:
        raise ValueError(f"Unknown frozen indicator strategies: {sorted(unknown)}")

    reports = []
    raw_trade_count = 0
    for symbol in symbols:
        for market in markets:
            instrument = _instrument(symbol, market)
            fmap, funding_first, funding_contiguous = {}, None, True
            if market == "SWAP":
                funding_rows = funding_fetcher(instrument, start_ms - 2 * 86_400_000, end_ms)
                fmap = {int(x["ts"]): float(x["rate"]) for x in funding_rows}
                stamps = sorted(fmap)
                funding_first = stamps[0] if stamps else None
                funding_contiguous = bool(stamps) and all(
                    b - a == engine.FUNDING_INTERVAL_MS for a, b in zip(stamps, stamps[1:])
                )

            for tf in timeframes:
                applicable = [
                    name for name in selected
                    if tf in _allowed_timeframes(engine.STRATEGIES[name], name)
                ]
                if not applicable:
                    continue
                interval = _bar_ms(tf)
                warm_start = max(0, start_ms - WARMUP_BARS * interval)
                rows = candle_fetcher(instrument, tf, warm_start, end_ms, price_type="trade")
                normalized = [{
                    "timestamp_ms": int(x["ts"]), "open": float(x["open"]),
                    "high": float(x["high"]), "low": float(x["low"]),
                    "close": float(x["close"]), "volume": float(x["volume"]),
                    "volume_currency": float(x["volume_currency"]),
                    "volume_quote": float(x["volume_quote"]),
                } for x in rows]
                features = apply_timeframe_scope(build_features(normalized), tf)
                for strategy in applicable:
                    spec = engine.STRATEGIES[strategy]
                    long_flag, short_flag = spec[-2], spec[-1]
                    modes = ("base", "rsi_extreme") if strategy in engine.RSI_EXIT_STRATEGIES else ("base",)
                    for exit_mode in modes:
                        trades, invalid = engine.simulate(
                            normalized, features, tf, long_flag, short_flag,
                            market, symbol, strategy, exit_mode, "unified_forward",
                            start_ms, end_ms, fmap, funding_first, funding_contiguous
                        )
                        raw_trade_count += len(trades)
                        reports.append(_account_report(
                            strategy, market, symbol, tf, exit_mode, "unified_forward",
                            trades, invalid
                        ))

    return {
        "schema_version": 1,
        "mode": "PAPER_ONLY_NO_ORDERS",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "start_utc": datetime.fromtimestamp(start_ms / 1000, timezone.utc).isoformat(),
        "end_utc_exclusive": datetime.fromtimestamp(end_ms / 1000, timezone.utc).isoformat(),
        "symbols": list(symbols), "markets": list(markets),
        "timeframes": list(timeframes), "strategies": list(selected),
        "account_policy": {"starting_balance_usdt": START_BALANCE_USDT,
                           "notional_per_trade_usdt": NOTIONAL_USDT,
                           "isolation": "one account per strategy/market/symbol/timeframe/exit-mode"},
        "account_count": len(reports),
        "trade_records_including_open": raw_trade_count,
        "accounts": reports,
    }


def save_report(path: str, report: dict) -> None:
    if report.get("mode") != "PAPER_ONLY_NO_ORDERS":
        raise ValueError("Refusing to save a non-paper report")
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    os.replace(temp, path)


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Unified frozen-indicator PAPER batch runner")
    parser.add_argument("--start-utc", required=True, help="ISO date/time with timezone")
    parser.add_argument("--end-utc", required=True, help="Exclusive ISO date/time with timezone")
    parser.add_argument("--output", default="reports/unified_frozen_indicator_report.json")
    parser.add_argument("--symbols", default=",".join(SYMBOLS))
    parser.add_argument("--markets", default=",".join(MARKETS))
    parser.add_argument("--timeframes", default=",".join(TIMEFRAMES))
    parser.add_argument("--strategies", default=",".join(engine.STRATEGIES))
    args = parser.parse_args()
    report = run_frozen_indicator_batch(
        args.start_utc, args.end_utc,
        symbols=tuple(x.strip() for x in args.symbols.split(",") if x.strip()),
        markets=tuple(x.strip() for x in args.markets.split(",") if x.strip()),
        timeframes=tuple(x.strip() for x in args.timeframes.split(",") if x.strip()),
        strategies=tuple(x.strip() for x in args.strategies.split(",") if x.strip()),
    )
    save_report(args.output, report)
    print(f"PAPER_BATCH_COMPLETE accounts={report['account_count']} trades={report['trade_records_including_open']}")
    print("No orders generated; report written to " + args.output)


if __name__ == "__main__":
    main()
