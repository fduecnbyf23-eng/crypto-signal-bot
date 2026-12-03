"""Incremental real-time PAPER monitor for the recovered EMA/MACD SHORT 4H family.

Only newly confirmed candles are processed. The first invocation performs indicator
warm-up and establishes cursors without creating trades. State is persisted by the
workflow between runs. Public OKX data only; no exchange orders or Telegram.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Callable

from . import ema_macd_runner as batch
from .adapters import ema_macd_short_4h_signal
from .live_state import MODE
from .okx_public_data import fetch_latest_confirmed_candles, fetch_funding, fetch_ticker

STATE_VERSION = 1
WARMUP_LIMIT = 260


def _fresh_state() -> dict:
    return {
        "schema_version": STATE_VERSION,
        "mode": MODE,
        "strategy_id": "EMA_MACD_SHORT_4H_BTC_ETH",
        "balance_usdt": batch.START_BALANCE_USDT,
        "realized_pnl_usdt": 0.0,
        "symbols": {
            symbol: {"last_processed_candle_ts": None, "position": None,
                     "pending_signal": None, "trades": []}
            for symbol in batch.SYMBOLS
        },
    }


def load_live_state(path: str) -> dict:
    if not os.path.exists(path):
        return _fresh_state()
    with open(path, "r", encoding="utf-8") as handle:
        state = json.load(handle)
    if (state.get("schema_version") != STATE_VERSION or state.get("mode") != MODE
            or state.get("strategy_id") != "EMA_MACD_SHORT_4H_BTC_ETH"
            or set(state.get("symbols", {})) != set(batch.SYMBOLS)):
        raise ValueError("EMA/MACD live state mismatch; refusing to reset PAPER accounts")
    for symbol, book in state["symbols"].items():
        if not isinstance(book.get("trades"), list):
            raise ValueError(f"Corrupt trade history for {symbol}")
    return state


def save_live_state(path: str, state: dict) -> None:
    if state.get("mode") != MODE or state.get("schema_version") != STATE_VERSION:
        raise ValueError("Refusing to save non-PAPER or unsupported state")
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    os.replace(tmp, path)


def _apply_incremental_funding(position: dict, records: list[dict], through_ts: int,
                                symbol: str) -> None:
    if not position:
        return
    last = int(position["last_funding_time"])
    relevant = sorted((x for x in records if last < int(x["ts"]) <= through_ts),
                      key=lambda x: int(x["ts"]))
    # Funding cadence on OKX USDT swaps is not assumed to be immutable at 8h:
    # apply only actual public settlement records and persist their timestamps.
    for item in relevant:
        ts = int(item["ts"])
        if ts <= last:
            continue
        position["funding_usdt"] += batch.NOTIONAL_USDT * float(item["rate"])
        position["last_funding_time"] = ts


def _process_new_bar(state: dict, symbol: str, candles: list[dict],
                     index: int, funding: list[dict]) -> None:
    book = state["symbols"][symbol]
    candle = candles[index]
    ts = int(candle["ts"])
    position = book["position"]
    pending = book["pending_signal"]

    if position:
        _apply_incremental_funding(position, funding, ts, symbol)

    # Next 4H open entry only; a signal is discarded if the immediately
    # following confirmed bar is no longer available (no delayed fill).
    if pending:
        if int(pending["signal_ts"]) + batch.INTERVAL_MS == ts and position is None:
            position = batch._entry(pending, candle)
            book["position"] = position
        book["pending_signal"] = None

    if position:
        high, low = float(candle["high"]), float(candle["low"])
        # Source-faithful ambiguity handling: stop is checked before target.
        if high >= float(position["stop"]):
            batch._close(state, book, symbol, position, float(position["stop"]), "STOP",
                         ts + batch.INTERVAL_MS)
            position = None
        elif low <= float(position["target"]):
            batch._close(state, book, symbol, position, float(position["target"]), "TARGET_2R",
                         ts + batch.INTERVAL_MS)
            position = None
        book["position"] = position

    if position is None and book["pending_signal"] is None:
        signal = ema_macd_short_4h_signal(candles, index)
        if signal:
            book["pending_signal"] = {
                "signal_ts": int(signal["signal_ts"]),
                "signal_close": float(signal["signal_close"]),
                "atr": float(signal["atr14"]),
            }
    book["last_processed_candle_ts"] = ts


def run_live_cycle(state_path: str, *,
                   candle_fetcher: Callable = fetch_latest_confirmed_candles,
                   funding_fetcher: Callable = fetch_funding,
                   ticker_fetcher: Callable = fetch_ticker) -> dict:
    """Process only unseen closed 4H candles; warm-up history never creates trades."""
    state = load_live_state(state_path)
    candles_by_symbol = {}
    initialized = []
    processed = 0
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)

    for symbol in batch.SYMBOLS:
        rows = candle_fetcher(symbol, "4H", price_type="trade", limit=WARMUP_LIMIT)
        candles = [{
            "ts": int(x["ts"]), "open": float(x["open"]), "high": float(x["high"]),
            "low": float(x["low"]), "close": float(x["close"]),
        } for x in rows]
        if len(candles) < 220:
            raise RuntimeError(f"Insufficient 4H warm-up candles for {symbol}")
        if any(b["ts"] - a["ts"] != batch.INTERVAL_MS for a, b in zip(candles, candles[1:])):
            raise RuntimeError(f"4H candle gap for {symbol}; cycle aborted")
        candles_by_symbol[symbol] = candles
        book = state["symbols"][symbol]
        cursor = book["last_processed_candle_ts"]
        if cursor is None:
            # Do not replay the warm-up window as trades on first installation.
            book["last_processed_candle_ts"] = int(candles[-1]["ts"])
            initialized.append(symbol)
            continue
        matches = [i for i, row in enumerate(candles) if int(row["ts"]) == int(cursor)]
        if not matches:
            raise RuntimeError(f"Persisted cursor fell outside warm-up window for {symbol}")
        start_index = matches[-1] + 1
        if start_index >= len(candles):
            continue
        start_ts = int(candles[start_index]["ts"])
        funding_start = int(book["position"]["last_funding_time"]) if book["position"] else start_ts - 2 * batch.INTERVAL_MS
        funding = funding_fetcher(symbol, max(0, funding_start), now_ms)
        for i in range(start_index, len(candles)):
            _process_new_bar(state, symbol, candles, i, funding)
            processed += 1

    # Live mark-to-market uses current public ticker, not the historical close.
    unrealized = 0.0
    open_positions = {}
    for symbol, book in state["symbols"].items():
        pos = book["position"]
        if not pos:
            continue
        quote = ticker_fetcher(symbol, price_type="mark")
        floating = batch._mark_to_market(pos, float(quote["price"]))
        unrealized += floating
        open_positions[symbol] = {
            **pos, "mark_price": float(quote["price"]),
            "quote_ts": int(quote["ts"]),
            "unrealized_pnl_usdt_estimate": floating,
        }

    trades = sorted([t for b in state["symbols"].values() for t in b["trades"]],
                    key=lambda x: x["exit_time_utc"])
    wins = [t for t in trades if float(t["net_pnl_usdt"]) > 0]
    losses = [t for t in trades if float(t["net_pnl_usdt"]) < 0]
    gross_profit = sum(float(t["net_pnl_usdt"]) for t in wins)
    gross_loss = abs(sum(float(t["net_pnl_usdt"]) for t in losses))
    peak, max_dd = batch.START_BALANCE_USDT, 0.0
    for trade in trades:
        balance = float(trade["balance_after_usdt"])
        peak = max(peak, balance)
        max_dd = max(max_dd, peak - balance)
    balance = float(state["balance_usdt"])
    report = {
        "schema_version": 1, "mode": MODE,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "strategy_id": state["strategy_id"], "timeframe": "4H",
        "status": "WARMUP_ONLY" if initialized and processed == 0 else "LIVE_INCREMENTAL_PAPER",
        "initialized_symbols": initialized, "new_closed_candles_processed": processed,
        "starting_balance_usdt": batch.START_BALANCE_USDT,
        "balance_usdt": balance, "realized_pnl_usdt": float(state["realized_pnl_usdt"]),
        "unrealized_pnl_usdt_estimate": unrealized,
        "equity_estimate_usdt": balance + unrealized,
        "closed_trades": len(trades), "wins": len(wins), "losses": len(losses),
        "draws": len(trades) - len(wins) - len(losses),
        "win_rate_pct": 100.0 * len(wins) / len(trades) if trades else None,
        "profit_factor": gross_profit / gross_loss if gross_loss else ("INF" if gross_profit else None),
        "max_drawdown_usdt": max_dd, "open_positions": open_positions,
        "pending_signals": {s: b["pending_signal"] for s, b in state["symbols"].items()
                            if b["pending_signal"]},
        "trades": trades,
        "safety": {"real_orders": False, "private_credentials": False, "telegram": False},
    }
    save_live_state(state_path, state)
    return report
