#!/usr/bin/env python3
"""Virtual-only forward simulator for five frozen chart-pattern candidates.

Uses public OKX market-data GET endpoints only. No account endpoints, credentials,
Telegram calls, order endpoints, or real orders are present.
"""
from __future__ import annotations

import json
import math
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

try:
    from .chart_pattern_detectors import Candle, detect
except ImportError:
    from chart_pattern_detectors import Candle, detect

BASE = "https://www.okx.com"
SYMBOLS = ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP", "BNB-USDT-SWAP", "XRP-USDT-SWAP"]
START_BALANCE = 1000.0
ORDER_USDT = 10.0
FEE_PER_SIDE = 0.0005
COSTS = {"baseline": 0.0002, "stress": 0.001}
STATE_PATH = "research/chart_pattern_paper_state.json"
REPORT_PATH = "research/chart_pattern_paper_report.json"
MARKDOWN_REPORT_PATH = "research/chart_pattern_paper_report.md"
CONFIGS = [
    {"id": "rounding_top_mark_1h", "name": "Rounding top — Mark Price 1H", "pattern": "rounding_top", "direction": "SHORT", "timeframe": "1H", "basis": "mark", "historical_reference": {"holdout_trades": 61, "holdout_net_r_baseline": 15.7655, "holdout_net_r_stress": 12.7884, "train_net_r_baseline": -18.3634, "train_net_r_stress": -24.2599, "validation_net_r_baseline": 17.4891, "validation_net_r_stress": 14.919}},
    {"id": "ascending_wedge_mark_1h", "name": "Ascending wedge — Mark Price 1H", "pattern": "ascending_wedge", "direction": "SHORT", "timeframe": "1H", "basis": "mark", "historical_reference": {"holdout_trades": 71, "holdout_net_r_baseline": 13.5971, "holdout_net_r_stress": 7.4147, "train_net_r_baseline": 2.812, "train_net_r_stress": -15.1019, "validation_net_r_baseline": 23.0961, "validation_net_r_stress": 17.4025}},
    {"id": "inverted_cup_mark_1h", "name": "Inverted cup-and-handle — Mark Price 1H", "pattern": "inverted_cup_and_handle", "direction": "SHORT", "timeframe": "1H", "basis": "mark", "historical_reference": {"holdout_trades": 51, "holdout_net_r_baseline": 12.5084, "holdout_net_r_stress": 10.0187, "train_net_r_baseline": -16.9456, "train_net_r_stress": -22.0263, "validation_net_r_baseline": 3.925, "validation_net_r_stress": 1.0609}},
    {"id": "double_top_mark_1h", "name": "Double top — Mark Price 1H", "pattern": "double_top", "direction": "SHORT", "timeframe": "1H", "basis": "mark", "historical_reference": {"holdout_trades": 109, "holdout_net_r_baseline": 11.4884, "holdout_net_r_stress": 2.434, "train_net_r_baseline": -30.3703, "train_net_r_stress": -59.5596, "validation_net_r_baseline": 14.5666, "validation_net_r_stress": 6.2169}},
    {"id": "double_bottom_trade_4h", "name": "Double bottom — Trade Price 4H", "pattern": "double_bottom", "direction": "LONG", "timeframe": "4H", "basis": "trade", "historical_reference": {"holdout_trades": 25, "holdout_net_r_baseline": 3.5595, "holdout_net_r_stress": 2.5136, "train_net_r_baseline": 19.8161, "train_net_r_stress": 16.5684, "validation_net_r_baseline": -16.0457, "validation_net_r_stress": -16.9669}},
]
BAR_MS = {"1m": 60_000, "1H": 3_600_000, "4H": 14_400_000}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def api(path, params):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "CryptoSignalAI-chart-pattern-paper/1.0"})
    with urllib.request.urlopen(req, timeout=25) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if payload.get("code") != "0":
        raise RuntimeError(f"OKX public API error: {payload}")
    return payload.get("data", [])


