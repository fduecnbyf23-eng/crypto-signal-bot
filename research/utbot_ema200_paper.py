#!/usr/bin/env python3
"""Independent EMA200 + UT Bot paper strategy. No real orders are placed."""

import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from research.paper_entry_window import classify_entry_window

SYMBOLS = ["BTC-USDT", "ETH-USDT", "SOL-USDT", "BNB-USDT", "XRP-USDT"]
PRIORITY = {"BTC-USDT": 0, "ETH-USDT": 1, "BNB-USDT": 2, "SOL-USDT": 3, "XRP-USDT": 4}
BAR = "5m"
BAR_MS = 5 * 60 * 1000
EXPIRY_MS = 10 * 60 * 1000
UT_KEY_VALUE = 2.5
UT_ATR_PERIOD = 14
EMA_PERIOD = 200
RSI_PERIOD = 14
MAX_ACTIVE_TRADES = 1
INITIAL_BALANCE = 1000.0
STAKE_FRACTION = 0.01
WIN_PAYOUT = 0.80
BODY_ATR_MAX = 1.2
EMA_DISTANCE_LIMITS = {
    "BTC-USDT": 0.006, "ETH-USDT": 0.006, "BNB-USDT": 0.006,
    "SOL-USDT": 0.009, "XRP-USDT": 0.009,
}
LIMIT = "300"

STATE_PATH = "research/utbot_ema200_paper_state.json"
HISTORY_PATH = "research/utbot_ema200_paper_history.json"
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")


