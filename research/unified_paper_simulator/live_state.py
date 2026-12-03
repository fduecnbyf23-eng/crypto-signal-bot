"""Durable event/checkpoint primitives for real-time PAPER processing.

This module deliberately does not invent strategy signals. Strategy-specific
adapters must consume newly confirmed candles and update their own source-faithful
account state before a live workflow can be enabled.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

MODE = "PAPER_ONLY_NO_ORDERS"
SCHEMA_VERSION = 1


def new_state(registry: dict[str, dict]) -> dict:
    if not registry:
        raise ValueError("account registry cannot be empty")
    accounts = {}
    for account_id, spec in registry.items():
        if not account_id or not isinstance(spec, dict):
            raise ValueError("invalid account registry entry")
        if spec.get("mode") != MODE:
            raise ValueError("all live accounts must be PAPER-only")
        accounts[account_id] = {
            "config": dict(spec),
            "last_processed": {},
            "account_state": {},
            "processed_candles": 0,
        }
    return {
        "schema_version": SCHEMA_VERSION,
        "mode": MODE,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "accounts": accounts,
        "market_cursor": {},
    }


def validate_state(state: dict, registry: dict[str, dict]) -> None:
    if state.get("schema_version") != SCHEMA_VERSION or state.get("mode") != MODE:
        raise ValueError("unsupported or non-paper live state")
    accounts = state.get("accounts")
    if not isinstance(accounts, dict) or set(accounts) != set(registry):
        raise ValueError("live account registry mismatch; refusing state reset")
    for account_id, entry in accounts.items():
        if entry.get("config") != registry[account_id]:
            raise ValueError(f"account configuration changed: {account_id}")
        if not isinstance(entry.get("last_processed"), dict):
            raise ValueError("invalid candle cursor")
        if not isinstance(entry.get("account_state"), dict):
            raise ValueError("invalid account state")


def load_state(path: str, registry: dict[str, dict]) -> dict:
    if not os.path.exists(path):
        return new_state(registry)
    with open(path, "r", encoding="utf-8") as handle:
        state = json.load(handle)
    validate_state(state, registry)
    return state


def save_state(path: str, state: dict, registry: dict[str, dict]) -> None:
    validate_state(state, registry)
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
    os.replace(tmp, path)


def confirmed_new_candles(state: dict, account_id: str, instrument: str,
                          timeframe: str, candles: list[dict]) -> list[dict]:
    """Return only confirmed, strictly newer candles and advance cursor safely."""
    if state.get("mode") != MODE:
        raise ValueError("non-paper state rejected")
    if account_id not in state.get("accounts", {}):
        raise KeyError(account_id)
    if not instrument or not timeframe:
        raise ValueError("instrument and timeframe are required")
    key = instrument + "|" + timeframe
    cursor = state["accounts"][account_id]["last_processed"].get(key)
    previous = int(cursor) if cursor is not None else -1
    accepted = []
    for candle in sorted(candles, key=lambda x: int(x["ts"])):
        if not bool(candle.get("confirm")):
            continue
        ts = int(candle["ts"])
        if ts <= previous:
            continue
        if accepted and ts <= int(accepted[-1]["ts"]):
            continue
        accepted.append(candle)
        previous = ts
    if accepted:
        state["accounts"][account_id]["last_processed"][key] = previous
        state["accounts"][account_id]["processed_candles"] += len(accepted)
        state["market_cursor"][key] = max(int(state["market_cursor"].get(key, -1)), previous)
    return accepted


def update_account_state(state: dict, account_id: str, account_state: dict) -> None:
    """Persist a strategy adapter's serialized account after processing new bars."""
    if state.get("mode") != MODE or account_id not in state.get("accounts", {}):
        raise ValueError("invalid PAPER account")
    if not isinstance(account_state, dict):
        raise ValueError("account_state must be a dictionary")
    state["accounts"][account_id]["account_state"] = account_state


def process_new_candles_transactionally(state: dict, account_id: str,
                                        instrument: str, timeframe: str,
                                        candles: list[dict], processor) -> list[dict]:
    """Process new confirmed bars and advance the cursor only on success.

    processor receives (accepted_candles, a deep-copied account_state) and
    must return the replacement account_state dictionary. If it raises or
    returns an invalid value, neither cursor nor account state is changed.
    """
    import copy
    if state.get("mode") != MODE or account_id not in state.get("accounts", {}):
        raise ValueError("invalid PAPER account")
    account = state["accounts"][account_id]
    key = instrument + "|" + timeframe
    cursor = account["last_processed"].get(key)
    previous = int(cursor) if cursor is not None else -1
    accepted = []
    for candle in sorted(candles, key=lambda x: int(x["ts"])):
        if not bool(candle.get("confirm")):
            continue
        ts = int(candle["ts"])
        if ts > previous:
            if accepted and ts <= int(accepted[-1]["ts"]):
                continue
            accepted.append(candle)
            previous = ts
    if not accepted:
        return []
    working_account = copy.deepcopy(account["account_state"])
    replacement = processor(accepted, working_account)
    if not isinstance(replacement, dict):
        raise ValueError("processor must return an account-state dictionary")
    account["account_state"] = replacement
    account["last_processed"][key] = previous
    account["processed_candles"] += len(accepted)
    state["market_cursor"][key] = max(int(state["market_cursor"].get(key, -1)), previous)
    return accepted