#!/usr/bin/env python3
"""Independent EMA200 + UT Bot paper strategy. No real orders are placed."""

import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

SYMBOLS = ["BTC-USDT", "ETH-USDT", "SOL-USDT", "BNB-USDT", "XRP-USDT"]
BAR = "5m"
BAR_MS = 5 * 60 * 1000
EXPIRY_MS = 10 * 60 * 1000
UT_KEY_VALUE = 2.0
UT_ATR_PERIOD = 10
EMA_PERIOD = 200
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
    parsed = []
    for row in rows:
        parsed.append({
            "ts": int(row[0]),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "confirmed": row[8] == "1",
        })
    return parsed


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


def calculate_ut_signals(candles, key_value=UT_KEY_VALUE, atr_period=UT_ATR_PERIOD):
    """Return per-bar BUY/SELL flips using standard UT Bot close-source logic."""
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


def classify_expiry(direction, entry_price, expiry_price):
    if expiry_price == entry_price:
        return "DRAW"
    if direction == "BUY":
        return "WIN" if expiry_price > entry_price else "LOSS"
    return "WIN" if expiry_price < entry_price else "LOSS"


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


def process_symbol(symbol, state, history):
    candles = fetch_candles(symbol)
    closed = [candle for candle in candles if candle["confirmed"]]
    if len(closed) < EMA_PERIOD + UT_ATR_PERIOD + 5:
        print(symbol, "not enough closed 5m candles")
        return

    candle_by_ts = {candle["ts"]: candle for candle in candles}
    current_rows = [candle for candle in candles if not candle["confirmed"]]
    current_ts = current_rows[-1]["ts"] if current_rows else None
    ema_values = calculate_ema([candle["close"] for candle in closed], EMA_PERIOD)
    ut_signals = calculate_ut_signals(closed)

    last_scanned = state["last_scanned_bar"].get(symbol)
    if last_scanned is None:
        # Start from now; do not create historical trades on first installation.
        state["last_scanned_bar"][symbol] = closed[-1]["ts"]
        print(symbol, "initialized at", utc_text(closed[-1]["ts"]))
        return

    known_keys = {
        signal_key(item["symbol"], item["signal_bar"], item["direction"])
        for item in history
    }
    known_keys.update(
        signal_key(item["symbol"], item["signal_bar"], item["direction"])
        for item in state["pending_entries"]
    )

    new_indices = [
        index for index, candle in enumerate(closed)
        if candle["ts"] > int(last_scanned)
    ]

    for index in new_indices:
        raw_signal = ut_signals[index]
        if raw_signal is None:
            continue

        direction = trend_filter(raw_signal, closed[index]["close"], ema_values[index])
        if direction is None:
            continue

        signal_ts = closed[index]["ts"]
        key = signal_key(symbol, signal_ts, direction)
        if key in known_keys:
            continue

        state["pending_entries"].append({
            "symbol": symbol,
            "signal_bar": signal_ts,
            "direction": direction,
            "ema200": ema_values[index],
            "signal_close": closed[index]["close"],
            "expected_entry_bar": signal_ts + BAR_MS,
            "signal_notified": False,
        })
        known_keys.add(key)

    state["last_scanned_bar"][symbol] = closed[-1]["ts"]

    # Notify immediately when a signal is detected; do not rely on the
    # Actions runner starting during the next 5m candle.
    remaining_entries = []
    for candidate in state["pending_entries"]:
        if candidate["symbol"] != symbol:
            remaining_entries.append(candidate)
            continue

        expected_ts = candidate["expected_entry_bar"]
        entry_candle = candle_by_ts.get(expected_ts)

        if not candidate.get("signal_notified", False):
            delayed = current_ts is not None and current_ts > expected_ts
            message = (
                "📡 НОВЫЙ PAPER SIGNAL — EMA 200 + UT Bot\n"
                + symbol + "\n"
                + "Направление: " + candidate["direction"] + "\n"
                + "EMA 200: " + format(candidate["ema200"], ".8f") + "\n"
                + "Закрытие сигнальной свечи: " + format(candidate["signal_close"], ".8f") + "\n"
                + "Время сигнала: " + utc_text(candidate["signal_bar"]) + "\n"
                + "Плановый виртуальный вход: следующая 5м свеча, " + utc_text(expected_ts) + "\n"
                + ("Обнаружен с задержкой GitHub Actions; сделка будет рассчитана по историческим свечам.\n" if delayed else "")
                + "Экспирация: 10 минут. Только бумажная торговля."
            )
            try:
                if send_telegram(message):
                    candidate["signal_notified"] = True
            except Exception as error:
                print(symbol, "Telegram signal notification failed:", error)

        # Use the exact next candle's open even if that candle has already closed.
        if entry_candle is not None:
            history.append({
                "symbol": symbol,
                "direction": candidate["direction"],
                "signal_bar": candidate["signal_bar"],
                "entry_bar": expected_ts,
                "entry_time_utc": utc_text(expected_ts),
                "entry_price": entry_candle["open"],
                "ema200": candidate["ema200"],
                "signal_close": candidate["signal_close"],
                "expiry_bar": expected_ts + EXPIRY_MS,
                "expiry_time_utc": utc_text(expected_ts + EXPIRY_MS),
                "expiry_price": None,
                "entry_notified": False,
                "status": "PENDING",
            })
            print(symbol, "paper entry recorded at", utc_text(expected_ts))
        else:
            remaining_entries.append(candidate)

    state["pending_entries"] = remaining_entries

    # Notify about the virtual entry, then resolve at the exact 10m candle open.
    for trade in history:
        if trade["symbol"] != symbol:
            continue

        if trade["status"] == "PENDING" and not trade.get("entry_notified", False):
            entry_message = (
                "🟢 PAPER ENTRY — EMA 200 + UT Bot\n"
                + symbol + " " + trade["direction"] + "\n"
                + "Виртуальная цена входа: " + format(trade["entry_price"], ".8f") + "\n"
                + "Время входа: " + utc_text(trade["entry_bar"]) + "\n"
                + "Экспирация 10 минут: " + trade["expiry_time_utc"] + "\n"
                + "Только виртуальная сделка."
            )
            try:
                if send_telegram(entry_message):
                    trade["entry_notified"] = True
            except Exception as error:
                print(symbol, "Telegram entry notification failed:", error)

        if trade["status"] != "PENDING":
            continue
        expiry_ts = trade["expiry_bar"]
        expiry_candle = candle_by_ts.get(expiry_ts)
        if expiry_candle is None:
            continue

        expiry_price = expiry_candle["open"]
        outcome = classify_expiry(trade["direction"], trade["entry_price"], expiry_price)
        trade["expiry_price"] = expiry_price
        trade["status"] = outcome
        trade["resolved_time_utc"] = utc_text(expiry_ts)
        result_message = (
            "⏱ PAPER RESULT — EMA 200 + UT Bot\n"
            + symbol + " " + trade["direction"] + "\n"
            + "Результат: " + outcome + "\n"
            + "Вход: " + format(trade["entry_price"], ".8f") + "\n"
            + "Цена через 10 минут: " + format(expiry_price, ".8f") + "\n"
            + "Сигнальная свеча: " + utc_text(trade["signal_bar"])
        )
        try:
            send_telegram(result_message)
        except Exception as error:
            print(symbol, "Telegram result notification failed:", error)

