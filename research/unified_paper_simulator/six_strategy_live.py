"""Incremental forward PAPER adapter for the six frozen strategy families.

Uses the audited source indicators, signal rules, exits, fills, costs and funding
math. Each strategy retains one shared portfolio across the full 5-symbol x
(1H,4H) universe, including its original shared 15-entry UTC daily cap.
"""
from __future__ import annotations

import json
import os
from collections import defaultdict
from datetime import datetime, timezone
from typing import Callable

from . import six_strategy_source as source
from .okx_public_data import fetch_latest_confirmed_candles, fetch_funding, fetch_ticker, fetch_candles
from .live_state import MODE

STATE_VERSION = 1
WARMUP_BARS = 260


def _fresh_state() -> dict:
    return {
        "schema_version": STATE_VERSION,
        "mode": MODE,
        "strategy_id": "SIX_STRATEGY_FAMILY",
        "accounts": {
            name: {
                "balance": source.START_BALANCE,
                "trades": [],
                "open": {},
                "pending_entry": {},
                "pending_exit": [],
                "daily_entries": {},
                "cursors": {},
            } for name in source.STRATEGIES
        },
    }


def load_state(path: str) -> dict:
    if not os.path.exists(path):
        return _fresh_state()
    with open(path, "r", encoding="utf-8") as handle:
        state = json.load(handle)
    if (state.get("schema_version") != STATE_VERSION or state.get("mode") != MODE
            or state.get("strategy_id") != "SIX_STRATEGY_FAMILY"
            or set(state.get("accounts", {})) != set(source.STRATEGIES)):
        raise ValueError("Six-strategy live state mismatch; refusing account reset")
    for name, account in state["accounts"].items():
        if (not isinstance(account.get("trades"), list)
                or float(account.get("balance", -1)) <= 0
                or set(account.get("cursors", {})) - {
                    f"{symbol}|{tf}" for symbol in source.SYMBOLS for tf in source.TIMEFRAMES
                }):
            raise ValueError(f"Invalid persisted six-strategy account: {name}")
    return state


def save_state(path: str, state: dict) -> None:
    if state.get("mode") != MODE or state.get("schema_version") != STATE_VERSION:
        raise ValueError("Refusing to persist non-PAPER six-strategy state")
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    os.replace(tmp, path)


def _bars(rows: list[dict]) -> list[dict]:
    out = [{
        "ts": int(x["ts"]), "o": float(x["open"]), "h": float(x["high"]),
        "l": float(x["low"]), "c": float(x["close"]),
        "v": float(x["volume_quote"]),
    } for x in rows]
    if len(out) < 220:
        raise RuntimeError("Six-strategy monitor requires at least 220 confirmed candles")
    if any(x["v"] <= 0 for x in out):
        raise RuntimeError("Non-positive quote volume; refusing six-strategy cycle")
    if len({x["ts"] for x in out}) != len(out):
        raise RuntimeError("Duplicate six-strategy candle timestamps")
    return out


def _cross_maps(data: dict) -> dict:
    result = {}
    for timeframe in source.TIMEFRAMES:
        timestamp_sets = [
            {int(bar["ts"]) for bar in data[(symbol, timeframe)]["bars"]}
            for symbol in source.SYMBOLS
        ]
        if any(stamps != timestamp_sets[0] for stamps in timestamp_sets[1:]):
            raise RuntimeError(f"Cross-sectional candle alignment mismatch for {timeframe}")
        per_symbol = {
            symbol: {int(bar["ts"]): i for i, bar in enumerate(data[(symbol, timeframe)]["bars"])}
            for symbol in source.SYMBOLS
        }
        common = set.intersection(*(set(x) for x in per_symbol.values()))
        by_time = {}
        for ts in common:
            ranked = []
            for symbol in source.SYMBOLS:
                i = per_symbol[symbol][ts]
                ind = data[(symbol, timeframe)]["ind"]
                r20, r60 = ind["ret20"][i], ind["ret60"][i]
                if r20 is not None and r60 is not None:
                    ranked.append((symbol, float(r20), float(r60)))
            ranked.sort(key=lambda x: (-x[1], x[0]))
            count = len(ranked)
            by_time[ts] = {
                item[0]: {"rank": rank, "ret20": item[1], "ret60": item[2], "count": count}
                for rank, item in enumerate(ranked, 1)
            }
        result[timeframe] = by_time
    return result