def utc_text(timestamp_ms):
    return datetime.fromtimestamp(timestamp_ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def api(url):
    request = urllib.request.Request(url, headers={"User-Agent": "CryptoSignalBot-UTBotPaper/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_candles(symbol):
    query = urllib.parse.urlencode({"instId": symbol, "bar": BAR, "limit": LIMIT})
    response = api("https://www.okx.com/api/v5/market/candles?" + query)
    if response.get("code") != "0":
        raise RuntimeError("OKX returned code " + str(response.get("code")))
    rows = sorted(response.get("data", []), key=lambda row: int(row[0]))
    return [{
        "ts": int(row[0]), "open": float(row[1]), "high": float(row[2]),
        "low": float(row[3]), "close": float(row[4]), "confirmed": row[8] == "1",
    } for row in rows]


def calculate_ema(values, period):
    if not values:
        return []
    alpha = 2.0 / (period + 1.0)
    result = [float(values[0])]
    for value in values[1:]:
        result.append(float(value) * alpha + result[-1] * (1.0 - alpha))
    return result


def calculate_atr(candles, period):
    """TradingView-style Wilder RMA of true range, seeded by an SMA."""
    if not candles:
        return []
    true_ranges = []
    for index, candle in enumerate(candles):
        if index == 0:
            true_ranges.append(candle["high"] - candle["low"])
        else:
            previous_close = candles[index - 1]["close"]
            true_ranges.append(max(
                candle["high"] - candle["low"],
                abs(candle["high"] - previous_close),
                abs(candle["low"] - previous_close),
            ))
    result = [None] * len(candles)
    if len(true_ranges) < period:
        return result
    seed_index = period - 1
    current = sum(true_ranges[:period]) / period
    result[seed_index] = current
    for index in range(seed_index + 1, len(true_ranges)):
        current = (current * (period - 1) + true_ranges[index]) / period
        result[index] = current
    return result


def calculate_rsi(values, period=RSI_PERIOD):
    """Wilder RSI calculated from ordinary candle closes."""
    result = [None] * len(values)
    if len(values) <= period:
        return result
    gains = []
    losses = []
    for index in range(1, len(values)):
        change = float(values[index]) - float(values[index - 1])
        gains.append(max(change, 0.0))
        losses.append(max(-change, 0.0))
    average_gain = sum(gains[:period]) / period
    average_loss = sum(losses[:period]) / period

    def rsi_value(gain, loss):
        if loss == 0:
            return 100.0 if gain > 0 else 50.0
        relative_strength = gain / loss
        return 100.0 - (100.0 / (1.0 + relative_strength))

    result[period] = rsi_value(average_gain, average_loss)
    for index in range(period + 1, len(values)):
        change_index = index - 1
        average_gain = (average_gain * (period - 1) + gains[change_index]) / period
        average_loss = (average_loss * (period - 1) + losses[change_index]) / period
        result[index] = rsi_value(average_gain, average_loss)
    return result


def calculate_ut_signals(candles, key_value=UT_KEY_VALUE, atr_period=UT_ATR_PERIOD):
    """UT Bot flips using ordinary Japanese candle close, never Heikin Ashi."""
    atr_values = calculate_atr(candles, atr_period)
    stops = [None] * len(candles)
    signals = [None] * len(candles)
    for index, candle in enumerate(candles):
        atr_value = atr_values[index]
        if atr_value is None:
            continue
        previous_stop = stops[index - 1] if index > 0 else None
        if previous_stop is None:
            previous_stop = 0.0
        close = candle["close"]
        previous_close = candles[index - 1]["close"] if index > 0 else close
        loss = key_value * atr_value
        if close > previous_stop and previous_close > previous_stop:
            stop = max(previous_stop, close - loss)
        elif close < previous_stop and previous_close < previous_stop:
            stop = min(previous_stop, close + loss)
        elif close > previous_stop:
            stop = close - loss
        else:
            stop = close + loss
        stops[index] = stop
        previous_real_stop = stops[index - 1] if index > 0 else None
        if previous_real_stop is None:
            continue
        if previous_close <= previous_real_stop and close > stop:
            signals[index] = "BUY"
        elif previous_close >= previous_real_stop and close < stop:
            signals[index] = "SELL"
    return signals


def trend_filter(signal, close, ema_value):
    if signal == "BUY" and close > ema_value:
        return "BUY"
    if signal == "SELL" and close < ema_value:
        return "SELL"
    return None


def passes_entry_filters(symbol, direction, candle, atr_value, ema_now, ema_five_bars_ago, rsi_value):
    if atr_value is None or atr_value <= 0 or rsi_value is None or ema_now <= 0:
        return False
    body_size = abs(candle["close"] - candle["open"])
    if body_size > BODY_ATR_MAX * atr_value:
        return False
    max_distance = EMA_DISTANCE_LIMITS[symbol]
    if abs(candle["close"] - ema_now) / ema_now > max_distance:
        return False
    if direction == "BUY":
        if ema_now <= ema_five_bars_ago or not (50.0 <= rsi_value <= 68.0):
            return False
    elif direction == "SELL":
        if ema_now >= ema_five_bars_ago or not (32.0 <= rsi_value <= 50.0):
            return False
    else:
        return False
    return True


def candidate_sort_key(candidate):
    return (candidate["body_atr"], candidate["priority_index"])


def classify_expiry(direction, entry_price, expiry_price):
    if expiry_price == entry_price:
        return "DRAW"
    if direction == "BUY":
        return "WIN" if expiry_price > entry_price else "LOSS"
    return "WIN" if expiry_price < entry_price else "LOSS"


def paper_balance(history):
    """Balance starts at deployment; only explicitly accounted trades affect it."""
    return INITIAL_BALANCE + sum(
        float(item.get("pnl_usdt", 0.0))
        for item in history
        if item.get("accounting_enabled")
        and item.get("status") in ("WIN", "LOSS", "DRAW")
    )


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return default


def save_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary_path = path + ".tmp"
    with open(temporary_path, "w", encoding="utf-8") as file:
        json.dump(value, file, ensure_ascii=False, indent=2)
    os.replace(temporary_path, path)


def send_telegram(message):
    if not TOKEN or not CHAT_ID:
        print("Telegram secrets are not configured; message not sent.")
        return False
    url = "https://api.telegram.org/bot" + TOKEN + "/sendMessage"
    body = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": message}).encode("utf-8")
    request = urllib.request.Request(url, data=body)
    with urllib.request.urlopen(request, timeout=20) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not result.get("ok"):
        raise RuntimeError("Telegram did not accept the message")
    return True


def signal_key(symbol, signal_ts, direction):
    return symbol + "|" + str(signal_ts) + "|" + direction


def has_active_trade(state, history):
    return bool(state.get("pending_entries")) or sum(
        1 for item in history if item.get("status") == "PENDING"
    ) >= MAX_ACTIVE_TRADES



def expiry_is_due(now_ms, expiry_ts):
    return now_ms >= int(expiry_ts)


def notify_pending_signal(state):
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    for candidate in state.get("pending_entries", []):
        if candidate.get("signal_notified", False):
            continue
        window_status, _ = classify_entry_window(
            int(candidate["expected_entry_bar"]), now_ms
        )
        if window_status == "MISSED":
            continue
        message = (
            "📡 НОВЫЙ PAPER SIGNAL — EMA 200 + UT Bot\\n"
            + candidate["symbol"] + "\\n"
            + "Направление: " + candidate["direction"] + "\\n"
            + "EMA 200: " + format(candidate["ema200"], ".8f") + "\\n"
            + "RSI(14): " + format(candidate["rsi14"], ".2f") + "\\n"
            + "Тело/ATR: " + format(candidate["body_atr"], ".3f") + "\\n"
            + "Закрытие сигнальной свечи: " + format(candidate["signal_close"], ".8f") + "\\n"
            + "Время сигнала: " + utc_text(candidate["signal_bar"]) + "\\n"
            + "Плановый виртуальный вход: " + utc_text(candidate["expected_entry_bar"]) + "\\n"
            + "Экспирация: 10 минут. Только бумажная торговля."
        )
        try:
            if send_telegram(message):
                candidate["signal_notified"] = True
        except Exception as error:
            print(candidate["symbol"], "Telegram signal notification failed:", error)


def resolve_expired_trades(history, candles_by_symbol, now_ms):
    """Resolve only once expiry time has arrived, using the expiry candle open."""
    for trade in history:
        if trade.get("status") != "PENDING":
            continue
        expiry_ts = int(trade["expiry_bar"])
        if not expiry_is_due(now_ms, expiry_ts):
            continue
        expiry_candle = next(
            (item for item in candles_by_symbol.get(trade["symbol"], [])
             if item["ts"] == expiry_ts),
            None,
        )
        if expiry_candle is None:
            continue
        expiry_price = expiry_candle["open"]
        outcome = classify_expiry(trade["direction"], trade["entry_price"], expiry_price)
        trade["expiry_price"] = expiry_price
        trade["status"] = outcome
        trade["resolved_time_utc"] = utc_text(expiry_ts)
        trade["result_notified"] = False
        if trade.get("accounting_enabled"):
            stake = float(trade.get("stake_usdt", 0.0))
            trade["pnl_usdt"] = (
                stake * WIN_PAYOUT if outcome == "WIN"
                else -stake if outcome == "LOSS"
                else 0.0
            )


def notify_results(history):
    """Retry result messages until Telegram confirms delivery."""
    for trade in history:
        if trade.get("status") not in ("WIN", "LOSS", "DRAW"):
            continue
        if trade.get("result_notified") is not False:
            continue
        pnl_line = (
            f"Виртуальный PnL: {trade['pnl_usdt']:+.4f} USDT"
            if trade.get("accounting_enabled")
            else "Денежный учёт: сделка открыта до начала учёта"
        )
        message = (
            "⏱ PAPER RESULT — EMA 200 + UT Bot\n"
            + trade["symbol"] + " " + trade["direction"] + "\n"
            + "Результат: " + trade["status"] + "\n"
            + "Вход: " + format(trade["entry_price"], ".8f") + "\n"
            + "Цена через 10 минут: " + format(trade["expiry_price"], ".8f") + "\n"
            + pnl_line + "\n"
            + "Баланс: " + format(paper_balance(history), ".2f") + " USDT\n"
            + "Только виртуальная сделка."
        )
        try:
            if send_telegram(message):
                trade["result_notified"] = True
        except Exception as error:
            print(trade["symbol"], "Telegram result notification failed:", error)


def scan_symbol(symbol, candles, last_scanned, common_closed_ts, history, pending_entries):
    closed = [item for item in candles if item["confirmed"]]
    if len(closed) < EMA_PERIOD + UT_ATR_PERIOD + 6:
        print(symbol, "not enough closed 5m candles")
        return None, (closed[-1]["ts"] if closed else last_scanned)

    latest_ts = closed[-1]["ts"]
    if last_scanned is None:
        print(symbol, "initialized at", utc_text(latest_ts))
        return None, latest_ts

    # Only compare the same latest fully closed 5m bar across all five symbols.
    if latest_ts != common_closed_ts or latest_ts <= int(last_scanned):
        return None, latest_ts

    known_keys = {
        signal_key(item["symbol"], item["signal_bar"], item["direction"])
        for item in history
    }
    known_keys.update(
        signal_key(item["symbol"], item["signal_bar"], item["direction"])
        for item in pending_entries
    )
    index = len(closed) - 1
    raw_signal = calculate_ut_signals(closed)[index]
    if raw_signal is None:
        return None, latest_ts

    closes = [item["close"] for item in closed]
    ema_values = calculate_ema(closes, EMA_PERIOD)
    atr_values = calculate_atr(closed, UT_ATR_PERIOD)
    rsi_values = calculate_rsi(closes, RSI_PERIOD)
    direction = trend_filter(raw_signal, closes[index], ema_values[index])
    if direction is None or index < 5:
        return None, latest_ts

    key = signal_key(symbol, latest_ts, direction)
    if key in known_keys:
        return None, latest_ts

    atr_value = atr_values[index]
    rsi_value = rsi_values[index]
    if not passes_entry_filters(
        symbol, direction, closed[index], atr_value, ema_values[index],
        ema_values[index - 5], rsi_value,
    ):
        return None, latest_ts

    body_size = abs(closed[index]["close"] - closed[index]["open"])
    return {
        "symbol": symbol,
        "direction": direction,
        "signal_bar": latest_ts,
        "ema200": ema_values[index],
        "signal_close": closed[index]["close"],
        "atr14": atr_value,
        "rsi14": rsi_value,
        "body_size": body_size,
        "body_atr": body_size / atr_value,
        "priority_index": PRIORITY[symbol],
        "expected_entry_bar": latest_ts + BAR_MS,
        "signal_notified": False,
    }, latest_ts


def accept_best_candidate(candidates, state, history, candles_by_symbol, now_ms):
    if has_active_trade(state, history) or not candidates:
        return
    candidates.sort(key=candidate_sort_key)
    chosen = candidates[0]
    state["pending_entries"] = [chosen]
    message = (
        "📡 НОВЫЙ PAPER SIGNAL — EMA 200 + UT Bot\n"
        + chosen["symbol"] + "\n"
        + "Направление: " + chosen["direction"] + "\n"
        + "EMA 200: " + format(chosen["ema200"], ".8f") + "\n"
        + "RSI(14): " + format(chosen["rsi14"], ".2f") + "\n"
        + "Тело/ATR: " + format(chosen["body_atr"], ".3f") + "\n"
        + "Закрытие сигнальной свечи: " + format(chosen["signal_close"], ".8f") + "\n"
        + "Время сигнала: " + utc_text(chosen["signal_bar"]) + "\n"
        + "Плановый виртуальный вход: " + utc_text(chosen["expected_entry_bar"]) + "\n"
        + "Экспирация: 10 минут. Только бумажная торговля."
    )
    try:
        if send_telegram(message):
            chosen["signal_notified"] = True
    except Exception as error:
        print(chosen["symbol"], "Telegram signal notification failed:", error)


def materialize_pending_entry(state, history, candles_by_symbol, now_ms):
    if not state.get("pending_entries"):
        return
    candidate = state["pending_entries"][0]
    entry_ts = int(candidate["expected_entry_bar"])
    window_status, delay_sec = classify_entry_window(entry_ts, now_ms)

    if window_status == "WAITING":
        return

    if window_status == "MISSED":
        history.append({
            "symbol": candidate["symbol"],
            "direction": candidate["direction"],
            "signal_bar": candidate["signal_bar"],
            "entry_bar": entry_ts,
            "entry_time_utc": utc_text(entry_ts),
            "status": "MISSED",
            "delay_sec": delay_sec,
            "missed_reason": "ENTRY_WINDOW_EXPIRED",
            "paper_only": True,
        })
        state["pending_entries"] = []
        print(
            candidate["symbol"], "paper entry missed:",
            "delay_sec=", delay_sec, "pending entry cleared",
        )
        return

    entry_candle = next(
        (item for item in candles_by_symbol.get(candidate["symbol"], [])
         if item["ts"] == entry_ts),
        None,
    )
    if entry_candle is None or entry_candle.get("confirmed", False):
        return
    stake_usdt = paper_balance(history) * STAKE_FRACTION
    trade = {
        "symbol": candidate["symbol"],
        "direction": candidate["direction"],
        "signal_bar": candidate["signal_bar"],
        "entry_bar": entry_ts,
        "entry_time_utc": utc_text(entry_ts),
        "entry_price": entry_candle["open"],
        "entry_delay_sec": delay_sec,
        "ema200": candidate["ema200"],
        "signal_close": candidate["signal_close"],
        "atr14": candidate["atr14"],
        "rsi14": candidate["rsi14"],
        "body_atr": candidate["body_atr"],
        "expiry_bar": entry_ts + EXPIRY_MS,
        "expiry_time_utc": utc_text(entry_ts + EXPIRY_MS),
        "expiry_price": None,
        "entry_notified": False,
        "stake_usdt": stake_usdt,
        "accounting_enabled": True,
        "result_notified": False,
        "status": "PENDING",
    }
    history.append(trade)
    state["pending_entries"] = []
    print(candidate["symbol"], "paper entry recorded at", utc_text(entry_ts))


def notify_entries(history):
    for trade in history:
        if trade.get("status") != "PENDING" or trade.get("entry_notified", False):
            continue
        entry_message = (
            "🟢 PAPER ENTRY — EMA 200 + UT Bot\n"
            + trade["symbol"] + " " + trade["direction"] + "\n"
            + "Виртуальная цена входа: " + format(trade["entry_price"], ".8f") + "\n"
            + "Время входа: " + trade["entry_time_utc"] + "\n"
            + "Экспирация 10 минут: " + trade["expiry_time_utc"] + "\n"
            + "Только виртуальная сделка."
        )
        try:
            if send_telegram(entry_message):
                trade["entry_notified"] = True
        except Exception as error:
            print(trade["symbol"], "Telegram entry notification failed:", error)


def send_daily_report(state, history):
    report_day = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
    if state.get("last_reported_day") == report_day:
        return
    daily = [
        item for item in history
        if datetime.fromtimestamp(int(item["signal_bar"]) / 1000, timezone.utc).date().isoformat() == report_day
    ]
    wins = sum(1 for item in daily if item["status"] == "WIN")
    losses = sum(1 for item in daily if item["status"] == "LOSS")
    draws = sum(1 for item in daily if item["status"] == "DRAW")
    opened = sum(1 for item in daily if item["status"] == "PENDING")
    missed = sum(1 for item in daily if item["status"] == "MISSED")
    decided = wins + losses + draws
    accuracy = wins / decided * 100 if decided else 0.0
    message = (
        "📊 ОТЧЁТ — EMA 200 + UT BOT ЗА " + report_day + " UTC\n\n"
        + "Всего сигналов: " + str(len(daily)) + "\n"
        + "✅ WIN: " + str(wins) + "\n"
        + "❌ LOSS: " + str(losses) + "\n"
        + "➖ DRAW: " + str(draws) + "\n"
        + "⏳ OPEN: " + str(opened) + "\n"
        + "🚫 MISSED (вход упущен): " + str(missed) + "\n\n"
        + "Успешность: " + format(accuracy, ".1f") + "%\n"
        + "Баланс: " + format(paper_balance(history), ".2f") + " USDT\n"
        + "Только бумажная торговля."
    )
    if not TOKEN or not CHAT_ID:
        print("Daily report not sent: Telegram secrets are missing.")
        return
    send_telegram(message)
    state["last_reported_day"] = report_day


def main():
    state = load_json(STATE_PATH, {
        "version": 2, "last_scanned_bar": {}, "pending_entries": [], "last_reported_day": "",
    })
    state.setdefault("last_scanned_bar", {})
    state.setdefault("pending_entries", [])
    history = load_json(HISTORY_PATH, [])
    candles_by_symbol = {}
    for symbol in SYMBOLS:
        try:
            candles_by_symbol[symbol] = fetch_candles(symbol)
        except Exception as error:
            print(symbol, "fetch error:", error)

    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    resolve_expired_trades(history, candles_by_symbol, now_ms)
    notify_results(history)
    notify_pending_signal(state)
    materialize_pending_entry(
        state, history, candles_by_symbol,
        int(datetime.now(timezone.utc).timestamp() * 1000),
    )
    notify_entries(history)

    latest_closed = {
        symbol: max((item["ts"] for item in rows if item["confirmed"]), default=None)
        for symbol, rows in candles_by_symbol.items()
    }
    valid_latest = [value for value in latest_closed.values() if value is not None]
    common_closed_ts = min(valid_latest) if len(valid_latest) == len(SYMBOLS) else None

    candidates = []
    for symbol in SYMBOLS:
        rows = candles_by_symbol.get(symbol)
        if not rows:
            continue
        candidate, latest_ts = scan_symbol(
            symbol, rows, state["last_scanned_bar"].get(symbol),
            common_closed_ts, history, state["pending_entries"],
        )
        if latest_ts is not None:
            state["last_scanned_bar"][symbol] = latest_ts
        if candidate is not None:
            candidates.append(candidate)

    # All symbols are scanned before selecting one best candidate.
    if not has_active_trade(state, history):
        accept_best_candidate(candidates, state, history, candles_by_symbol, now_ms)
        materialize_pending_entry(
            state, history, candles_by_symbol,
            int(datetime.now(timezone.utc).timestamp() * 1000),
        )
        notify_entries(history)

    send_daily_report(state, history)
    save_json(STATE_PATH, state)
    save_json(HISTORY_PATH, history)

    wins = sum(1 for item in history if item["status"] == "WIN")
    losses = sum(1 for item in history if item["status"] == "LOSS")
    draws = sum(1 for item in history if item["status"] == "DRAW")
    pending = sum(1 for item in history if item["status"] == "PENDING")
    missed = sum(1 for item in history if item["status"] == "MISSED")
    print("UT Bot paper summary:", {
        "WIN": wins, "LOSS": losses, "DRAW": draws,
        "PENDING": pending, "MISSED": missed,
        "active_trades": pending + len(state["pending_entries"]),
    })


if __name__ == "__main__":
    main()
