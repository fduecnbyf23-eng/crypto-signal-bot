"""Incremental forward PAPER monitor for the recovered MFI/OBV study.

Runs BASELINE, MFI-confirmed and OBV-confirmed variants independently across
SPOT/SWAP, five symbols and 15m/1H/4H. Entry/exit timing, signal filters,
volume semantics, stop/target and costs follow the frozen source replay.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Callable

from . import mfi_obv_source as source
from .okx_public_data import fetch_latest_confirmed_candles, fetch_candles, fetch_funding
from .live_state import MODE

STATE_VERSION = 1
WARMUP_BARS = 260
VARIANTS = ("BASELINE", "MFI", "OBV")
MARKETS = ("SPOT", "SWAP")


def _account_id(market: str, symbol: str, timeframe: str, variant: str) -> str:
    return "|".join((market, symbol, timeframe, variant))


def _fresh_state() -> dict:
    accounts = {}
    for market in MARKETS:
        for symbol in source.SYMBOLS:
            for timeframe in source.TIMEFRAMES:
                for variant in VARIANTS:
                    accounts[_account_id(market, symbol, timeframe, variant)] = {
                        "market": market, "symbol": symbol, "timeframe": timeframe,
                        "variant": variant, "balance": 1000.0, "trades": [],
                        "position": None, "daily_entries": {}, "cursor": None,
                    }
    return {
        "schema_version": STATE_VERSION, "mode": MODE,
        "strategy_id": "MFI_OBV_90_ACCOUNTS", "accounts": accounts,
    }


def load_state(path: str) -> dict:
    if not os.path.exists(path):
        return _fresh_state()
    with open(path, "r", encoding="utf-8") as handle:
        state = json.load(handle)
    expected = set(_fresh_state()["accounts"])
    if (state.get("schema_version") != STATE_VERSION or state.get("mode") != MODE
            or state.get("strategy_id") != "MFI_OBV_90_ACCOUNTS"
            or set(state.get("accounts", {})) != expected):
        raise ValueError("MFI/OBV live state mismatch; refusing account reset")
    for key, account in state["accounts"].items():
        if (not isinstance(account.get("trades"), list)
                or float(account.get("balance", -1)) <= 0
                or account.get("market") not in MARKETS
                or account.get("variant") not in VARIANTS):
            raise ValueError(f"Invalid MFI/OBV account state: {key}")
    return state


def save_state(path: str, state: dict) -> None:
    if state.get("mode") != MODE or state.get("schema_version") != STATE_VERSION:
        raise ValueError("Refusing to save non-PAPER MFI/OBV state")
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    os.replace(tmp, path)


def _bars(rows: list[dict], market: str) -> list[dict]:
    volume_key = "volume" if market == "SPOT" else "volume_currency"
    out = [{
        "ts": int(x["ts"]), "o": float(x["open"]), "h": float(x["high"]),
        "l": float(x["low"]), "c": float(x["close"]), "v": float(x[volume_key]),
    } for x in rows]
    if len(out) < 120:
        raise RuntimeError("MFI/OBV monitor requires at least 120 confirmed candles")
    if any(x["v"] <= 0 for x in out):
        raise RuntimeError(f"Non-positive {volume_key} volume for {market}; cycle aborted")
    if len({x["ts"] for x in out}) != len(out):
        raise RuntimeError("Duplicate MFI/OBV candle timestamps")
    return out


def _funding_pnl(funding: list[tuple[int, float]], entry_ts: int,
                 exit_ts: int, market: str, direction: str) -> tuple[float, int]:
    if market == "SPOT":
        return 0.0, 0
    rates = [rate for ts, rate in funding if entry_ts < ts <= exit_ts]
    sign = 1 if direction == "LONG" else -1
    return sign * sum(rates), len(rates)


def _close(account: dict, pos: dict, raw_exit: float, exit_ts: int,
           reason: str, funding: list[tuple[int, float]]) -> None:
    direction = 1 if pos["direction"] == "LONG" else -1
    gross = direction * (raw_exit - pos["entry"]) / pos["entry"]
    funding_return, funding_count = _funding_pnl(
        funding, int(pos["entry_ts"]), exit_ts, account["market"], pos["direction"]
    )
    net_return = gross - 2 * (source.FEE_SIDE + source.SLIPPAGE_SIDE) - funding_return
    net_r = net_return / (float(pos["risk"]) / float(pos["entry"]))
    pnl = 10.0 * net_return
    account["balance"] = float(account["balance"]) + pnl
    account["trades"].append({
        "variant": account["variant"], "market": account["market"],
        "symbol": account["symbol"], "timeframe": account["timeframe"],
        "direction": pos["direction"], "entry_time_ms": int(pos["entry_ts"]),
        "exit_time_ms": int(exit_ts), "entry_price": float(pos["entry"]),
        "exit_price": float(raw_exit), "exit_reason": reason,
        "net_return_pct": net_return * 100, "net_R": net_r,
        "estimated_net_pnl_usdt": pnl, "funding_settlements": funding_count,
        "status": "CLOSED", "balance_after_usdt": float(account["balance"]),
    })
    account["position"] = None


def _process_candle(account: dict, bars: list[dict], signals: list,
                    i: int, funding: list[tuple[int, float]], interval: int) -> None:
    candle = bars[i]
    was_open = account["position"] is not None
    # Existing position exits are checked before any fresh signal. A signal on
    # the prior bar is not reused on the candle that closes an older position.
    if was_open:
        pos = account["position"]
        d = pos["direction"]
        stop_hit = candle["l"] <= pos["stop"] if d == "LONG" else candle["h"] >= pos["stop"]
        target_hit = candle["h"] >= pos["target"] if d == "LONG" else candle["l"] <= pos["target"]
        if stop_hit:
            raw = min(candle["o"], pos["stop"]) if d == "LONG" else max(candle["o"], pos["stop"])
            _close(account, pos, raw, int(candle["ts"]) + interval,
                   "STOP_FIRST" if target_hit else "STOP", funding)
        elif target_hit:
            _close(account, pos, pos["target"], int(candle["ts"]) + interval, "TARGET", funding)
        return

    # Frozen replay enters at the next candle open after a confirmed signal.
    signal_index = i - 1
    sig = signals[signal_index] if 0 <= signal_index < len(signals) else None
    if sig is None:
        return
    variant = account["variant"]
    if variant == "MFI" and not sig["mfi_ok"]:
        return
    if variant == "OBV" and not sig["obv_ok"]:
        return
    entry_ts = int(candle["ts"])
    day = datetime.fromtimestamp(entry_ts / 1000, timezone.utc).date().isoformat()
    if int(account["daily_entries"].get(day, 0)) >= source.MAX_DAILY:
        return
    entry = float(candle["o"])
    risk = float(sig["atr"]) * source.STOP_ATR
    if entry <= 0 or risk <= 0:
        return
    d = 1 if sig["direction"] == "LONG" else -1
    stop = entry - d * risk
    target = entry + d * risk * source.TARGET_R
    account["position"] = {
        "direction": sig["direction"], "entry": entry, "entry_ts": entry_ts,
        "risk": risk, "stop": stop, "target": target,
    }
    account["daily_entries"][day] = int(account["daily_entries"].get(day, 0)) + 1
    # Source replay checks the entry candle's full range immediately.
    pos = account["position"]
    stop_hit = candle["l"] <= stop if d == 1 else candle["h"] >= stop
    target_hit = candle["h"] >= target if d == 1 else candle["l"] <= target
    if stop_hit:
        raw = min(candle["o"], stop) if d == 1 else max(candle["o"], stop)
        _close(account, pos, raw, entry_ts + interval,
               "STOP_FIRST" if target_hit else "STOP", funding)
    elif target_hit:
        _close(account, pos, target, entry_ts + interval, "TARGET", funding)


def _metrics(account: dict, bars: list[dict], funding: list[tuple[int, float]]) -> dict:
    trades = account["trades"]
    wins = [x for x in trades if x["estimated_net_pnl_usdt"] > 1e-12]
    losses = [x for x in trades if x["estimated_net_pnl_usdt"] < -1e-12]
    gp = sum(x["estimated_net_pnl_usdt"] for x in wins)
    gl = abs(sum(x["estimated_net_pnl_usdt"] for x in losses))
    unreal = 0.0
    open_row = None
    pos = account["position"]
    if pos is not None:
        last = bars[-1]
        direction = 1 if pos["direction"] == "LONG" else -1
        gross = direction * (float(last["c"]) - float(pos["entry"])) / float(pos["entry"])
        funding_return, funding_count = _funding_pnl(
            funding, int(pos["entry_ts"]), int(last["ts"]) + source.TIMEFRAMES[account["timeframe"]],
            account["market"], pos["direction"]
        )
        net_return = gross - 2 * (source.FEE_SIDE + source.SLIPPAGE_SIDE) - funding_return
        unreal = 10.0 * net_return
        open_row = {
            "direction": pos["direction"], "entry_price": pos["entry"],
            "entry_time_ms": pos["entry_ts"], "mark_close": last["c"],
            "unrealized_net_pnl_usdt_estimate": unreal,
            "funding_settlements": funding_count,
        }
    balance = float(account["balance"])
    peak = 1000.0
    max_dd = 0.0
    for trade in trades:
        after = float(trade["balance_after_usdt"])
        peak = max(peak, after)
        max_dd = max(max_dd, peak - after)
    closed = len(trades)
    return {
        "market": account["market"], "symbol": account["symbol"],
        "timeframe": account["timeframe"], "variant": account["variant"],
        "mode": MODE, "starting_balance_usdt": 1000.0,
        "notional_per_trade_usdt": 10.0,
        "balance_usdt": round(balance, 10),
        "realized_pnl_usdt": round(balance - 1000.0, 10),
        "unrealized_pnl_usdt_estimate": round(unreal, 10),
        "equity_estimate_usdt": round(balance + unreal, 10),
        "closed_trades": closed, "open_trades": int(pos is not None),
        "wins": len(wins), "losses": len(losses), "draws": closed-len(wins)-len(losses),
        "win_rate_pct": round(100*len(wins)/closed, 4) if closed else None,
        "profit_factor": round(gp/gl, 6) if gl else ("INF" if gp else None),
        "max_drawdown_usdt": round(max_dd, 10),
        "daily_entry_cap": source.MAX_DAILY,
        "open_position": open_row, "trades": trades,
    }


def _fetch_candles_for_accounts(instrument: str, timeframe: str, interval: int,
                                accounts: list[dict], now_ms: int, *,
                                candle_fetcher: Callable,
                                history_fetcher: Callable) -> list[dict]:
    """Fetch enough history to resume every account without skipping candles."""
    cursors = [int(a["cursor"]) for a in accounts if a.get("cursor") is not None]
    if not cursors:
        return candle_fetcher(
            instrument, timeframe, price_type="trade", limit=WARMUP_BARS
        )
    start_ms = max(0, min(cursors) - WARMUP_BARS * interval)
    end_ms = now_ms - (now_ms % interval)
    if end_ms <= start_ms:
        raise RuntimeError(f"Invalid MFI/OBV recovery range for {instrument} {timeframe}")
    rows = history_fetcher(
        instrument, timeframe, start_ms, end_ms, price_type="trade"
    )
    if not rows or not any(int(row["ts"]) == min(cursors) for row in rows):
        raise RuntimeError(
            f"Historical candles do not cover persisted MFI/OBV cursor: "
            f"{instrument} {timeframe}; refusing replay"
        )
    return rows


def run_live_cycle(state_path: str, *,
                   candle_fetcher: Callable = fetch_latest_confirmed_candles,
                   history_fetcher: Callable = fetch_candles,
                   funding_fetcher: Callable = fetch_funding) -> dict:
    state = load_state(state_path)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    data = {}
    for market in MARKETS:
        for symbol in source.SYMBOLS:
            instrument = symbol if market == "SPOT" else symbol + "-SWAP"
            for timeframe, interval in source.TIMEFRAMES.items():
                matching_accounts = [
                    account for account in state["accounts"].values()
                    if account["market"] == market and account["symbol"] == symbol
                    and account["timeframe"] == timeframe
                ]
                rows = _fetch_candles_for_accounts(
                    instrument, timeframe, interval, matching_accounts, now_ms,
                    candle_fetcher=candle_fetcher, history_fetcher=history_fetcher,
                )
                bars = _bars(rows, market)
                if any(int(b["ts"])-int(a["ts"]) != interval for a,b in zip(bars,bars[1:])):
                    raise RuntimeError(f"Candle gap in {market} {instrument} {timeframe}; cycle aborted")
                market_arg = "SPOT" if market == "SPOT" else "FUTURES"
                indicators = source.indicators(bars)
                signals = source.signals_for(bars, indicators, market_arg)
                data[(market, symbol, timeframe)] = {"bars": bars, "signals": signals}

    funding_by_symbol = {}
    for symbol in source.SYMBOLS:
        instrument = symbol + "-SWAP"
        open_entries = [
            int(account["position"]["entry_ts"])
            for account in state["accounts"].values()
            if account["market"] == "SWAP" and account["symbol"] == symbol
            and account.get("position") is not None
        ]
        saved_cursors = [
            int(account["cursor"]) for account in state["accounts"].values()
            if account["market"] == "SWAP" and account["symbol"] == symbol
            and account.get("cursor") is not None
        ]
        required_history = open_entries + saved_cursors
        start = min(required_history)-1 if required_history else max(
            0, now_ms - max(source.TIMEFRAMES.values()) * WARMUP_BARS
        )
        rows = funding_fetcher(instrument, start, now_ms)
        funding = sorted((int(x["ts"]), float(x["rate"])) for x in rows)
        if not funding:
            raise RuntimeError(f"Missing SWAP funding history for {instrument}; cycle aborted")
        if any(b[0]-a[0] > 10*60*60*1000 for a,b in zip(funding,funding[1:])):
            raise RuntimeError(f"Funding gap for {instrument}; cycle aborted")
        funding_by_symbol[symbol] = funding

    initialized = processed = 0
    account_reports = {}
    for key, account in state["accounts"].items():
        market, symbol, timeframe, variant = key.split("|")
        bars = data[(market, symbol, timeframe)]["bars"]
        signals = data[(market, symbol, timeframe)]["signals"]
        interval = source.TIMEFRAMES[timeframe]
        cursor = account.get("cursor")
        if cursor is None:
            account["cursor"] = int(bars[-1]["ts"])
            initialized += 1
        else:
            matches = [i for i,b in enumerate(bars) if int(b["ts"]) == int(cursor)]
            if not matches:
                raise RuntimeError(f"Persisted cursor outside retained candles: {key}; refusing replay")
            funding = funding_by_symbol[symbol] if market == "SWAP" else []
            for i in range(matches[-1]+1, len(bars)):
                _process_candle(account, bars, signals, i, funding, interval)
                account["cursor"] = int(bars[i]["ts"])
                processed += 1
        account["daily_entries"] = {
            day: count for day,count in account["daily_entries"].items()
            if day >= datetime.now(timezone.utc).date().isoformat()
        }
        funding = funding_by_symbol[symbol] if market == "SWAP" else []
        account_reports[key] = _metrics(account, bars, funding)

    total_closed = sum(x["closed_trades"] for x in account_reports.values())
    report = {
        "schema_version": 1, "mode": MODE,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "status": "WARMUP_ONLY" if initialized and processed == 0 else "LIVE_INCREMENTAL_PAPER",
        "initialized_accounts": initialized, "new_closed_candles_processed": processed,
        "account_count": len(account_reports), "closed_trades": total_closed,
        "starting_balance_per_account_usdt": 1000.0,
        "notional_per_trade_usdt": 10.0,
        "fee_per_side_pct": source.FEE_SIDE*100,
        "slippage_per_side_pct": source.SLIPPAGE_SIDE*100,
        "stop_atr": source.STOP_ATR, "target_R": source.TARGET_R,
        "accounts": account_reports,
        "safety": {"real_orders": False, "private_credentials": False, "telegram": False},
    }
    save_state(state_path, state)
    return report