def _account_metrics(strategy: str, account: dict, data: dict,
                     marks: dict, funding_by_symbol: dict) -> dict:
    trades = account["trades"]
    wins = [x for x in trades if float(x["net_pnl_usdt"]) > 1e-12]
    losses = [x for x in trades if float(x["net_pnl_usdt"]) < -1e-12]
    gross_profit = sum(float(x["net_pnl_usdt"]) for x in wins)
    gross_loss = abs(sum(float(x["net_pnl_usdt"]) for x in losses))
    unrealized = 0.0
    open_rows = []
    for key, pos in account["open"].items():
        symbol, timeframe = key.split("|")
        mark = float(marks[symbol])
        direction = 1 if pos["direction"] == "LONG" else -1
        exit_fill = mark * (1 - source.SLIPPAGE if direction == 1 else 1 + source.SLIPPAGE)
        gross = direction * (exit_fill - float(pos["entry_fill"])) * float(pos["qty"])
        fee = float(pos["entry_fee"]) + exit_fill * float(pos["qty"]) * source.FEE
        funding_pnl, funding_count = source.funding_cash(
            funding_by_symbol[symbol], int(pos["entry_ts"]), int(marks[symbol + "|ts"]),
            pos["direction"]
        )
        pnl = gross + funding_pnl - fee
        unrealized += pnl
        open_rows.append({
            "symbol": symbol, "timeframe": timeframe, "direction": pos["direction"],
            "entry_ts": int(pos["entry_ts"]), "entry_fill": float(pos["entry_fill"]),
            "mark_price": mark, "unrealized_net_pnl_usdt": round(pnl, 10),
            "funding_settlements": funding_count,
        })
    balance = float(account["balance"])
    peak = float(source.START_BALANCE)
    max_dd = 0.0
    for trade in sorted(trades, key=lambda x: x["exit_time_utc"]):
        after = float(trade["balance_after_usdt"])
        peak = max(peak, after)
        max_dd = max(max_dd, peak - after)
    return {
        "strategy_id": strategy,
        "account_scope": "ONE_SHARED_PORTFOLIO_5_SYMBOLS_X_1H_4H",
        "mode": MODE,
        "starting_balance_usdt": source.START_BALANCE,
        "balance_usdt": round(balance, 10),
        "realized_pnl_usdt": round(balance - source.START_BALANCE, 10),
        "unrealized_pnl_usdt_estimate": round(unrealized, 10),
        "equity_estimate_usdt": round(balance + unrealized, 10),
        "closed_trades": len(trades), "wins": len(wins), "losses": len(losses),
        "draws": len(trades) - len(wins) - len(losses),
        "win_rate_pct": round(100 * len(wins) / len(trades), 4) if trades else None,
        "profit_factor": round(gross_profit / gross_loss, 6) if gross_loss else
                         ("INF" if gross_profit else None),
        "max_drawdown_usdt": round(max_dd, 10),
        "open_positions": open_rows,
        "pending_entries": len(account["pending_entry"]),
        "daily_entry_cap": source.DAILY_ENTRY_CAP,
        "trades": trades,
    }