def send_daily_report(state, history):
    """Send one UTC daily summary for the active EMA200 + UT Bot paper strategy."""
    from datetime import timedelta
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
    completed = wins + losses
    accuracy = wins / completed * 100 if completed else 0.0

    message = (
        "📊 ОТЧЁТ EMA 200 + UT BOT ЗА " + report_day + " UTC\n\n"
        + "Всего сигналов: " + str(len(daily)) + "\n"
        + "✅ WIN: " + str(wins) + "\n"
        + "❌ LOSS: " + str(losses) + "\n"
        + "➖ DRAW: " + str(draws) + "\n"
        + "⏳ OPEN: " + str(opened) + "\n"
        + "🚫 MISSED (вход упущен): " + str(missed) + "\n\n"
        + "Успешность: " + format(accuracy, ".1f") + "%\n"
        + "Только бумажная торговля."
    )
    if not TOKEN or not CHAT_ID:
        print("Daily report not sent: Telegram secrets are missing.")
        return
    send_telegram(message)
    state["last_reported_day"] = report_day


def main():
    state = load_json(STATE_PATH, {
        "version": 1,
        "last_scanned_bar": {},
        "pending_entries": [],
        "last_reported_day": "",
    })
    history = load_json(HISTORY_PATH, [])
    save_json(STATE_PATH, state)
    save_json(HISTORY_PATH, history)

    for symbol in SYMBOLS:
        try:
            process_symbol(symbol, state, history)
        except Exception as error:
            print(symbol, "processing error:", error)
        finally:
            save_json(STATE_PATH, state)
            save_json(HISTORY_PATH, history)
        time.sleep(0.25)

    send_daily_report(state, history)
    save_json(STATE_PATH, state)

    wins = sum(1 for item in history if item["status"] == "WIN")
    losses = sum(1 for item in history if item["status"] == "LOSS")
    draws = sum(1 for item in history if item["status"] == "DRAW")
    pending = sum(1 for item in history if item["status"] == "PENDING")
    missed = sum(1 for item in history if item["status"] == "MISSED")
    print("UT Bot paper summary:", {
        "WIN": wins, "LOSS": losses, "DRAW": draws,
        "PENDING": pending, "MISSED": missed,
    })


if __name__ == "__main__":
    main()
