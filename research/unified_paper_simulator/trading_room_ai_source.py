#!/usr/bin/env python3
"""Six-agent crypto trading room. Public market data + virtual trading only."""
from __future__ import annotations

import json
import math
import os
import random
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

BASE = "https://www.okx.com"
SYMBOLS = ["BTC-USDT", "ETH-USDT", "SOL-USDT", "BNB-USDT", "XRP-USDT"]
TIMEFRAME = "1H"
START_BALANCE = 1000.0
RISK_FRACTION = 0.01
MAX_NOTIONAL_FRACTION = 0.10
REWARD_RISK = 2.0
ATR_STOP_MULTIPLE = 1.5
FEE_PER_SIDE = 0.0005
SLIPPAGE = {"baseline": 0.0002, "stress": 0.001}
STATE_PATH = "runtime_state/trading_room_state.json"
REPORT_JSON = "reports/trading_room_report.json"
REPORT_MD = "reports/trading_room_report.md"
USER_AGENT = "CryptoTradingRoomAI/1.0 (public-data paper research)"
NEWS_FEEDS = [
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "https://cointelegraph.com/rss"
]
POSITIVE = {"surge", "rally", "gain", "gains", "approval", "approved", "adoption", "bullish", "inflow", "record", "突破"}
NEGATIVE = {"crash", "drop", "falls", "fall", "hack", "exploit", "lawsuit", "ban", "outflow", "liquidation", "bearish", "fraud", "breach"}
AGENTS = ["Шеф", "Разведчик", "Новости", "Настроение", "Графики", "Скептик"]


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def get_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def get_text(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace")


def fetch_ticker(symbol):
    url = BASE + "/api/v5/market/ticker?" + urllib.parse.urlencode({"instId": symbol})
    payload = get_json(url)
    if payload.get("code") != "0" or not payload.get("data"):
        raise RuntimeError("OKX ticker unavailable for " + symbol)
    row = payload["data"][0]
    return {"price": float(row["last"]), "ts": int(row["ts"])}


def fetch_candles(symbol, limit=300):
    url = BASE + "/api/v5/market/candles?" + urllib.parse.urlencode(
        {"instId": symbol, "bar": TIMEFRAME, "limit": str(limit)})
    payload = get_json(url)
    if payload.get("code") != "0":
        raise RuntimeError("OKX candles error: " + str(payload.get("msg", payload.get("code"))))
    rows = [r for r in payload.get("data", []) if len(r) > 8 and r[8] == "1"]
    rows.sort(key=lambda r: int(r[0]))
    candles = [{"ts": int(r[0]), "open": float(r[1]), "high": float(r[2]),
                "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])}
               for r in rows]
    if len(candles) < 60:
        raise RuntimeError(f"Only {len(candles)} closed candles for {symbol}")
    return candles


def ema(values, period):
    if len(values) < period:
        return None
    alpha = 2.0 / (period + 1)
    result = sum(values[:period]) / period
    for value in values[period:]:
        result = alpha * value + (1 - alpha) * result
    return result


def rsi(values, period=14):
    if len(values) <= period:
        return None
    gains, losses = [], []
    for a, b in zip(values[-period-1:-1], values[-period:]):
        gains.append(max(0.0, b-a))
        losses.append(max(0.0, a-b))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100.0 if avg_gain else 50.0
    return 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)


def atr(candles, period=14):
    if len(candles) <= period:
        return None
    trs = []
    for prev, cur in zip(candles[-period-1:-1], candles[-period:]):
        trs.append(max(cur["high"] - cur["low"],
                       abs(cur["high"] - prev["close"]),
                       abs(cur["low"] - prev["close"])))
    return sum(trs) / period


def market_snapshot(candles):
    closes = [c["close"] for c in candles]
    fast = ema(closes, 12)
    slow = ema(closes, 26)
    signal_series = []
    if len(closes) >= 40:
        # MACD series built with the same EMA definitions for a stable signal line.
        for i in range(26, len(closes) + 1):
            segment = closes[:i]
            signal_series.append(ema(segment, 12) - ema(segment, 26))
    macd = (fast - slow) if fast is not None and slow is not None else None
    macd_signal = ema(signal_series, 9) if len(signal_series) >= 9 else None
    current_atr = atr(candles)
    current_rsi = rsi(closes)
    ema50 = ema(closes, 50)
    returns = [(b / a) - 1 for a, b in zip(closes[-61:-1], closes[-60:]) if a > 0]
    return {
        "price": closes[-1], "candle_ts": candles[-1]["ts"],
        "ema50": ema50, "ema12": fast, "ema26": slow,
        "rsi14": current_rsi, "atr14": current_atr,
        "macd": macd, "macd_signal": macd_signal,
        "returns_60": returns, "candles": candles
    }


def scan_market(symbol, snapshot):
    price, e50, rsi_v = snapshot["price"], snapshot["ema50"], snapshot["rsi14"]
    macd, sig = snapshot["macd"], snapshot["macd_signal"]
    atr_v = snapshot["atr14"]
    if None in (e50, rsi_v, macd, sig, atr_v) or price <= 0 or atr_v <= 0:
        return {"symbol": symbol, "direction": "NONE", "score": 0, "reason": "Недостаточно данных"}
    bullish = price > e50 and macd > sig and 48 <= rsi_v <= 68
    bearish = price < e50 and macd < sig and 32 <= rsi_v <= 52
    if bullish:
        score = 2 + int(rsi_v >= 52) + int(snapshot["ema12"] > snapshot["ema26"])
        direction = "LONG"
        reason = "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне"
    elif bearish:
        score = 2 + int(rsi_v <= 48) + int(snapshot["ema12"] < snapshot["ema26"])
        direction = "SHORT"
        reason = "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне"
    else:
        score, direction = 0, "NONE"
        reason = "Условия тренда и импульса не совпали"
    return {"symbol": symbol, "direction": direction, "score": score,
            "reason": reason, "price": price, "atr": atr_v,
            "rsi": rsi_v, "candle_ts": snapshot["candle_ts"]}


def fetch_news():
    headlines = []
    errors = []
    for feed in NEWS_FEEDS:
        try:
            root = ET.fromstring(get_text(feed))
            for item in root.findall(".//item")[:40]:
                title = (item.findtext("title") or "").strip()
                pub = (item.findtext("pubDate") or "").strip()
                if title:
                    headlines.append({"title": title[:300], "published": pub, "source": feed})
        except Exception as exc:
            errors.append(type(exc).__name__ + ": " + str(exc)[:120])
    # Deduplicate exact headlines while preserving order.
    seen, unique = set(), []
    for item in headlines:
        key = item["title"].lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique[:60], errors


def news_for_symbol(symbol, headlines):
    base = symbol.split("-")[0].lower()
    relevant = [h for h in headlines if base in h["title"].lower() or
                ("crypto" in h["title"].lower()) or ("bitcoin" in h["title"].lower() and base == "btc")]
    score = 0
    for item in relevant:
        words = set(re.findall(r"[a-zA-Z]+", item["title"].lower()))
        score += sum(1 for w in words if w in POSITIVE)
        score -= sum(1 for w in words if w in NEGATIVE)
    mood = "positive" if score > 0 else "negative" if score < 0 else "neutral"
    return {"symbol": symbol, "mood": mood, "score": score,
            "headlines": relevant[:5], "count": len(relevant)}


def fetch_fear_greed():
    try:
        payload = get_json("https://api.alternative.me/fng/?limit=1")
        item = payload["data"][0]
        return {"value": int(item["value"]), "classification": item["value_classification"],
                "source": "Alternative.me Fear & Greed"}
    except Exception as exc:
        return {"value": None, "classification": "unavailable",
                "source": "Alternative.me Fear & Greed", "error": str(exc)[:160]}


def mood_check(fng, direction):
    value = fng.get("value")
    if value is None:
        return {"status": "UNKNOWN", "note": "Индекс настроения недоступен; мнение не используется как подтверждение"}
    if direction == "LONG" and value <= 15:
        return {"status": "CAUTION", "note": f"Экстремальный страх: {value}/100"}
    if direction == "SHORT" and value >= 85:
        return {"status": "CAUTION", "note": f"Экстремальная жадность: {value}/100"}
    if direction == "LONG" and value >= 80:
        return {"status": "CAUTION", "note": f"Очень высокая жадность: {value}/100"}
    if direction == "SHORT" and value <= 20:
        return {"status": "CAUTION", "note": f"Очень высокий страх: {value}/100"}
    return {"status": "OK", "note": f"{fng['classification']}: {value}/100"}


def time_machine(returns, direction, seed):
    """10,000 bootstrap paths; descriptive scenario tool, not a price forecast."""
    if len(returns) < 20:
        return {"runs": 0, "probability_positive_pct": None, "median_return_pct": None,
                "p10_return_pct": None, "p90_return_pct": None,
                "note": "Недостаточно исторических доходностей для моделирования"}
    rng = random.Random(seed)
    horizon, runs = 12, 10000
    outcomes = []
    sign = 1 if direction == "LONG" else -1
    for _ in range(runs):
        cumulative = 1.0
        for _ in range(horizon):
            cumulative *= 1.0 + sign * rng.choice(returns)
        outcomes.append((cumulative - 1.0) * 100.0)
    outcomes.sort()
    positive = sum(1 for x in outcomes if x > 0)
    def percentile(p):
        return outcomes[min(len(outcomes)-1, int((len(outcomes)-1)*p))]
    return {"runs": runs, "horizon_bars": horizon,
            "probability_positive_pct": round(100 * positive / runs, 2),
            "median_return_pct": round(percentile(0.5), 3),
            "p10_return_pct": round(percentile(0.1), 3),
            "p90_return_pct": round(percentile(0.9), 3),
            "note": "Bootstrap по последним 60 часовым доходностям; не учитывает будущие новости и не предсказывает цену"}


def risk_plan(candidate, balance):
    price, atr_v, direction = candidate["price"], candidate["atr"], candidate["direction"]
    stop_distance = ATR_STOP_MULTIPLE * atr_v
    stop = price - stop_distance if direction == "LONG" else price + stop_distance
    target = price + REWARD_RISK * stop_distance if direction == "LONG" else price - REWARD_RISK * stop_distance
    risk_budget = balance * RISK_FRACTION
    risk_per_unit = stop_distance + price * (FEE_PER_SIDE * 2 + SLIPPAGE["stress"] * 2)
    quantity_by_risk = risk_budget / risk_per_unit
    quantity_by_notional = balance * MAX_NOTIONAL_FRACTION / price
    quantity = min(quantity_by_risk, quantity_by_notional)
    notional = quantity * price
    planned_loss = quantity * stop_distance + notional * (FEE_PER_SIDE * 2 + SLIPPAGE["stress"] * 2)
    return {"entry_reference": price, "stop": stop, "target": target,
            "quantity": quantity, "notional_usdt": notional,
            "risk_budget_usdt": risk_budget, "planned_loss_stress_usdt": planned_loss,
            "risk_pct_balance": 100 * planned_loss / balance if balance else 0,
            "reward_risk": REWARD_RISK}


def fresh_state():
    accounts = {}
    for scenario in SLIPPAGE:
        accounts[scenario] = {"balance": START_BALANCE, "realized_pnl": 0.0,
                              "positions": {}, "trades": []}
    return {"version": 1, "mode": "PAPER_ONLY_NO_ORDERS",
            "created_utc": utc_now(), "starting_balance_usdt": START_BALANCE,
            "last_processed": {}, "accounts": accounts, "decision_log": []}


def load_state():
    if not os.path.exists(STATE_PATH):
        return fresh_state()
    with open(STATE_PATH, "r", encoding="utf-8") as f:
        state = json.load(f)
    if state.get("version") != 1 or state.get("mode") != "PAPER_ONLY_NO_ORDERS":
        raise RuntimeError("Unexpected state format; refusing to overwrite")
    if state.get("starting_balance_usdt") != START_BALANCE:
        raise RuntimeError("Starting balance changed; refusing to reuse old state")
    return state


def adverse_price(price, direction, entry, slip):
    return price * (1 + slip if (direction == "LONG") == entry else 1 - slip)


def update_positions(state, symbol, candles):
    for scenario, account in state["accounts"].items():
        pos = account["positions"].get(symbol)
        if not pos:
            continue
        exit_price, reason, exit_candle = None, None, None
        # Walk every unseen closed candle chronologically; if stop and target
        # are both touched in one candle, conservatively assume the stop first.
        for candle in candles:
            if candle["ts"] < int(pos["entry_ts"]):
                continue
            if pos["direction"] == "LONG":
                if candle["low"] <= pos["stop"]:
                    exit_price, reason, exit_candle = pos["stop"], "STOP", candle
                elif candle["high"] >= pos["target"]:
                    exit_price, reason, exit_candle = pos["target"], "TARGET", candle
            else:
                if candle["high"] >= pos["stop"]:
                    exit_price, reason, exit_candle = pos["stop"], "STOP", candle
                elif candle["low"] <= pos["target"]:
                    exit_price, reason, exit_candle = pos["target"], "TARGET", candle
            if exit_price is not None:
                break
        if exit_price is None:
            continue
        fill = adverse_price(exit_price, pos["direction"], False, SLIPPAGE[scenario])
        qty = pos["quantity"]
        side = 1 if pos["direction"] == "LONG" else -1
        gross = side * (fill - pos["entry_fill"]) * qty
        fees = pos["entry_fee"] + abs(fill * qty) * FEE_PER_SIDE
        net = gross - fees
        account["balance"] += net
        account["realized_pnl"] += net
        account["trades"].append({"symbol": symbol, "direction": pos["direction"],
                                  "entry_ts": pos["entry_ts"], "exit_ts": exit_candle["ts"],
                                  "entry": pos["entry_fill"], "exit": fill, "quantity": qty,
                                  "notional_usdt": pos["notional_usdt"], "reason": reason,
                                  "fees_usdt": fees, "net_pnl_usdt": net,
                                  "balance_after_usdt": account["balance"], "scenario": scenario})
        del account["positions"][symbol]

def agent_report(candidate, news, mood, sim, skeptic, chief):
    return {
        "Разведчик": {"verdict": "FOUND" if candidate["direction"] != "NONE" else "NO_SETUP",
                      "reason": candidate["reason"], "score": candidate["score"]},
        "Новости": {"mood": news["mood"], "score": news["score"],
                    "headlines": news["headlines"]},
        "Настроение": mood,
        "Графики": {"direction": candidate["direction"], "price": candidate.get("price"),
                    "rsi": candidate.get("rsi"), "atr": candidate.get("atr")},
        "Машина времени": sim,
        "Скептик": skeptic,
        "Шеф": chief
    }


def evaluate_candidate(symbol, snapshot, news_items, fng, account_balance, ticker):
    candidate = scan_market(symbol, snapshot)
    if candidate["direction"] != "NONE":
        signal_close_ts = int(snapshot["candle_ts"]) + 3600000
        age_ms = int(ticker["ts"]) - signal_close_ts
        if age_ms < 0 or age_ms > 30 * 60 * 1000:
            return None, {"symbol": symbol, "decision": "NO_TRADE",
                          "reason": "Сигнал устарел или время котировки некорректно",
                          "signal_age_ms": age_ms}
        candidate["price"] = float(ticker["price"])
        candidate["quote_ts"] = int(ticker["ts"])
        if candidate["direction"] == "LONG" and candidate["price"] <= snapshot["price"] - 0.75 * snapshot["atr14"]:
            return None, {"symbol": symbol, "decision": "NO_TRADE", "reason": "Цена ушла против сигнала; вход пропущен"}
        if candidate["direction"] == "SHORT" and candidate["price"] >= snapshot["price"] + 0.75 * snapshot["atr14"]:
            return None, {"symbol": symbol, "decision": "NO_TRADE", "reason": "Цена ушла против сигнала; вход пропущен"}
    if candidate["direction"] == "NONE":
        return None, {"symbol": symbol, "decision": "NO_TRADE",
                      "reason": candidate["reason"], "agents": {"Разведчик": candidate}}
    news = news_for_symbol(symbol, news_items)
    mood = mood_check(fng, candidate["direction"])
    sim = time_machine(snapshot["returns_60"], candidate["direction"], snapshot["candle_ts"])
    reasons = []
    if candidate["score"] < 3:
        reasons.append("Слабый технический балл")
    if not news_items:
        reasons.append("Нет подтверждённых новостных данных; Скептик блокирует вход")
    if news["mood"] == "negative" and candidate["direction"] == "LONG":
        reasons.append("Негативный новостной фон против LONG")
    if news["mood"] == "positive" and candidate["direction"] == "SHORT":
        reasons.append("Позитивный новостной фон против SHORT")
    if mood["status"] == "CAUTION":
        reasons.append(mood["note"])
    if sim["probability_positive_pct"] is not None and sim["probability_positive_pct"] < 52:
        reasons.append("Машина времени не показывает достаточного преимущества")
    plan = risk_plan(candidate, account_balance)
    if plan["risk_pct_balance"] > 1.0 + 1e-9:
        reasons.append("Плановый риск с издержками превышает 1% баланса")
    skeptic = {"verdict": "BLOCK" if reasons else "NO_BLOCK",
               "objections": reasons or ["Критических возражений по заданным правилам не найдено"]}
    approved = not reasons
    chief = {"decision": "APPROVE_PAPER" if approved else "REJECT",
             "votes": {"Разведчик": "FOUND", "Новости": news["mood"],
                       "Настроение": mood["status"], "Графики": candidate["direction"],
                       "Скептик": skeptic["verdict"]},
             "reason": "Все обязательные проверки пройдены" if approved else "; ".join(reasons)}
    record = {"symbol": symbol, "direction": candidate["direction"],
              "decision": chief["decision"], "price": candidate["price"],
              "candle_ts": candidate["candle_ts"], "plan": plan,
              "agents": agent_report(candidate, news, mood, sim, skeptic, chief)}
    return (candidate, plan) if approved else None, record


def open_paper_position(state, symbol, candidate, plan):
    for scenario, account in state["accounts"].items():
        if symbol in account["positions"]:
            continue
        slip = SLIPPAGE[scenario]
        fill = adverse_price(plan["entry_reference"], candidate["direction"], True, slip)
        qty = plan["quantity"]
        entry_fee = abs(fill * qty) * FEE_PER_SIDE
        account["positions"][symbol] = {
            "direction": candidate["direction"], "entry_ts": ((int(candidate["quote_ts"]) + 3599999) // 3600000) * 3600000,
            "entry_fill": fill, "quantity": qty, "notional_usdt": fill * qty,
            "stop": plan["stop"], "target": plan["target"], "entry_fee": entry_fee
        }


def build_report(state, decisions, data_errors, news_errors, fng):
    accounts = {}
    for scenario, account in state["accounts"].items():
        accounts[scenario] = {
            "balance_usdt": round(account["balance"], 8),
            "balance_line": russian_balance_line(account["balance"]),
            "realized_pnl_usdt": round(account["realized_pnl"], 8),
            "closed_trades": len(account["trades"]),
            "wins": sum(t["net_pnl_usdt"] > 0 for t in account["trades"]),
            "losses": sum(t["net_pnl_usdt"] < 0 for t in account["trades"]),
            "open_positions": account["positions"],
            "trades": account["trades"][-100:]
        }
    return {"updated_utc": utc_now(), "mode": "PAPER_ONLY_NO_ORDERS",
            "real_orders_enabled": False, "market_data": "OKX public endpoints only",
            "news_sources": NEWS_FEEDS, "fear_greed": fng,
            "starting_balance_usdt_per_scenario": START_BALANCE,
            "risk_limit_pct": RISK_FRACTION * 100,
            "max_notional_pct_balance": MAX_NOTIONAL_FRACTION * 100,
            "time_machine": "10,000 bootstrap paths over 12 hourly bars, using last 60 hourly returns; scenario analysis only",
            "agents": AGENTS, "decisions_this_run": decisions,
            "recent_decisions": state["decision_log"][-10:],
            "data_errors": data_errors, "news_errors": news_errors,
            "accounts": accounts}


def russian_balance_line(value):
    cents_total = int(round(value * 100))
    whole, cents = divmod(cents_total, 100)
    units_m = ["ноль", "один", "два", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять",
               "десять", "одиннадцать", "двенадцать", "тринадцать", "четырнадцать", "пятнадцать",
               "шестнадцать", "семнадцать", "восемнадцать", "девятнадцать"]
    units_f = ["ноль", "одна", "две", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять",
               "десять", "одиннадцать", "двенадцать", "тринадцать", "четырнадцать", "пятнадцать",
               "шестнадцать", "семнадцать", "восемнадцать", "девятнадцать"]
    tens = ["", "", "двадцать", "тридцать", "сорок", "пятьдесят", "шестьдесят", "семьдесят", "восемьдесят", "девяносто"]
    hundreds = ["", "сто", "двести", "триста", "четыреста", "пятьсот", "шестьсот", "семьсот", "восемьсот", "девятьсот"]
    def chunk(n, feminine=False):
        words = []
        if n >= 100:
            words.append(hundreds[n // 100])
            n %= 100
        if n >= 20:
            words.append(tens[n // 10])
            n %= 10
        if n:
            words.append((units_f if feminine else units_m)[n])
        return " ".join(words) if words else "ноль"
    if whole >= 1_000_000:
        words = chunk(whole // 1_000_000) + " миллионов " + chunk(whole % 1_000_000)
    elif whole >= 1000:
        thousands = whole // 1000
        last, last2 = thousands % 10, thousands % 100
        noun = "тысяча" if last == 1 and last2 != 11 else "тысячи" if 2 <= last <= 4 and not 12 <= last2 <= 14 else "тысяч"
        words = chunk(thousands, True) + " " + noun
        if whole % 1000:
            words += " " + chunk(whole % 1000)
    else:
        words = chunk(whole)
    last, last2 = whole % 10, whole % 100
    noun = "доллар" if last == 1 and last2 != 11 else "доллара" if 2 <= last <= 4 and not 12 <= last2 <= 14 else "долларов"
    words += " " + noun
    if cents:
        words += f" и {cents} центов"
    return f"ИТОГ: {value:,.2f} USDT ({words})"


def render_markdown(report):
    lines = ["# Crypto Trading Room AI — виртуальный отчёт", "",
             f"Обновлено UTC: {report['updated_utc']}", "",
             "**Режим:** только виртуальная торговля. Реальные ордера отключены.",
             "**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.",
             f"**Баланс:** {START_BALANCE:.2f} USDT на каждый сценарий издержек.",
             "**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.",
             "**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.", "",
             "## Решения шести агентов", ""]
    if not report["decisions_this_run"]:
        lines.append("В этом цикле нет новых торговых кандидатов. Ниже показаны последние сохранённые решения.")
    for item in (report["decisions_this_run"] or report.get("recent_decisions", [])):
        lines.extend([f"### {item['symbol']} — {item['decision']}",
                      f"- Направление: {item.get('direction', '—')}",
                      f"- Причина: {item.get('agents', {}).get('Шеф', {}).get('reason', item.get('reason', '—'))}"])
        agents = item.get("agents", {})
        for name in AGENTS:
            if name in agents:
                lines.append(f"- **{name}:** {json.dumps(agents[name], ensure_ascii=False)[:700]}")
        lines.append("")
    lines.extend(["## Виртуальные счета", ""])
    for scenario, account in report["accounts"].items():
        lines.extend([f"### {scenario.title()} costs",
                      f"- Закрытые сделки: {account['closed_trades']} | прибыльные: {account['wins']} | убыточные: {account['losses']}",
                      f"- Реализованный PnL: {account['realized_pnl_usdt']:+.4f} USDT",
                      f"- Открытые позиции: {len(account['open_positions'])}",
                      f"- {account['balance_line']}", ""])
    if report["data_errors"]:
        lines.extend(["## Ошибки получения данных", *[f"- {x}" for x in report["data_errors"]], ""])
    if report["news_errors"]:
        lines.extend(["## Недоступные новостные источники", *[f"- {x}" for x in report["news_errors"]], ""])
    lines.extend(["## Важные ограничения",
                  "- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.",
                  "- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.",
                  "- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.",
                  "- Два сценария издержек — отдельные счета; их нельзя складывать.",
                  "- Результаты симуляции не являются финансовой рекомендацией.", ""])
    return "\n".join(lines)


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def run_live_cycle(state_path=STATE_PATH, report_json=REPORT_JSON, report_md=REPORT_MD):
    global STATE_PATH, REPORT_JSON, REPORT_MD
    STATE_PATH, REPORT_JSON, REPORT_MD = state_path, report_json, report_md
    state = load_state()
    news_items, news_errors = fetch_news()
    fng = fetch_fear_greed()
    decisions, errors = [], []
    for symbol in SYMBOLS:
        try:
            candles = fetch_candles(symbol)
            update_positions(state, symbol, candles)
            snap = market_snapshot(candles)
            ticker = fetch_ticker(symbol)
            if state["last_processed"].get(symbol) == snap["candle_ts"]:
                continue
            state["last_processed"][symbol] = snap["candle_ts"]
            primary = min(account["balance"] for account in state["accounts"].values())
            if any(symbol in account["positions"] for account in state["accounts"].values()):
                decisions.append({"symbol": symbol, "decision": "NO_TRADE_ALREADY_OPEN",
                                  "reason": "Уже есть открытая виртуальная позиция в одном из сценариев"})
                continue
            approved, record = evaluate_candidate(symbol, snap, news_items, fng, primary, ticker)
            decisions.append(record)
            if approved:
                candidate, plan = approved
                open_paper_position(state, symbol, candidate, plan)
                record["decision"] = "OPENED_VIRTUALLY"
            state["decision_log"].append(record)
            state["decision_log"] = state["decision_log"][-500:]
        except Exception as exc:
            errors.append(f"{symbol}: {type(exc).__name__}: {str(exc)[:200]}")
    report = build_report(state, decisions, errors, news_errors, fng)
    save(STATE_PATH, state)
    save(REPORT_JSON, report)
    os.makedirs(os.path.dirname(REPORT_MD) or ".", exist_ok=True)
    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write(render_markdown(report))
    return report


def main():
    report = run_live_cycle()
    print(json.dumps({"updated_utc": report["updated_utc"],
                      "decisions": report["decisions_this_run"],
                      "accounts": report["accounts"],
                      "data_errors": report["data_errors"],
                      "news_errors": report["news_errors"]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
