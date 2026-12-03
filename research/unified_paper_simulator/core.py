"""Shared PAPER-only accounting engine for the unified strategy simulator.

Strategy adapters provide signals and candle data. This module owns isolated
virtual accounts, fills, stop/target settlement, fees, funding and reporting.
It intentionally contains no network client, exchange credentials, Telegram
client, or order-placement code.
"""
from __future__ import annotations

import json
import math
import os
from typing import Any

MODE = "PAPER_ONLY_NO_ORDERS"
STATE_VERSION = 1


def _finite(value: Any, field: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be numeric") from None
    if not math.isfinite(result):
        raise ValueError(f"{field} must be finite")
    return result


def create_account(
    strategy_id: str,
    symbol: str,
    timeframe: str,
    starting_balance_usdt: float = 1000.0,
    notional_usdt: float = 10.0,
    fee_per_side: float = 0.0005,
    slippage_per_side: float = 0.0002,
) -> dict:
    """Create one isolated account for one strategy/config/symbol/timeframe."""
    if not strategy_id or not symbol or not timeframe:
        raise ValueError("strategy_id, symbol and timeframe are required")
    start = _finite(starting_balance_usdt, "starting_balance_usdt")
    notional = _finite(notional_usdt, "notional_usdt")
    fee = _finite(fee_per_side, "fee_per_side")
    slip = _finite(slippage_per_side, "slippage_per_side")
    if start <= 0 or notional <= 0 or fee < 0 or slip < 0 or slip >= 1:
        raise ValueError("Invalid account capital or cost parameters")
    return {
        "schema_version": STATE_VERSION,
        "mode": MODE,
        "strategy_id": strategy_id,
        "symbol": symbol,
        "timeframe": timeframe,
        "starting_balance_usdt": start,
        "balance_usdt": start,
        "realized_pnl_usdt": 0.0,
        "notional_usdt": notional,
        "fee_per_side": fee,
        "slippage_per_side": slip,
        "position": None,
        "trades": [],
        "last_processed_candle_ts": None,
    }


def validate_account(account: dict) -> None:
    if not isinstance(account, dict):
        raise ValueError("Account must be an object")
    if account.get("schema_version") != STATE_VERSION or account.get("mode") != MODE:
        raise ValueError("Unsupported account schema or non-paper mode")
    for key in ("strategy_id", "symbol", "timeframe", "starting_balance_usdt",
                "balance_usdt", "notional_usdt", "fee_per_side", "slippage_per_side",
                "trades"):
        if key not in account:
            raise ValueError(f"Account is missing {key}")
    if not isinstance(account["trades"], list):
        raise ValueError("Account trades must be a list")


def _adverse_fill(price: float, direction: str, is_entry: bool, slip: float) -> float:
    if direction == "LONG":
        return price * (1.0 + slip if is_entry else 1.0 - slip)
    return price * (1.0 - slip if is_entry else 1.0 + slip)


def open_position(
    account: dict,
    direction: str,
    timestamp_ms: int,
    raw_entry: float,
    stop: float,
    target: float | None = None,
    metadata: dict | None = None,
) -> dict | None:
    """Open at a strategy-supplied next-candle price; return None if occupied."""
    validate_account(account)
    if account["position"] is not None:
        return None
    direction = str(direction).upper()
    if direction not in ("LONG", "SHORT"):
        raise ValueError("direction must be LONG or SHORT")
    raw = _finite(raw_entry, "raw_entry")
    stop = _finite(stop, "stop")
    target = None if target is None else _finite(target, "target")
    if raw <= 0:
        raise ValueError("raw_entry must be positive")
    slip = float(account["slippage_per_side"])
    entry = _adverse_fill(raw, direction, True, slip)
    if direction == "LONG":
        if stop >= entry or (target is not None and target <= entry):
            raise ValueError("LONG requires stop < entry and target > entry")
    else:
        if stop <= entry or (target is not None and target >= entry):
            raise ValueError("SHORT requires stop > entry and target < entry")
    quantity = float(account["notional_usdt"]) / entry
    risk_distance = abs(entry - stop)
    risk_usdt = risk_distance * quantity
    entry_fee = entry * quantity * float(account["fee_per_side"])
    account["position"] = {
        "direction": direction,
        "entry_ts": int(timestamp_ms),
        "entry_price": entry,
        "raw_entry_price": raw,
        "quantity": quantity,
        "notional_usdt": entry * quantity,
        "stop": stop,
        "target": target,
        "risk_distance": risk_distance,
        "risk_usdt": risk_usdt,
        "entry_fee_usdt": entry_fee,
        "funding_usdt": 0.0,
        "last_funding_ts": int(timestamp_ms),
        "metadata": dict(metadata or {}),
    }
    return account["position"]


def apply_funding(account: dict, funding_ts: int, funding_rate: float) -> float:
    """Apply one actual funding settlement; positive rate means longs pay."""
    validate_account(account)
    pos = account.get("position")
    if pos is None:
        return 0.0
    ts = int(funding_ts)
    if ts <= int(pos["entry_ts"]) or ts <= int(pos["last_funding_ts"]):
        return 0.0
    rate = _finite(funding_rate, "funding_rate")
    notional = float(pos["notional_usdt"])
    cashflow = -notional * rate if pos["direction"] == "LONG" else notional * rate
    pos["funding_usdt"] += cashflow
    pos["last_funding_ts"] = ts
    return cashflow


def close_position(
    account: dict,
    raw_exit: float,
    timestamp_ms: int,
    reason: str,
) -> dict:
    validate_account(account)
    pos = account.get("position")
    if pos is None:
        raise ValueError("No open position")
    raw = _finite(raw_exit, "raw_exit")
    if raw <= 0:
        raise ValueError("raw_exit must be positive")
    direction = pos["direction"]
    exit_fill = _adverse_fill(raw, direction, False, float(account["slippage_per_side"]))
    qty = float(pos["quantity"])
    side = 1.0 if direction == "LONG" else -1.0
    gross = side * (exit_fill - float(pos["entry_price"])) * qty
    exit_fee = abs(exit_fill * qty) * float(account["fee_per_side"])
    fees = float(pos["entry_fee_usdt"]) + exit_fee
    net = gross - fees + float(pos["funding_usdt"])
    risk_usdt = float(pos["risk_usdt"])
    trade = {
        "strategy_id": account["strategy_id"],
        "symbol": account["symbol"],
        "timeframe": account["timeframe"],
        "direction": direction,
        "entry_ts": int(pos["entry_ts"]),
        "exit_ts": int(timestamp_ms),
        "entry_price": float(pos["entry_price"]),
        "exit_price": exit_fill,
        "quantity": qty,
        "notional_usdt": float(pos["notional_usdt"]),
        "stop": float(pos["stop"]),
        "target": pos["target"],
        "exit_reason": str(reason),
        "gross_pnl_usdt": gross,
        "fees_usdt": fees,
        "funding_usdt": float(pos["funding_usdt"]),
        "net_pnl_usdt": net,
        "net_r": net / risk_usdt if risk_usdt > 0 else None,
        "balance_after_usdt": float(account["balance_usdt"]) + net,
        "metadata": dict(pos.get("metadata") or {}),
    }
    account["balance_usdt"] = trade["balance_after_usdt"]
    account["realized_pnl_usdt"] += net
    account["trades"].append(trade)
    account["position"] = None
    return trade


def settle_candle(account: dict, candle: dict) -> dict | None:
    """Settle one OHLC candle. Stop wins same-candle ambiguity; gaps fill at open."""
    validate_account(account)
    ts = int(candle["ts"])
    op = _finite(candle["open"], "candle.open")
    hi = _finite(candle["high"], "candle.high")
    lo = _finite(candle["low"], "candle.low")
    cl = _finite(candle["close"], "candle.close")
    if min(op, hi, lo, cl) <= 0 or hi < max(op, lo, cl) or lo > min(op, hi, cl):
        raise ValueError("Invalid OHLC candle")
    last = account.get("last_processed_candle_ts")
    if last is not None and ts <= int(last):
        raise ValueError("Candles must be processed once in strictly increasing order")
    account["last_processed_candle_ts"] = ts
    pos = account.get("position")
    if pos is None:
        return None
    direction = pos["direction"]
    stop = float(pos["stop"])
    target = pos["target"]
    if direction == "LONG":
        stop_hit = lo <= stop
        target_hit = target is not None and hi >= float(target)
        gap_stop = op <= stop
    else:
        stop_hit = hi >= stop
        target_hit = target is not None and lo <= float(target)
        gap_stop = op >= stop
    if stop_hit:
        raw_exit = op if gap_stop else stop
        return close_position(account, raw_exit, ts, "STOP_GAP" if gap_stop else "STOP")
    if target_hit:
        return close_position(account, float(target), ts, "TARGET")
    return None


def mark_to_market(account: dict, mark_price: float) -> dict:
    validate_account(account)
    mark = _finite(mark_price, "mark_price")
    if mark <= 0:
        raise ValueError("mark_price must be positive")
    pos = account.get("position")
    unrealized = 0.0
    if pos is not None:
        direction = pos["direction"]
        exit_fill = _adverse_fill(mark, direction, False, float(account["slippage_per_side"]))
        side = 1.0 if direction == "LONG" else -1.0
        qty = float(pos["quantity"])
        gross = side * (exit_fill - float(pos["entry_price"])) * qty
        exit_fee = abs(exit_fill * qty) * float(account["fee_per_side"])
        unrealized = gross - float(pos["entry_fee_usdt"]) - exit_fee + float(pos["funding_usdt"])
    balance = float(account["balance_usdt"])
    return {
        "balance_usdt": balance,
        "realized_pnl_usdt": float(account["realized_pnl_usdt"]),
        "unrealized_pnl_usdt": unrealized,
        "equity_usdt": balance + unrealized,
        "open_positions": 1 if pos is not None else 0,
    }


def build_metrics(account: dict, mark_price: float | None = None) -> dict:
    validate_account(account)
    trades = account["trades"]
    wins = [t for t in trades if float(t["net_pnl_usdt"]) > 1e-12]
    losses = [t for t in trades if float(t["net_pnl_usdt"]) < -1e-12]
    draws = len(trades) - len(wins) - len(losses)
    gross_profit = sum(float(t["net_pnl_usdt"]) for t in wins)
    gross_loss = abs(sum(float(t["net_pnl_usdt"]) for t in losses))
    peak = float(account["starting_balance_usdt"])
    equity = peak
    max_dd = 0.0
    for trade in trades:
        equity = float(trade["balance_after_usdt"])
        peak = max(peak, equity)
        max_dd = max(max_dd, peak - equity)
    mtm = mark_to_market(account, mark_price) if mark_price is not None else {
        "balance_usdt": float(account["balance_usdt"]),
        "realized_pnl_usdt": float(account["realized_pnl_usdt"]),
        "unrealized_pnl_usdt": 0.0,
        "equity_usdt": float(account["balance_usdt"]),
        "open_positions": 1 if account.get("position") else 0,
    }
    decided = len(wins) + len(losses) + draws
    return {
        "strategy_id": account["strategy_id"],
        "symbol": account["symbol"],
        "timeframe": account["timeframe"],
        "mode": MODE,
        "starting_balance_usdt": float(account["starting_balance_usdt"]),
        **mtm,
        "closed_trades": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "draws": draws,
        "win_rate_pct": 100.0 * len(wins) / decided if decided else None,
        "profit_factor": gross_profit / gross_loss if gross_loss else (None if not gross_profit else "INF"),
        "net_pnl_usdt": float(account["realized_pnl_usdt"]),
        "max_drawdown_usdt": max_dd,
        "open_position": account.get("position"),
        "pending_signal": None,
    }


def load_state(path: str, expected_accounts: dict[str, dict]) -> dict:
    """Load state without resetting mismatched/corrupt accounts."""
    if not os.path.exists(path):
        return {"schema_version": STATE_VERSION, "mode": MODE, "accounts": expected_accounts}
    with open(path, "r", encoding="utf-8") as handle:
        state = json.load(handle)
    if state.get("schema_version") != STATE_VERSION or state.get("mode") != MODE:
        raise RuntimeError("Unexpected unified state schema; refusing to overwrite")
    if set(state.get("accounts", {})) != set(expected_accounts):
        raise RuntimeError("Account registry changed; refusing to reset or overwrite state")
    for account in state["accounts"].values():
        validate_account(account)
    return state


def save_state(path: str, state: dict) -> None:
    if state.get("schema_version") != STATE_VERSION or state.get("mode") != MODE:
        raise ValueError("Refusing to save non-paper or unsupported state")
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\\n")
    os.replace(temp, path)