def fetch_candles(symbol, timeframe, basis, wanted=240):
    mark = basis == "mark"
    endpoint = "/api/v5/market/history-mark-price-candles" if mark else "/api/v5/market/history-candles"
    confirm_index = 5 if mark else 8
    rows = {}
    cursor = None
    for _ in range(5):
        params = {"instId": symbol, "bar": timeframe, "limit": "100"}
        if cursor is not None:
            params["after"] = str(cursor)
        batch = api(endpoint, params)
        if not batch:
            break
        for row in batch:
            if len(row) > confirm_index and row[confirm_index] == "1":
                rows[int(row[0])] = row
        oldest = min(int(row[0]) for row in batch)
        if len(rows) >= wanted:
            break
        if cursor is not None and oldest >= cursor:
            raise RuntimeError(f"Non-progressing candle pagination: {symbol} {timeframe} {basis}")
        cursor = oldest
        time.sleep(0.12)
    result = []
    for ts, row in sorted(rows.items())[-wanted:]:
        result.append(Candle(ts, float(row[1]), float(row[2]), float(row[3]), float(row[4]),
                             float(row[5]) if not mark and len(row) > 5 else 0.0))
    if len(result) < 80:
        raise RuntimeError(f"Not enough closed {basis} candles for {symbol} {timeframe}: {len(result)}")
    step = BAR_MS[timeframe]
    for a, b in zip(result, result[1:]):
        if b.ts - a.ts != step:
            raise RuntimeError(f"Candle gap in {symbol} {timeframe} {basis}: {a.ts} -> {b.ts}")
    return result


def fetch_funding(symbol):
    rows = api("/api/v5/public/funding-rate-history", {"instId": symbol, "limit": "100"})
    out = []
    for row in rows:
        raw = row.get("realizedRate")
        if raw in (None, ""):
            raw = row.get("fundingRate")
        if raw in (None, ""):
            raise RuntimeError(f"Missing funding rate for {symbol}: {row}")
        out.append({"ts": int(row["fundingTime"]), "rate": float(raw)})
    return sorted(out, key=lambda x: x["ts"])


def fetch_ticker(symbol, basis):
    if basis == "mark":
        rows = api("/api/v5/public/mark-price", {"instType": "SWAP", "instId": symbol})
        price_key = "markPx"
    else:
        rows = api("/api/v5/market/ticker", {"instId": symbol})
        price_key = "last"
    if not rows or rows[0].get(price_key) in (None, ""):
        raise RuntimeError(f"Missing current {basis} ticker for {symbol}")
    return {"price": float(rows[0][price_key]), "ts": int(rows[0]["ts"])}


def fresh_state():
    accounts = {}
    for cfg in CONFIGS:
        accounts[cfg["id"]] = {}
        for scenario in COSTS:
            accounts[cfg["id"]][scenario] = {
                "balance": START_BALANCE, "realized_pnl": 0.0, "trades": [],
                "symbols": {s: {"last_processed_candle": None, "last_trigger_candle": None, "last_exit_ts": None, "position": None}
                            for s in SYMBOLS}
            }
    return {"version": 2, "mode": "PAPER_ONLY_NO_ORDERS", "created_utc": utc_now(),
            "starting_balance_usdt": START_BALANCE, "order_size_usdt": ORDER_USDT,
            "accounts": accounts}


def load_state():
    if not os.path.exists(STATE_PATH):
        return fresh_state()
    with open(STATE_PATH, "r", encoding="utf-8") as f:
        state = json.load(f)
    if state.get("version") != 2 or state.get("mode") != "PAPER_ONLY_NO_ORDERS":
        raise RuntimeError("Unexpected paper-simulator state; refusing to overwrite")
    if state.get("starting_balance_usdt") != START_BALANCE or state.get("order_size_usdt") != ORDER_USDT:
        raise RuntimeError("Simulator capital settings changed; refusing to reuse old state")
    return state


def save_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def adverse_fill(price, direction, is_entry, slip):
    if is_entry:
        return price * (1 + slip if direction == "LONG" else 1 - slip)
    return price * (1 - slip if direction == "LONG" else 1 + slip)