def run_live_cycle(state_path: str, *,
                   candle_fetcher: Callable = fetch_latest_confirmed_candles,
                   funding_fetcher: Callable = fetch_funding,
                   ticker_fetcher: Callable = fetch_ticker,
                   history_fetcher: Callable = fetch_candles) -> dict:
    state = load_state(state_path)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    oldest_by_timeframe = {}
    for timeframe in source.TIMEFRAMES:
        saved = [int(value) for account in state["accounts"].values()
                 for key, value in account.get("cursors", {}).items()
                 if key.endswith("|" + timeframe)]
        if saved:
            oldest_by_timeframe[timeframe] = min(saved)
    data = {}
    raw_latest = {}
    for symbol in source.SYMBOLS:
        for timeframe, interval in source.TIMEFRAMES.items():
            rows = candle_fetcher(symbol, timeframe, price_type="trade", limit=WARMUP_BARS)
            key = symbol + "|" + timeframe
            oldest_cursor = oldest_by_timeframe.get(timeframe)
            if oldest_cursor is not None and not any(int(row["ts"]) == oldest_cursor for row in rows):
                start_ms = max(0, oldest_cursor - WARMUP_BARS * interval)
                end_ms = now_ms - (now_ms % interval)
                rows = history_fetcher(symbol, timeframe, start_ms, end_ms, price_type="trade")
                if not any(int(row["ts"]) == oldest_cursor for row in rows):
                    raise RuntimeError(f"Historical candles do not cover six-strategy cursor: {key}")
            bars = _bars(rows)
            timestamps = [int(x["ts"]) for x in bars]
            if any(b - a != interval for a, b in zip(timestamps, timestamps[1:])):
                raise RuntimeError(f"Gap in {symbol} {timeframe}; cycle aborted")
            raw_latest[(symbol, timeframe)] = rows
            data[(symbol, timeframe)] = {"bars": bars, "ind": source.indicators(bars)}
    cross = _cross_maps(data)

    funding_by_symbol = {}
    for symbol in source.SYMBOLS:
        oldest = [
            int(pos["entry_ts"])
            for account in state["accounts"].values()
            for key, pos in account["open"].items()
            if key.split("|")[0] == symbol
        ]
        start = min(oldest) - 1 if oldest else max(
            0, now_ms - max(source.TIMEFRAMES.values()) * WARMUP_BARS
        )
        rows = funding_fetcher(symbol, start, now_ms)
        funding = sorted((int(x["ts"]), float(x["rate"])) for x in rows)
        if not funding:
            raise RuntimeError(f"Missing public funding data for {symbol}; cycle aborted")
        if any(b[0] - a[0] > 10 * 60 * 60 * 1000 for a, b in zip(funding, funding[1:])):
            raise RuntimeError(f"Funding history gap for {symbol}; cycle aborted")
        funding_by_symbol[symbol] = funding

    initialized = 0
    processed = 0
    per_strategy_processed = {}
    # Pre-fetch all marks before mutating accounts.
    marks = {}
    for symbol in source.SYMBOLS:
        quote = ticker_fetcher(symbol, price_type="mark")
        marks[symbol] = float(quote["price"])
        marks[symbol + "|ts"] = int(quote["ts"])

    for strategy, account in state["accounts"].items():
        events = []
        for (symbol, timeframe), item in data.items():
            key = symbol + "|" + timeframe
            latest = int(item["bars"][-1]["ts"])
            cursor = account["cursors"].get(key)
            if cursor is None:
                account["cursors"][key] = latest
                initialized += 1
                continue
            matches = [i for i, bar in enumerate(item["bars"]) if int(bar["ts"]) == int(cursor)]
            if not matches:
                raise RuntimeError(f"Cursor outside retained candles for {strategy} {key}; refusing replay")
            for i in range(matches[-1] + 1, len(item["bars"])):
                events.append((int(item["bars"][i]["ts"]), symbol, timeframe, i))
        events.sort(key=lambda x: (x[0], x[1], x[2]))
        count = 0
        daily = account["daily_entries"]
        pending_exits = set(account["pending_exit"])
        for ts, symbol, timeframe, i in events:
            key = symbol + "|" + timeframe
            bars = data[(symbol, timeframe)]["bars"]
            ind = data[(symbol, timeframe)]["ind"]
            candle = bars[i]
            step = source.TIMEFRAMES[timeframe]
            if key in account["open"] and key in pending_exits:
                pos = account["open"].pop(key)
                source.close_position(account, (symbol, timeframe), pos, candle["o"],
                                      ts, "RULE_EXIT_NEXT_OPEN", funding_by_symbol[symbol])
                pending_exits.discard(key)

            pending = account["pending_entry"].get(key)
            if pending and int(pending["signal_ts"]) + step == ts and key not in account["open"]:
                day = datetime.fromtimestamp(ts / 1000, timezone.utc).date().isoformat()
                used = int(daily.get(day, 0))
                if used < source.DAILY_ENTRY_CAP:
                    sig = pending["signal"]
                    direction = sig["direction"]
                    entry = candle["o"] * (1 + source.SLIPPAGE if direction == "LONG" else 1 - source.SLIPPAGE)
                    risk = float(sig["atr"]) * float(sig["stop_mult"])
                    if entry > 0 and risk > 0:
                        stop = entry - risk if direction == "LONG" else entry + risk
                        target = None
                        if sig["target_r"] is not None:
                            target = entry + risk * float(sig["target_r"]) * (1 if direction == "LONG" else -1)
                        account["open"][key] = {
                            "strategy": strategy, "direction": direction, "entry_ts": ts,
                            "entry_fill": entry, "qty": source.NOTIONAL / entry,
                            "stop": stop, "target": target, "risk_distance": risk,
                            "entry_fee": source.NOTIONAL * source.FEE,
                            "exit_kind": sig["exit_kind"], "exit_period": sig.get("exit_period", 0),
                        }
                        daily[day] = used + 1
                account["pending_entry"].pop(key, None)

            if key in account["open"]:
                pos = account["open"][key]
                direction = pos["direction"]
                stop_hit = candle["l"] <= pos["stop"] if direction == "LONG" else candle["h"] >= pos["stop"]
                target_hit = (pos["target"] is not None and
                              (candle["h"] >= pos["target"] if direction == "LONG" else candle["l"] <= pos["target"]))
                if stop_hit:
                    raw = min(candle["o"], pos["stop"]) if direction == "LONG" else max(candle["o"], pos["stop"])
                    source.close_position(account, (symbol, timeframe), pos, raw, ts + step,
                                          "STOP_FIRST" if target_hit else "STOP", funding_by_symbol[symbol])
                    del account["open"][key]
                elif target_hit:
                    source.close_position(account, (symbol, timeframe), pos, pos["target"], ts + step,
                                          "TARGET", funding_by_symbol[symbol])
                    del account["open"][key]

            cross_item = cross.get(timeframe, {}).get(ts, {}).get(symbol)
            if key in account["open"]:
                if source.should_exit(strategy, account["open"][key], bars, ind, i, cross_item):
                    pending_exits.add(key)
            elif key not in account["pending_entry"]:
                sig = source.make_signal(strategy, bars, ind, i, cross_item)
                if sig:
                    account["pending_entry"][key] = {"signal_ts": ts, "signal": sig}

            account["cursors"][key] = ts
            count += 1
        account["pending_exit"] = sorted(pending_exits)
        # Prune old daily counters only after they can no longer affect future entry caps.
        current_day = datetime.now(timezone.utc).date().isoformat()
        account["daily_entries"] = {k: v for k, v in daily.items() if k >= current_day}
        processed += count
        per_strategy_processed[strategy] = count

    account_reports = {
        name: _account_metrics(name, account, data, marks, funding_by_symbol)
        for name, account in state["accounts"].items()
    }
    total_closed = sum(x["closed_trades"] for x in account_reports.values())
    report = {
        "schema_version": 1, "mode": MODE,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "status": "WARMUP_ONLY" if initialized and processed == 0 else "LIVE_INCREMENTAL_PAPER",
        "initialized_cursors": initialized,
        "new_closed_candles_processed": processed,
        "processed_by_strategy": per_strategy_processed,
        "account_count": len(account_reports),
        "starting_balance_per_strategy_usdt": source.START_BALANCE,
        "notional_per_trade_usdt": source.NOTIONAL,
        "fee_per_side_pct": source.FEE * 100,
        "slippage_per_side_pct": source.SLIPPAGE * 100,
        "daily_entry_cap_per_strategy": source.DAILY_ENTRY_CAP,
        "closed_trades": total_closed,
        "accounts": account_reports,
        "safety": {"real_orders": False, "private_credentials": False, "telegram": False},
    }
    save_state(state_path, state)
    return report
