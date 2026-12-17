"""Faithful forward execution adapter for frozen chart-pattern candidates.

Mirrors the audited chart-pattern-research forward runner. Inputs are public
market data supplied by the outer runner; this module performs no networking.
Each strategy/scenario account owns independent per-symbol state and ledger.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .chart_patterns import BAR_MS, COST_SCENARIOS, FEE_PER_SIDE, ORDER_NOTIONAL_USDT, SYMBOLS, chart_pattern_signal_candidates


def fresh_chart_pattern_account(strategy_id: str, scenario: str) -> dict[str, Any]:
    if scenario not in COST_SCENARIOS:
        raise ValueError("scenario must be baseline or stress")
    return {
        "mode": "PAPER_ONLY_NO_ORDERS",
        "strategy_id": strategy_id,
        "scenario": scenario,
        "starting_balance_usdt": 1000.0,
        "balance_usdt": 1000.0,
        "realized_pnl_usdt": 0.0,
        "trades": [],
        "symbols": {
            symbol: {
                "last_processed_candle": None,
                "last_trigger_candle": None,
                "last_exit_ts": None,
                "position": None,
            }
            for symbol in SYMBOLS
        },
    }


def _fill(price: float, direction: str, is_entry: bool, slip: float) -> float:
    if is_entry:
        return price * (1.0 + slip if direction == "LONG" else 1.0 - slip)
    return price * (1.0 - slip if direction == "LONG" else 1.0 + slip)


def _funding(position: dict, funding_rows: list[dict], mark_bar: dict,
             candle_ts: int, bar_ms: int, exit_reason: str | None) -> None:
    if position is None:
        return
    gap_exit = exit_reason in ("STOP_GAP", "TARGET_GAP")
    for event in funding_rows:
        ts = int(event["ts"])
        if ts <= int(position["last_funding_time"]) or ts <= int(position["entry_ts"]):
            continue
        certain = ts <= candle_ts
        ambiguous = candle_ts < ts < candle_ts + bar_ms and not gap_exit
        if certain or ambiguous:
            side = 1.0 if position["direction"] == "LONG" else -1.0
            position["funding_usdt"] += (
                -side * float(position["quantity"]) * float(mark_bar["open"])
                * float(event["rate"])
            )
            position["last_funding_time"] = ts


def _close(account: dict, symbol: str, cfg: dict, position: dict,
           exit_raw: float, reason: str, exit_ts: int) -> dict:
    slip = COST_SCENARIOS[account["scenario"]]
    direction = position["direction"]
    exit_fill = _fill(float(exit_raw), direction, False, slip)
    qty = float(position["quantity"])
    side = 1.0 if direction == "LONG" else -1.0
    gross = side * (exit_fill - float(position["entry_fill"])) * qty
    exit_fee = abs(exit_fill * qty) * FEE_PER_SIDE
    fees = float(position["entry_fee"]) + exit_fee
    funding = float(position["funding_usdt"])
    net = gross - fees + funding
    account["balance_usdt"] += net
    account["realized_pnl_usdt"] += net
    trade = {
        "strategy_id": cfg["id"], "symbol": symbol, "timeframe": cfg["timeframe"],
        "pattern": cfg["pattern"], "price_basis": cfg["basis"],
        "scenario": account["scenario"], "direction": direction,
        "entry_ts": int(position["entry_ts"]), "exit_ts": int(exit_ts),
        "entry_price": position["entry_fill"], "exit_price": exit_fill,
        "quantity": qty, "notional_usdt": ORDER_NOTIONAL_USDT,
        "stop": position["stop"], "target": position["target"],
        "exit_reason": reason, "gross_pnl_usdt": gross, "fees_usdt": fees,
        "funding_usdt": funding, "net_pnl_usdt": net,
    }
    account["trades"].append(trade)
    return trade


def _exit_on_candle(position: dict, bar: dict) -> tuple[float | None, str | None]:
    direction = position["direction"]
    stop, target = float(position["stop"]), float(position["target"])
    op, hi, lo = float(bar["open"]), float(bar["high"]), float(bar["low"])
    if direction == "LONG":
        if op <= stop:
            return op, "STOP_GAP"
        if op >= target:
            return op, "TARGET_GAP"
        if lo <= stop and hi >= target:
            return stop, "STOP_BOTH_TOUCHED"
        if lo <= stop:
            return stop, "STOP"
        if hi >= target:
            return target, "TARGET"
    else:
        if op >= stop:
            return op, "STOP_GAP"
        if op <= target:
            return op, "TARGET_GAP"
        if hi >= stop and lo <= target:
            return stop, "STOP_BOTH_TOUCHED"
        if hi >= stop:
            return stop, "STOP"
        if lo <= target:
            return target, "TARGET"
    return None, None


def process_chart_pattern_account(
    account: dict, cfg: dict, symbol: str,
    signal_candles: list[dict], trigger_candles: list[dict],
    mark_trigger_candles: list[dict], funding_rows: list[dict],
    ticker: dict,
) -> None:
    """Process new 1m bars then latest closed signal candle exactly as source."""
    if account.get("mode") != "PAPER_ONLY_NO_ORDERS":
        raise ValueError("Refusing non-paper account")
    if symbol not in account["symbols"]:
        raise ValueError("Unknown symbol")
    if len(trigger_candles) != len(mark_trigger_candles) or [
        int(x["ts"]) for x in trigger_candles
    ] != [int(x["ts"]) for x in mark_trigger_candles]:
        raise ValueError("Trade/Mark 1m trigger alignment failure")
    if not signal_candles or not trigger_candles:
        raise ValueError("signal and trigger candles are required")
    book = account["symbols"][symbol]
    trigger_start = 0
    last_trigger = book["last_trigger_candle"]
    if last_trigger is None:
        trigger_start = len(trigger_candles)
        book["last_trigger_candle"] = int(trigger_candles[-1]["ts"])
    else:
        found = [i for i, b in enumerate(trigger_candles) if int(b["ts"]) == int(last_trigger)]
        if not found:
            if book["position"] is not None:
                raise ValueError("Last processed 1m trigger candle missing for open position; refusing state reset")
            # With no open position there are no missed exits to reconstruct.
            # Resume from the oldest available candle without replaying or
            # altering the account's trade history.
            trigger_start = 0
        else:
            trigger_start = found[-1] + 1

    position = book["position"]
    for i in range(trigger_start, len(trigger_candles)):
        bar, mark_bar = trigger_candles[i], mark_trigger_candles[i]
        bar_ts = int(bar["ts"])
        if position and bar_ts >= int(position["entry_ts"]):
            exit_raw, exit_reason = _exit_on_candle(position, bar)
            _funding(position, funding_rows, mark_bar, bar_ts, 60_000, exit_reason)
            if exit_raw is not None:
                _close(account, symbol, cfg, position, exit_raw, exit_reason, bar_ts)
                book["position"] = None
                book["last_exit_ts"] = bar_ts
                position = None
        book["last_trigger_candle"] = bar_ts

    last_done = book["last_processed_candle"]
    if last_done is None:
        latest_i = len(signal_candles) - 1
    else:
        matches = [i for i, b in enumerate(signal_candles) if int(b["ts"]) == int(last_done)]
        latest_i = len(signal_candles) - 1
        if not matches:
            # Signal candles only gate fresh entries; open positions and their
            # 1m exit cursors are managed independently. Resume at the latest
            # confirmed signal candle when an old 1H/4H candle ages out. The
            # freshness gate below prevents historical entry replay.
            pass
        elif latest_i <= matches[-1]:
            return
    book["last_processed_candle"] = int(signal_candles[latest_i]["ts"])
    candidates = chart_pattern_signal_candidates(signal_candles, cfg["timeframe"])
    signal = next((x for x in candidates.get(cfg["id"], [])
                   if int(x["signal_index"]) == latest_i), None)
    signal_close_ts = int(signal_candles[latest_i]["ts"]) + BAR_MS[cfg["timeframe"]]
    age_ms = int(ticker["ts"]) - signal_close_ts
    fresh = 0 <= age_ms <= 30 * 60 * 1000
    after_exit = book["last_exit_ts"] is None or signal_close_ts > int(book["last_exit_ts"])
    if signal and book["position"] is None and fresh and after_exit:
        raw_entry = float(ticker["price"])
        stop = float(signal["stop_reference"])
        direction = signal["direction"]
        risk = stop - raw_entry if direction == "SHORT" else raw_entry - stop
        if raw_entry > 0 and risk > 0:
            slip = COST_SCENARIOS[account["scenario"]]
            entry_fill = _fill(raw_entry, direction, True, slip)
            target = raw_entry - 2.0 * risk if direction == "SHORT" else raw_entry + 2.0 * risk
            qty = ORDER_NOTIONAL_USDT / entry_fill
            book["position"] = {
                "direction": direction, "entry_ts": int(ticker["ts"]),
                "entry_fill": entry_fill, "entry_reference_price": raw_entry,
                "quantity": qty, "stop": stop, "target": target,
                "entry_fee": abs(entry_fill * qty) * FEE_PER_SIDE,
                "funding_usdt": 0.0, "last_funding_time": int(ticker["ts"]),
            }


def chart_pattern_account_metrics(account: dict, mark_prices: dict[str, float]) -> dict:
    """Return balance, floating PnL and equity using source adverse close fills."""
    floating = 0.0
    open_positions = []
    slip = COST_SCENARIOS[account["scenario"]]
    for symbol, book in account["symbols"].items():
        pos = book["position"]
        if pos is None:
            continue
        if symbol not in mark_prices:
            raise ValueError(f"Missing current ticker for open position: {symbol}")
        current = float(mark_prices[symbol])
        side = 1.0 if pos["direction"] == "LONG" else -1.0
        close_fill = _fill(current, pos["direction"], False, slip)
        unreal = (
            side * (close_fill - float(pos["entry_fill"])) * float(pos["quantity"])
            - abs(close_fill * float(pos["quantity"])) * FEE_PER_SIDE
            + float(pos["funding_usdt"]) - float(pos["entry_fee"])
        )
        floating += unreal
        open_positions.append({
            "symbol": symbol, "direction": pos["direction"],
            "entry_price": float(pos["entry_fill"]), "current_price": current,
            "stop": float(pos["stop"]), "target": float(pos["target"]),
            "unrealized_pnl_usdt_estimate": unreal,
        })
    balance = float(account["balance_usdt"])
    return {
        "starting_balance_usdt": float(account["starting_balance_usdt"]),
        "balance_usdt": balance,
        "realized_pnl_usdt": float(account["realized_pnl_usdt"]),
        "unrealized_pnl_usdt_estimate": floating,
        "equity_estimate_usdt": balance + floating,
        "closed_trades": len(account["trades"]),
        "wins": sum(1 for t in account["trades"] if float(t["net_pnl_usdt"]) > 0),
        "losses": sum(1 for t in account["trades"] if float(t["net_pnl_usdt"]) < 0),
        "draws": sum(1 for t in account["trades"] if float(t["net_pnl_usdt"]) == 0),
        "open_positions": open_positions,
    }