def russian_balance_line(value):
    # Compact Russian wording for whole USDT; cents are appended when non-zero.
    units = ["ноль", "один", "два", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять",
             "десять", "одиннадцать", "двенадцать", "тринадцать", "четырнадцать", "пятнадцать",
             "шестнадцать", "семнадцать", "восемнадцать", "девятнадцать"]
    tens = ["", "", "двадцать", "тридцать", "сорок", "пятьдесят", "шестьдесят", "семьдесят", "восемьдесят", "девяносто"]
    hundreds = ["", "сто", "двести", "триста", "четыреста", "пятьсот", "шестьсот", "семьсот", "восемьсот", "девятьсот"]
    def under1000(n):
        parts = []
        if n >= 100:
            parts.append(hundreds[n // 100]); n %= 100
        if n >= 20:
            parts.append(tens[n // 10]); n %= 10
        if n:
            parts.append(units[n])
        return " ".join(parts) or "ноль"
    whole = int(round(value * 100)) // 100
    cents = int(round(value * 100)) % 100
    feminine = ["ноль", "одна", "две", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять",
                "десять", "одиннадцать", "двенадцать", "тринадцать", "четырнадцать", "пятнадцать",
                "шестнадцать", "семнадцать", "восемнадцать", "девятнадцать"]
    def under1000_feminine(n):
        parts = []
        if n >= 100:
            parts.append(hundreds[n // 100]); n %= 100
        if n >= 20:
            parts.append(tens[n // 10]); n %= 10
        if n:
            parts.append(feminine[n])
        return " ".join(parts) or "ноль"
    if whole >= 1_000_000:
        words = under1000(whole // 1_000_000) + " миллионов " + under1000(whole % 1_000_000)
    elif whole >= 1000:
        thousands = whole // 1000
        th = under1000_feminine(thousands)
        last = thousands % 10
        last2 = thousands % 100
        noun = "тысяча" if last == 1 and last2 != 11 else "тысячи" if 2 <= last <= 4 and not 12 <= last2 <= 14 else "тысяч"
        words = th + " " + noun
        if whole % 1000:
            words += " " + under1000(whole % 1000)
    else:
        words = under1000(whole)
    last, last2 = whole % 10, whole % 100
    noun = "доллар" if last == 1 and last2 != 11 else "доллара" if 2 <= last <= 4 and not 12 <= last2 <= 14 else "долларов"
    words += " " + noun
    if cents:
        words += f" и {cents} центов"
    return f"ИТОГ: {value:,.2f} USDT ({words})"


def detect_live_signals(bars, timeframe, cfg):
    # Add a synthetic next bar only so the frozen detector can emit a signal
    # on the latest CLOSED candle. Its OHLC is never used for pattern geometry.
    last = bars[-1]
    step = BAR_MS[timeframe]
    placeholder = Candle(last.ts + step, last.close, last.close, last.close, last.close, 0.0)
    found = detect(list(bars) + [placeholder], max_span=120 if timeframe == "1H" else 90)
    return {s.signal_index: s for s in found
            if s.pattern == cfg["pattern"] and s.direction == cfg["direction"]}


def close_position(account, symbol, cfg, scenario, position, exit_raw, reason, exit_ts):
    slip = COSTS[scenario]
    direction = position["direction"]
    exit_fill = adverse_fill(float(exit_raw), direction, False, slip)
    qty = float(position["quantity"])
    side = 1.0 if direction == "LONG" else -1.0
    gross = side * (exit_fill - float(position["entry_fill"])) * qty
    exit_fee = abs(exit_fill * qty) * FEE_PER_SIDE
    fees = float(position["entry_fee"]) + exit_fee
    funding = float(position["funding_usdt"])
    net = gross - fees + funding
    account["balance"] += net
    account["realized_pnl"] += net
    trade = {
        "strategy_id": cfg["id"], "symbol": symbol, "timeframe": cfg["timeframe"],
        "pattern": cfg["pattern"], "price_basis": cfg["basis"], "scenario": scenario,
        "direction": direction, "entry_time_utc": datetime.fromtimestamp(position["entry_ts"]/1000, timezone.utc).isoformat(),
        "exit_time_utc": datetime.fromtimestamp(exit_ts/1000, timezone.utc).isoformat(),
        "entry_price": round(position["entry_fill"], 10), "exit_price": round(exit_fill, 10),
        "quantity": round(qty, 12), "notional_usdt": ORDER_USDT,
        "stop": position["stop"], "target": position["target"], "exit_reason": reason,
        "gross_pnl_usdt": round(gross, 8), "fees_usdt": round(fees, 8),
        "funding_usdt": round(funding, 8), "net_pnl_usdt": round(net, 8),
        "balance_after_usdt": round(account["balance"], 8)
    }
    account["trades"].append(trade)
    return trade


def apply_funding(position, funding_rows, mark_bar, candle_ts, bar_ms, exit_reason):
    if position is None:
        return
    gap_exit = exit_reason in ("STOP_GAP", "TARGET_GAP")
    for event in funding_rows:
        ts = event["ts"]
        if ts <= int(position["last_funding_time"]) or ts <= int(position["entry_ts"]):
            continue
        certain = ts <= candle_ts
        ambiguous = candle_ts < ts < candle_ts + bar_ms and not gap_exit
        if certain or ambiguous:
            side = 1.0 if position["direction"] == "LONG" else -1.0
            # Positive funding is paid by longs and received by shorts.
            position["funding_usdt"] += -side * float(position["quantity"]) * mark_bar.open * event["rate"]
            position["last_funding_time"] = ts


def process_account_symbol(account, symbol, cfg, scenario, bars, trigger_bars, mark_trigger_bars, funding_rows, ticker):
    book = account["symbols"][symbol]
    trigger_ms = BAR_MS["1m"]
    if [x.ts for x in trigger_bars] != [x.ts for x in mark_trigger_bars]:
        raise RuntimeError(f"Trade/Mark 1m trigger alignment failure: {symbol}")

    # Process only complete 1-minute candles that closed after the previous run.
    last_trigger = book["last_trigger_candle"]
    if last_trigger is None:
        trigger_start = len(trigger_bars)
        book["last_trigger_candle"] = trigger_bars[-1].ts
    else:
        matches = [i for i, b in enumerate(trigger_bars) if b.ts == int(last_trigger)]
        if not matches:
            raise RuntimeError(f"Last processed 1m trigger candle missing for {symbol} {cfg['id']}; refusing a state reset")
        trigger_start = matches[-1] + 1

    position = book["position"]
    for i in range(trigger_start, len(trigger_bars)):
        bar = trigger_bars[i]
        mark_bar = mark_trigger_bars[i]
        if position and bar.ts >= int(position["entry_ts"]):
            direction = position["direction"]
            exit_raw = None
            exit_reason = None
            if direction == "LONG":
                if bar.open <= position["stop"]:
                    exit_raw, exit_reason = bar.open, "STOP_GAP"
                elif bar.open >= position["target"]:
                    exit_raw, exit_reason = bar.open, "TARGET_GAP"
                elif bar.low <= position["stop"] and bar.high >= position["target"]:
                    exit_raw, exit_reason = position["stop"], "STOP_BOTH_TOUCHED"
                elif bar.low <= position["stop"]:
                    exit_raw, exit_reason = position["stop"], "STOP"
                elif bar.high >= position["target"]:
                    exit_raw, exit_reason = position["target"], "TARGET"
            else:
                if bar.open >= position["stop"]:
                    exit_raw, exit_reason = bar.open, "STOP_GAP"
                elif bar.open <= position["target"]:
                    exit_raw, exit_reason = bar.open, "TARGET_GAP"
                elif bar.high >= position["stop"] and bar.low <= position["target"]:
                    exit_raw, exit_reason = position["stop"], "STOP_BOTH_TOUCHED"
                elif bar.high >= position["stop"]:
                    exit_raw, exit_reason = position["stop"], "STOP"
                elif bar.low <= position["target"]:
                    exit_raw, exit_reason = position["target"], "TARGET"
            apply_funding(position, funding_rows, mark_bar, bar.ts, trigger_ms, exit_reason)
            if exit_raw is not None:
                close_position(account, symbol, cfg, scenario, position, exit_raw, exit_reason, bar.ts)
                book["position"] = None
                book["last_exit_ts"] = bar.ts
                position = None
        book["last_trigger_candle"] = bar.ts

    # Signal generation is based only on completed 1H/4H candles. Do not
    # backdate a fill to the next candle's open: the workflow runs after close.
    # Instead, use the first public ticker quote observed after the signal.
    last_done = book["last_processed_candle"]
    if last_done is None:
        new_indices = [len(bars) - 1]
    else:
        matches = [i for i, b in enumerate(bars) if b.ts == int(last_done)]
        if not matches:
            raise RuntimeError(f"Last processed signal candle missing: {symbol} {cfg['timeframe']} {last_done}")
        new_indices = list(range(matches[-1] + 1, len(bars)))
    signals = detect_live_signals(bars, cfg["timeframe"], cfg)
    if new_indices:
        latest_i = new_indices[-1]
        signal_bar = bars[latest_i]
        book["last_processed_candle"] = signal_bar.ts
        signal = signals.get(latest_i)
        signal_close_ts = signal_bar.ts + BAR_MS[cfg["timeframe"]]
        age_ms = ticker["ts"] - signal_close_ts
        fresh_signal = 0 <= age_ms <= 30 * 60 * 1000
        signal_after_exit = book["last_exit_ts"] is None or signal_close_ts > int(book["last_exit_ts"])
        if signal and book["position"] is None and fresh_signal and signal_after_exit:
            raw_entry = float(ticker["price"])
            stop = float(signal.invalidation)
            risk = stop - raw_entry if signal.direction == "SHORT" else raw_entry - stop
            if raw_entry > 0 and risk > 0:
                entry_fill = adverse_fill(raw_entry, signal.direction, True, COSTS[scenario])
                target = raw_entry - 2.0 * risk if signal.direction == "SHORT" else raw_entry + 2.0 * risk
                qty = ORDER_USDT / entry_fill
                book["position"] = {
                    "direction": signal.direction, "entry_ts": int(ticker["ts"]),
                    "entry_fill": entry_fill, "entry_reference_price": raw_entry,
                    "quantity": qty, "stop": stop, "target": target,
                    "entry_fee": abs(entry_fill * qty) * FEE_PER_SIDE,
                    "funding_usdt": 0.0, "last_funding_time": int(ticker["ts"])
                }



def compute_report(state, datasets):
    report = {"updated_utc": utc_now(), "mode": "PAPER_ONLY_NO_ORDERS",
              "real_orders_enabled": False, "api_access": "public market-data GET only",
              "starting_balance_usdt_per_strategy_and_scenario": START_BALANCE,
              "virtual_order_notional_usdt": ORDER_USDT,
              "fee_per_side": FEE_PER_SIDE, "slippage_per_side": COSTS,
              "forward_execution_model": "Signal on completed 1H/4H bar; entry at first public ticker quote observed after the signal; stop/target checked on subsequent closed 1m candles. This avoids backdated next-bar fills and is intentionally distinct from the historical next-timeframe-candle-open replay.",
              "strategies": []}
    for cfg in CONFIGS:
        entry = {"strategy_id": cfg["id"], "name": cfg["name"], "pattern": cfg["pattern"],
                 "timeframe": cfg["timeframe"], "price_basis": cfg["basis"], "direction": cfg["direction"],
                 "historical_reference": cfg["historical_reference"],
                 "historical_warning": "Holdout totals are pooled across five symbols; every individual symbol group was below the 30-trade ranking threshold. Several candidates also had negative training results.",
                 "scenarios": {}}
        for scenario in COSTS:
            account = state["accounts"][cfg["id"]][scenario]
            trades = sorted(account["trades"], key=lambda t: t["exit_time_utc"])
            wins = [t for t in trades if t["net_pnl_usdt"] > 0]
            losses = [t for t in trades if t["net_pnl_usdt"] < 0]
            gross_wins = sum(t["net_pnl_usdt"] for t in wins)
            gross_losses = abs(sum(t["net_pnl_usdt"] for t in losses))
            curve = peak = max_dd = 0.0
            for t in trades:
                curve += t["net_pnl_usdt"]
                peak = max(peak, curve)
                max_dd = max(max_dd, peak - curve)
            open_positions = []
            floating = 0.0
            for symbol, book in account["symbols"].items():
                pos = book["position"]
                if pos:
                    bars, marks, _, ticker, _ = datasets[(symbol, cfg["timeframe"], cfg["basis"])]
                    last_price = ticker["price"]
                    side = 1.0 if pos["direction"] == "LONG" else -1.0
                    close_fill = adverse_fill(last_price, pos["direction"], False, COSTS[scenario])
                    unreal = side * (close_fill - pos["entry_fill"]) * pos["quantity"] - abs(close_fill * pos["quantity"]) * FEE_PER_SIDE + pos["funding_usdt"] - pos["entry_fee"]
                    floating += unreal
                    open_positions.append({"symbol": symbol, "direction": pos["direction"], "entry_price": pos["entry_fill"],
                                           "current_price": last_price, "stop": pos["stop"], "target": pos["target"],
                                           "unrealized_pnl_usdt_estimate": round(unreal, 8)})
            balance = float(account["balance"])
            entry["scenarios"][scenario] = {
                "starting_balance_usdt": START_BALANCE, "balance_usdt": round(balance, 8),
                "balance_line": russian_balance_line(balance),
                "realized_pnl_usdt": round(account["realized_pnl"], 8),
                "unrealized_pnl_usdt_estimate": round(floating, 8),
                "equity_estimate_usdt": round(balance + floating, 8),
                "closed_trades": len(trades), "wins": len(wins), "losses": len(losses),
                "win_rate_pct": round(100 * len(wins) / len(trades), 2) if trades else None,
                "profit_factor": round(gross_wins / gross_losses, 4) if gross_losses else (None if not gross_wins else "INF"),
                "max_drawdown_realized_usdt": round(max_dd, 8),
                "open_positions": open_positions,
                "last_closed_candles_utc": {
                    s: datetime.fromtimestamp(account["symbols"][s]["last_processed_candle"]/1000, timezone.utc).isoformat()
                    if account["symbols"][s]["last_processed_candle"] else None for s in SYMBOLS
                }
            }
        report["strategies"].append(entry)
    return report



def format_markdown(report):
    lines = [
        "# Five chart-pattern strategies — virtual paper report",
        "",
        f"Updated (UTC): {report['updated_utc']}",
        "",
        "**Mode:** virtual only — no real orders, no account API, no API credentials.",
        f"**Starting balance:** {START_BALANCE:.2f} USDT per strategy and cost scenario.",
        f"**Virtual position notional:** {ORDER_USDT:.2f} USDT.",
        f"**Costs:** fee {FEE_PER_SIDE * 100:.3f}% per side; baseline slippage {COSTS['baseline'] * 100:.3f}% per side; stress slippage {COSTS['stress'] * 100:.3f}% per side.",
        "",
        "**Forward execution:** signal on a completed 1H/4H candle; entry at the first public ticker quote observed after the signal; stop/target checked on subsequent closed 1-minute candles. This avoids backdated fills but differs from the historical next-timeframe-candle-open replay.",
        "",
        "## Strategy results",
        "",
    ]
    for strategy in report["strategies"]:
        lines.extend([f"### {strategy['name']}", "",
                      f"- Pattern: {strategy['pattern']} | {strategy['timeframe']} | {strategy['price_basis']} price | {strategy['direction']}",
                      f"- Historical holdout reference: {strategy['historical_reference']['holdout_trades']} trades; {strategy['historical_reference']['holdout_net_r_baseline']:+.2f}R baseline / {strategy['historical_reference']['holdout_net_r_stress']:+.2f}R stress.",
                      f"- Historical caution: {strategy['historical_warning']}", ""])
        for scenario in ("baseline", "stress"):
            item = strategy["scenarios"][scenario]
            lines.extend([
                f"**{scenario.title()} costs**",
                f"- Closed trades: {item['closed_trades']} | Wins: {item['wins']} | Losses: {item['losses']} | Win rate: {item['win_rate_pct'] if item['win_rate_pct'] is not None else '—'}%",
                f"- Profit factor: {item['profit_factor'] if item['profit_factor'] is not None else '—'}",
                f"- Realized PnL: {item['realized_pnl_usdt']:+.4f} USDT | Open-position PnL estimate: {item['unrealized_pnl_usdt_estimate']:+.4f} USDT",
                f"- Maximum realized drawdown: {item['max_drawdown_realized_usdt']:.4f} USDT",
                f"- Open positions: {len(item['open_positions'])}",
                f"- {item['balance_line']}",
                "",
            ])
        if strategy["scenarios"]["baseline"]["open_positions"]:
            lines.append("Open baseline positions:")
            for pos in strategy["scenarios"]["baseline"]["open_positions"]:
                lines.append(f"- {pos['symbol']} {pos['direction']}: entry {pos['entry_price']:.8g}, current {pos['current_price']:.8g}, SL {pos['stop']:.8g}, TP {pos['target']:.8g}, unrealized estimate {pos['unrealized_pnl_usdt_estimate']:+.4f} USDT")
            lines.append("")
    lines.extend([
        "## Interpretation",
        "",
        "The historical candidate results are pooled across five symbols. Every individual symbol group was below the 30-trade ranking threshold, and several candidates had negative training results. The historical holdout figures are a selection reference, not proof of a durable edge. Forward virtual results must be evaluated independently before any further decision.",
        "",
        "All five strategies have separate virtual accounts. Baseline and stress cost scenarios are also separate accounts; their balances must not be added together.",
        "",
    ])
    return "\n".join(lines)



def main():
    state = load_state()
    datasets = {}
    for symbol in SYMBOLS:
        funding = fetch_funding(symbol)
        for cfg in CONFIGS:
            for scenario in COSTS:
                position = state["accounts"][cfg["id"]][scenario]["symbols"][symbol]["position"]
                if position and not funding:
                    raise RuntimeError(f"Funding history unavailable for open position {cfg['id']} {symbol}; refusing incomplete PnL")
                if position and int(position["last_funding_time"]) < funding[0]["ts"] - 12 * 60 * 60 * 1000:
                    raise RuntimeError(f"Funding history gap for open position {cfg['id']} {symbol}; refusing incomplete PnL")

        mark_1h = fetch_candles(symbol, "1H", "mark")
        mark_4h = fetch_candles(symbol, "4H", "mark")
        trade_4h = fetch_candles(symbol, "4H", "trade")
        if [x.ts for x in trade_4h] != [x.ts for x in mark_4h]:
            raise RuntimeError(f"Trade/Mark 4H timestamp alignment failure: {symbol}")
        mark_1m_raw = fetch_candles(symbol, "1m", "mark", wanted=100)
        trade_1m_raw = fetch_candles(symbol, "1m", "trade", wanted=100)
        # OKX may publish the latest Trade and Mark 1m candles at slightly
        # different moments. Use only timestamps present in both feeds so
        # trigger and Mark-based risk checks compare the same closed minutes.
        mark_by_ts = {c.ts: c for c in mark_1m_raw}
        trade_by_ts = {c.ts: c for c in trade_1m_raw}
        common_ts = sorted(set(mark_by_ts).intersection(trade_by_ts))
        if len(common_ts) < 80:
            raise RuntimeError(f"Insufficient aligned Trade/Mark 1m candles for {symbol}: {len(common_ts)}")
        mark_1m = [mark_by_ts[ts] for ts in common_ts]
        trade_1m = [trade_by_ts[ts] for ts in common_ts]

        tickers = {"mark": fetch_ticker(symbol, "mark"), "trade": fetch_ticker(symbol, "trade")}
        for cfg in CONFIGS:
            selected = mark_1h if cfg["timeframe"] == "1H" else (mark_4h if cfg["basis"] == "mark" else trade_4h)
            trigger = mark_1m if cfg["basis"] == "mark" else trade_1m
            ticker = tickers[cfg["basis"]]
            datasets[(symbol, cfg["timeframe"], cfg["basis"])] = (selected, mark_4h, funding, ticker, trigger)
            for scenario in COSTS:
                process_account_symbol(state["accounts"][cfg["id"]][scenario], symbol, cfg,
                                       scenario, selected, trigger, mark_1m, funding, ticker)

    # Rebuild each strategy/scenario ledger in chronological exit order.
    for strategy_accounts in state["accounts"].values():
        for account in strategy_accounts.values():
            ordered = sorted(account["trades"], key=lambda t: t["exit_time_utc"])
            running = START_BALANCE
            for trade in ordered:
                running += float(trade["net_pnl_usdt"])
                trade["balance_after_usdt"] = round(running, 8)
            account["trades"] = ordered
            account["realized_pnl"] = round(running - START_BALANCE, 8)
            account["balance"] = round(running, 8)

    save_json(STATE_PATH, state)
    report = compute_report(state, datasets)
    save_json(REPORT_PATH, report)
    with open(MARKDOWN_REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(format_markdown(report))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
