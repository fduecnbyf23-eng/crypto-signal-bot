"""Forward-only PAPER wrapper for the recovered six-agent Trading Room AI."""
from __future__ import annotations
import json
import os
from datetime import datetime, timezone
from typing import Callable

from . import trading_room_ai_source as source
from .live_state import MODE


def _load_state(path):
    if not os.path.exists(path):
        return source.fresh_state()
    with open(path,encoding="utf-8") as f:
        state=json.load(f)
    if (state.get("version")!=1 or state.get("mode")!=MODE
        or state.get("starting_balance_usdt")!=source.START_BALANCE
        or set(state.get("accounts",{}))!=set(source.SLIPPAGE)):
        raise ValueError("Trading Room AI state mismatch; refusing reset")
    if not isinstance(state.get("last_processed"),dict) or not isinstance(state.get("decision_log"),list):
        raise ValueError("Trading Room AI state is malformed")
    return state


def _save_json(path,data):
    folder=os.path.dirname(path)
    if folder: os.makedirs(folder,exist_ok=True)
    tmp=path+".tmp"
    with open(tmp,"w",encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write("\n")
    os.replace(tmp,path)


def run_live_cycle(state_path="runtime_state/trading_room_ai_state.json",
                   report_json_path="reports/trading_room_ai_report.json",
                   report_md_path="reports/trading_room_ai_report.md", *,
                   candles_fetcher:Callable=source.fetch_candles,
                   ticker_fetcher:Callable=source.fetch_ticker,
                   news_fetcher:Callable=source.fetch_news,
                   mood_fetcher:Callable=source.fetch_fear_greed):
    state=_load_state(state_path)
    news_items,news_errors=news_fetcher()
    fng=mood_fetcher()
    decisions=[]; data_errors=[]
    for symbol in source.SYMBOLS:
        try:
            candles=candles_fetcher(symbol)
            source.update_positions(state,symbol,candles)
            snapshot=source.market_snapshot(candles)
            ticker=ticker_fetcher(symbol)
            candle_ts=int(snapshot["candle_ts"])
            if state["last_processed"].get(symbol)==candle_ts:
                continue
            state["last_processed"][symbol]=candle_ts
            primary=min(account["balance"] for account in state["accounts"].values())
            if any(symbol in account["positions"] for account in state["accounts"].values()):
                record={"symbol":symbol,"decision":"NO_TRADE_ALREADY_OPEN",
                    "reason":"Уже есть открытая виртуальная позиция в одном из сценариев"}
                decisions.append(record)
                state["decision_log"].append(record)
                continue
            approved,record=source.evaluate_candidate(
                symbol,snapshot,news_items,fng,primary,ticker
            )
            decisions.append(record)
            if approved:
                candidate,plan=approved
                source.open_paper_position(state,symbol,candidate,plan)
                record["decision"]="OPENED_VIRTUALLY"
            state["decision_log"].append(record)
            state["decision_log"]=state["decision_log"][-500:]
        except Exception as exc:
            data_errors.append(f"{symbol}: {type(exc).__name__}: {str(exc)[:200]}")
    report=source.build_report(state,decisions,data_errors,news_errors,fng)
    report.update({
        "execution":"LIVE_INCREMENTAL_PAPER",
        "timeframe":"1H closed candles; fresh public ticker quote for entry reference",
        "safety":{"real_orders":False,"private_credentials":False,"telegram":False},
        "state_scope":"NEW_FORWARD_ONLY_STATE; legacy research history is not replayed",
    })
    source.save(state_path,state)
    _save_json(report_json_path,report)
    folder=os.path.dirname(report_md_path)
    if folder: os.makedirs(folder,exist_ok=True)
    with open(report_md_path,"w",encoding="utf-8") as f:
        f.write(source.render_markdown(report))
        f.write("\n")
    return report
