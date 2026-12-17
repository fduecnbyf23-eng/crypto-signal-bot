"""Incremental real-time PAPER monitor for the 30 Professional accounts.

Uses the audited source process_account engine unchanged. First cycle only warms
indicators and sets candle cursors; later cycles process strictly newer confirmed
bars. Account state is atomically persisted between workflow runs.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Callable

from . import professional_runner as source
from .live_state import MODE
from .okx_public_data import fetch_latest_confirmed_candles, fetch_funding, fetch_ticker, fetch_candles

STATE_VERSION = 1
WARMUP_CANDLES = 260
KINDS = ("DONCHIAN_ENSEMBLE", "TURTLE_STYLE", "HOLY_GRAIL")


def _fresh_state() -> dict:
    state = source.fresh_state()
    return {
        "schema_version": STATE_VERSION,
        "mode": MODE,
        "strategy_id": "PROFESSIONAL_30_ACCOUNTS",
        "created_utc": state["created_utc"],
        "accounts": state["accounts"],
    }


def load_live_state(path: str) -> dict:
    if not os.path.exists(path):
        return _fresh_state()
    with open(path, "r", encoding="utf-8") as handle:
        state = json.load(handle)
    expected = set(source.make_ids())
    if (state.get("schema_version") != STATE_VERSION or state.get("mode") != MODE
            or state.get("strategy_id") != "PROFESSIONAL_30_ACCOUNTS"
            or set(state.get("accounts", {})) != expected):
        raise ValueError("Professional live state mismatch; refusing account reset")
    for account_id, account in state["accounts"].items():
        if not isinstance(account.get("trades"), list):
            raise ValueError(f"Invalid trade history: {account_id}")
        if account.get("starting_balance_usdt") != source.START_BALANCE:
            raise ValueError(f"Starting balance changed: {account_id}")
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


def _to_source_rows(rows: list[dict]) -> list[list[str]]:
    return [[str(int(x["ts"])), str(x["open"]), str(x["high"]), str(x["low"]),
             str(x["close"]), str(x.get("volume", 0)),
             str(x.get("volume_currency", 0)), str(x.get("volume_quote", 0)), "1"]
            for x in rows]


def _funding_for_symbol(symbol: str, state: dict, now_ms: int,
                        funding_fetcher: Callable) -> list[dict]:
    # Funding is fetched even before an entry exists: a newly opened position
    # in this cycle may span a settlement before the next invocation.
    oldest_open_funding = []
    short_symbol = symbol.split("-")[0]
    for account_id, account in state["accounts"].items():
        if account_id.split("_")[-2] == short_symbol and account.get("position"):
            pos = account["position"]
            oldest_open_funding.append(int(pos.get("last_funding_time", pos["entry_ts"])))
    recent_warmup_start = max(0, now_ms - max(source.TFS.values()) * WARMUP_CANDLES)
    start = min([recent_warmup_start] + [max(0, x - 1) for x in oldest_open_funding])
    records = funding_fetcher(symbol, start, now_ms)
    return [{"fundingTime": int(x["ts"]), "fundingRate": str(x["rate"])}
            for x in records]

def run_live_cycle(state_path: str, *,
                   candle_fetcher: Callable = fetch_latest_confirmed_candles,
                   funding_fetcher: Callable = fetch_funding,
                   ticker_fetcher: Callable = fetch_ticker,
                   history_fetcher: Callable = fetch_candles) -> dict:
    state = load_live_state(state_path)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    data = {}
    initialized = []
    processed = 0

    # Fetch and validate every market series before mutating account state.
    for symbol in source.SYMBOLS:
        for timeframe, interval in source.TFS.items():
            rows = candle_fetcher(symbol, timeframe, price_type="trade",
                                  limit=WARMUP_CANDLES)
            short_symbol = symbol.split("-")[0]
            saved = [int(a["last_processed_candle"]) for aid, a in state["accounts"].items()
                     if aid.endswith(f"_{short_symbol}_{timeframe}")
                     and a.get("last_processed_candle") is not None]
            if saved and not any(int(row["ts"]) == min(saved) for row in rows):
                start_ms = max(0, min(saved) - WARMUP_CANDLES * interval)
                end_ms = now_ms - (now_ms % interval)
                rows = history_fetcher(symbol, timeframe, start_ms, end_ms, price_type="trade")
                if not any(int(row["ts"]) == min(saved) for row in rows):
                    raise RuntimeError(f"Historical candles do not cover Professional cursor for {symbol} {timeframe}")
            if len(rows) < 220:
                raise RuntimeError(f"Insufficient warm-up candles for {symbol} {timeframe}")
            timestamps = [int(x["ts"]) for x in rows]
            if len(timestamps) != len(set(timestamps)):
                raise RuntimeError(f"Duplicate candles for {symbol} {timeframe}")
            if any(b - a != interval for a, b in zip(timestamps, timestamps[1:])):
                raise RuntimeError(f"Candle gap for {symbol} {timeframe}; cycle aborted")
            data[(symbol, timeframe)] = _to_source_rows(rows)

    funding_by_symbol = {
        symbol: _funding_for_symbol(symbol, state, now_ms, funding_fetcher)
        for symbol in source.SYMBOLS
    }

    for kind in KINDS:
        for symbol in source.SYMBOLS:
            short_symbol = symbol.split("-")[0]
            for timeframe in source.TFS:
                account_id = f"{kind}_{short_symbol}_{timeframe}"
                account = state["accounts"][account_id]
                candles = data[(symbol, timeframe)]
                if account["last_processed_candle"] is None:
                    # First cycle is warm-up only: never convert history into trades.
                    account["last_processed_candle"] = int(candles[-1][0])
                    account["latest_closed_candle_utc"] = datetime.fromtimestamp(
                        int(candles[-1][0]) / 1000, timezone.utc
                    ).isoformat()
                    initialized.append(account_id)
                    continue
                before = int(account["last_processed_candle"])
                matches = [i for i, row in enumerate(candles) if int(row[0]) == before]
                if not matches:
                    raise RuntimeError(
                        f"Persisted cursor outside candle window for {account_id}; refusing replay"
                    )
                start_index = matches[-1] + 1
                if start_index < len(candles):
                    # Keep sufficient warm-up context for indicators while source
                    # process_account only iterates bars after its stored cursor.
                    source.process_account(
                        {"accounts": state["accounts"]}, account_id, kind, symbol,
                        timeframe, candles, funding_by_symbol[symbol]
                    )
                    processed += len(candles) - start_index

    # Mark open accounts using the current public mark-price quote, not a stale
    # candle close. A missing quote aborts the cycle rather than inventing a mark.
    account_reports = {}
    for account_id, account in state["accounts"].items():
        short_symbol, timeframe = account_id.split("_")[-2:]
        symbol = next(x for x in source.SYMBOLS if x.startswith(short_symbol + "-"))
        quote = ticker_fetcher(symbol, price_type="mark")
        account_reports[account_id] = source.metrics(account, float(quote["price"]))
        account_reports[account_id]["mark_quote_ts"] = int(quote["ts"])

    totals = source.strategy_totals(account_reports)
    total_closed = sum(x["closed_trades"] for x in account_reports.values())
    report = {
        "schema_version": 1, "mode": MODE,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "status": "WARMUP_ONLY" if initialized and processed == 0 else "LIVE_INCREMENTAL_PAPER",
        "initialized_accounts": len(initialized),
        "new_closed_candles_processed": processed,
        "account_count": len(account_reports),
        "starting_balance_per_account_usdt": source.START_BALANCE,
        "order_size_usdt": source.ORDER_USDT,
        "fee_per_side_pct": source.FEE * 100,
        "slippage_per_side_pct": source.SLIP * 100,
        "closed_trades": total_closed,
        "accounts": account_reports,
        "strategy_totals": totals,
        "safety": {"real_orders": False, "private_credentials": False, "telegram": False},
    }
    save_live_state(state_path, state)
    return report


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Incremental Professional PAPER monitor")
    parser.add_argument("--state", default="runtime_state/professional_live_state.json")
    parser.add_argument("--output", default="reports/professional_live_report.json")
    args = parser.parse_args()
    report = run_live_cycle(args.state)
    folder = os.path.dirname(args.output)
    if folder:
        os.makedirs(folder, exist_ok=True)
    temporary = args.output + ".tmp"
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    os.replace(temporary, args.output)
    print(json.dumps({
        "status": report["status"],
        "accounts": report["account_count"],
        "new_closed_candles_processed": report["new_closed_candles_processed"],
        "closed_trades": report["closed_trades"],
        "mode": report["mode"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
