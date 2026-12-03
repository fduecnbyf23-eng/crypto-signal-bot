"""Source-faithful public-data PAPER runner for EMA/MACD SHORT 4H (BTC/ETH).

Preserves the original two-symbol portfolio account, fixed $10 notional,
next-4H-open entry, signal-close-anchored 1.5 ATR stop, 2R target,
stop-first ambiguity, fixed-notional fees, and actual funding settlements.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from .adapters import ema_macd_short_4h_signal
from .okx_public_data import fetch_candles, fetch_funding

SYMBOLS = ("BTC-USDT-SWAP", "ETH-USDT-SWAP")
INTERVAL_MS = 4 * 60 * 60 * 1000
START_BALANCE_USDT = 1000.0
NOTIONAL_USDT = 10.0
FEE_PER_SIDE = 0.0005
SLIPPAGE_PER_SIDE = 0.0002
WARMUP_BARS = 260


def _utc_ms(value: str) -> int:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Dates must include timezone")
    return int(parsed.astimezone(timezone.utc).timestamp() * 1000)


def _entry(pending: dict, candle: dict) -> dict | None:
    raw_open = float(candle["open"])
    entry_fill = raw_open * (1.0 - SLIPPAGE_PER_SIDE)
    stop = float(pending["signal_close"]) + 1.5 * float(pending["atr"])
    risk = stop - entry_fill
    if risk <= 0:
        return None
    return {
        "entry_ts": int(candle["ts"]),
        "entry_time_utc": datetime.fromtimestamp(int(candle["ts"]) / 1000, timezone.utc).isoformat(),
        "entry_fill": entry_fill,
        "quantity": NOTIONAL_USDT / entry_fill,
        "stop": stop,
        "target": entry_fill - 2.0 * risk,
        "entry_fee": NOTIONAL_USDT * FEE_PER_SIDE,
        "funding_usdt": 0.0,
        "last_funding_time": int(candle["ts"]),
    }


def _apply_funding(position: dict, records: list[dict], candle_ts: int, symbol: str) -> None:
    if not position:
        return
    if not records or int(position["entry_ts"]) < int(records[0]["ts"]):
        raise RuntimeError(f"Funding history does not cover open position for {symbol}")
    hour = datetime.fromtimestamp(candle_ts / 1000, timezone.utc).hour
    if hour % 8 == 0 and not any(int(x["ts"]) == candle_ts for x in records):
        raise RuntimeError(f"Missing expected OKX funding settlement for {symbol} at {candle_ts}")
    for item in records:
        ts = int(item["ts"])
        if int(position["entry_ts"]) < ts <= candle_ts and ts > int(position["last_funding_time"]):
            position["funding_usdt"] += NOTIONAL_USDT * float(item["rate"])
            position["last_funding_time"] = ts


def _close(state: dict, book: dict, symbol: str, position: dict,
           raw_exit: float, reason: str, exit_ts: int) -> dict:
    exit_fill = float(raw_exit) * (1.0 + SLIPPAGE_PER_SIDE)
    quantity = float(position["quantity"])
    gross = (float(position["entry_fill"]) - exit_fill) * quantity
    exit_fee = NOTIONAL_USDT * FEE_PER_SIDE
    fees = float(position["entry_fee"]) + exit_fee
    net = gross + float(position["funding_usdt"]) - fees
    state["balance_usdt"] += net
    state["realized_pnl_usdt"] += net
    trade = {
        "strategy_id": "EMA_MACD_SHORT_4H_BTC_ETH",
        "symbol": symbol, "direction": "SHORT",
        "entry_time_utc": position["entry_time_utc"],
        "exit_time_utc": datetime.fromtimestamp(exit_ts / 1000, timezone.utc).isoformat(),
        "entry_price": position["entry_fill"], "exit_price": exit_fill,
        "quantity": quantity, "stop": position["stop"], "target": position["target"],
        "exit_reason": reason, "gross_pnl_usdt": gross, "fees_usdt": fees,
        "funding_usdt": position["funding_usdt"], "net_pnl_usdt": net,
        "balance_after_usdt": state["balance_usdt"],
    }
    book["trades"].append(trade)
    book["position"] = None
    return trade


def _process_symbol(state: dict, symbol: str, candles: list[dict],
                    funding: list[dict], start_ms: int, end_ms: int) -> None:
    book = state["symbols"][symbol]
    pending = None
    position = None
    for i, candle in enumerate(candles):
        ts = int(candle["ts"])
        if ts < start_ms or ts >= end_ms:
            continue
        if position:
            _apply_funding(position, funding, ts, symbol)

        if pending and int(pending["signal_ts"]) + INTERVAL_MS == ts and position is None:
            position = _entry(pending, candle)
            pending = None
            book["position"] = position

        if position:
            high, low = float(candle["high"]), float(candle["low"])
            # Exact source ambiguity rule: STOP is checked before TARGET.
            if high >= float(position["stop"]):
                _close(state, book, symbol, position, float(position["stop"]),
                       "STOP", ts + INTERVAL_MS)
                position = None
            elif low <= float(position["target"]):
                _close(state, book, symbol, position, float(position["target"]),
                       "TARGET_2R", ts + INTERVAL_MS)
                position = None
            book["position"] = position

        if position is None and pending is None:
            signal = ema_macd_short_4h_signal(candles, i)
            if signal:
                pending = {
                    "signal_ts": int(signal["signal_ts"]),
                    "signal_close": float(signal["signal_close"]),
                    "atr": float(signal["atr14"]),
                }

    book["pending_signal"] = pending
    book["position"] = position
    book["latest_closed_candle_utc"] = (
        datetime.fromtimestamp(int(candles[-1]["ts"]) / 1000, timezone.utc).isoformat()
        if candles else None
    )


def _mark_to_market(position: dict, mark_price: float) -> float:
    if not position:
        return 0.0
    exit_fill = float(mark_price) * (1.0 + SLIPPAGE_PER_SIDE)
    gross = (float(position["entry_fill"]) - exit_fill) * float(position["quantity"])
    exit_fee = NOTIONAL_USDT * FEE_PER_SIDE
    return gross + float(position["funding_usdt"]) - float(position["entry_fee"]) - exit_fee


def _metrics(state: dict, candles_by_symbol: dict) -> dict:
    trades = sorted(
        [t for book in state["symbols"].values() for t in book["trades"]],
        key=lambda x: x["exit_time_utc"],
    )
    wins = [x for x in trades if x["net_pnl_usdt"] > 0]
    losses = [x for x in trades if x["net_pnl_usdt"] < 0]
    gross_profit = sum(x["net_pnl_usdt"] for x in wins)
    gross_loss = abs(sum(x["net_pnl_usdt"] for x in losses))
    peak, max_dd = START_BALANCE_USDT, 0.0
    monthly = {}
    for trade in trades:
        balance = float(trade["balance_after_usdt"])
        peak = max(peak, balance)
        max_dd = max(max_dd, peak - balance)
        month = trade["exit_time_utc"][:7]
        monthly[month] = monthly.get(month, 0.0) + float(trade["net_pnl_usdt"])

    unrealized = 0.0
    open_positions = {}
    for symbol, book in state["symbols"].items():
        pos = book["position"]
        if pos:
            last = candles_by_symbol[symbol][-1]
            floating = _mark_to_market(pos, float(last["close"]))
            unrealized += floating
            open_positions[symbol] = {**pos, "unrealized_pnl_usdt_estimate": floating}

    balance = float(state["balance_usdt"])
    return {
        "strategy_id": "EMA_MACD_SHORT_4H_BTC_ETH",
        "mode": "PAPER_ONLY_NO_ORDERS",
        "account_scope": "ONE_SHARED_1000_USDT_PORTFOLIO_ACROSS_BTC_AND_ETH",
        "starting_balance_usdt": START_BALANCE_USDT,
        "balance_usdt": balance,
        "realized_pnl_usdt": float(state["realized_pnl_usdt"]),
        "unrealized_pnl_usdt_estimate": unrealized,
        "equity_estimate_usdt": balance + unrealized,
        "notional_per_position_usdt": NOTIONAL_USDT,
        "closed_trades": len(trades), "wins": len(wins), "losses": len(losses),
        "draws": len(trades) - len(wins) - len(losses),
        "win_rate_pct": 100.0 * len(wins) / len(trades) if trades else None,
        "profit_factor": gross_profit / gross_loss if gross_loss else ("INF" if gross_profit else None),
        "max_drawdown_usdt": max_dd,
        "monthly_net_pnl_usdt": monthly,
        "open_positions": open_positions,
        "pending_signals": {
            symbol: book["pending_signal"] for symbol, book in state["symbols"].items()
            if book["pending_signal"]
        },
        "trades": trades,
        "symbols": {
            symbol: {"closed_trades": len(book["trades"]),
                     "open_position": book["position"],
                     "pending_signal": book["pending_signal"]}
            for symbol, book in state["symbols"].items()
        },
    }


def run_ema_macd_batch(start_utc: str, end_utc: str, *,
                       candle_fetcher: Callable = fetch_candles,
                       funding_fetcher: Callable = fetch_funding) -> dict:
    start_ms, end_ms = _utc_ms(start_utc), _utc_ms(end_utc)
    if end_ms <= start_ms:
        raise ValueError("end_utc must be after start_utc")
    state = {
        "balance_usdt": START_BALANCE_USDT,
        "realized_pnl_usdt": 0.0,
        "symbols": {s: {"position": None, "pending_signal": None, "trades": []} for s in SYMBOLS},
    }
    candles_by_symbol = {}
    for symbol in SYMBOLS:
        warm_start = max(0, start_ms - WARMUP_BARS * INTERVAL_MS)
        rows = candle_fetcher(symbol, "4H", warm_start, end_ms, price_type="trade")
        candles = [{
            "ts": int(x["ts"]), "open": float(x["open"]), "high": float(x["high"]),
            "low": float(x["low"]), "close": float(x["close"]),
        } for x in rows]
        if len(candles) < 220:
            raise RuntimeError(f"Insufficient closed 4H candles for {symbol}")
        if any(b["ts"] - a["ts"] != INTERVAL_MS for a, b in zip(candles, candles[1:])):
            raise RuntimeError(f"4H candle gap for {symbol}; refusing incomplete replay")
        funding_rows = funding_fetcher(symbol, max(0, start_ms - INTERVAL_MS * 2), end_ms)
        funding = sorted(({"ts": int(x["ts"]), "rate": float(x["rate"])} for x in funding_rows),
                         key=lambda x: x["ts"])
        if not funding:
            raise RuntimeError(f"Missing public funding archive for {symbol}")
        candles_by_symbol[symbol] = candles
        _process_symbol(state, symbol, candles, funding, start_ms, end_ms)

    return {
        "schema_version": 1,
        "mode": "PAPER_ONLY_NO_ORDERS",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "start_utc": datetime.fromtimestamp(start_ms / 1000, timezone.utc).isoformat(),
        "end_utc_exclusive": datetime.fromtimestamp(end_ms / 1000, timezone.utc).isoformat(),
        "symbols": list(SYMBOLS), "timeframe": "4H", "account_count": 1,
        "account": _metrics(state, candles_by_symbol),
        "safety": {"real_orders": False, "private_credentials": False, "telegram": False},
    }


def save_report(path: str, report: dict) -> None:
    import json
    import os
    if report.get("mode") != "PAPER_ONLY_NO_ORDERS":
        raise ValueError("Refusing non-paper report")
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    temporary = path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    os.replace(temporary, path)


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="EMA/MACD SHORT 4H PAPER batch")
    parser.add_argument("--start-utc", required=True)
    parser.add_argument("--end-utc", required=True)
    parser.add_argument("--output", default="reports/unified_ema_macd_short_report.json")
    args = parser.parse_args()
    report = run_ema_macd_batch(args.start_utc, args.end_utc)
    save_report(args.output, report)
    print("EMA_MACD_PAPER_COMPLETE closed_trades=" + str(report["account"]["closed_trades"]))


if __name__ == "__main__":
    main()
