#!/usr/bin/env python3
"""EMA200 + UT Bot active Telegram signal engine with virtual outcome tracking."""

import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from research.paper_entry_window import classify_entry_window
from research.market_data_health import validate_okx_candles, notify_market_data_issues

SYMBOLS = ["BTC-USDT", "ETH-USDT", "SOL-USDT", "BNB-USDT", "XRP-USDT"]
SWAP_IDS = {symbol: symbol + "-SWAP" for symbol in SYMBOLS}
PRIORITY = {"BTC-USDT": 0, "ETH-USDT": 1, "BNB-USDT": 2, "SOL-USDT": 3, "XRP-USDT": 4}
BAR = "5m"
BAR_MS = 5 * 60 * 1000
EXPIRY_MS = 10 * 60 * 1000
UT_KEY_VALUE = 2.5
UT_ATR_PERIOD = 14
EMA_PERIOD = 200
HTF_EMA_PERIOD = 200
HTF_BAR = "1H"
RSI_PERIOD = 14
RSI_LONG_MIN = 55.0
RSI_SHORT_MAX = 45.0
ATR_SMA_PERIOD = 50
EMA_DEAD_ZONE = 0.0025
MIN_CLOSED_CANDLES = 300
FETCH_PAGE_SIZE = 200
MAX_ACTIVE_TRADES = 1
BODY_ATR_MAX = 1.2
EMA_DISTANCE_LIMITS = {
    "BTC-USDT": 0.006, "ETH-USDT": 0.006, "BNB-USDT": 0.006,
    "SOL-USDT": 0.009, "XRP-USDT": 0.009,
}
LIMIT = str(FETCH_PAGE_SIZE)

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


def fetch_candle_pages(inst_id, bar, required_closed=MIN_CLOSED_CANDLES):
    """Fetch two 200-candle pages from the OKX perpetual swap market."""
    base_url = "https://www.okx.com/api/v5/market/candles?"
    params = {"instId": inst_id, "bar": bar, "limit": str(FETCH_PAGE_SIZE)}
    first = api(base_url + urllib.parse.urlencode(params))
    if first.get("code") != "0":
        raise RuntimeError("OKX returned code " + str(first.get("code")))
    rows = list(first.get("data", []))
    if not rows:
        raise RuntimeError("OKX returned no candles for " + inst_id)
    oldest_ts = min(int(row[0]) for row in rows)
    params["after"] = str(oldest_ts)
    second = api(base_url + urllib.parse.urlencode(params))
    if second.get("code") != "0":
        raise RuntimeError("OKX pagination failed: " + str(second.get("code")))
    rows.extend(second.get("data", []))
    by_ts = {int(row[0]): row for row in rows}
    ordered = [by_ts[key] for key in sorted(by_ts)]
    candles = [{
        "ts": int(row[0]), "open": float(row[1]), "high": float(row[2]),
        "low": float(row[3]), "close": float(row[4]), "confirmed": row[8] == "1",
    } for row in ordered]
    validate_okx_candles(ordered, inst_id, bar)
    closed = [item for item in candles if item["confirmed"]]
    interval_ms = BAR_MS if bar == BAR else 60 * 60 * 1000
    if len(closed) < required_closed:
        raise RuntimeError(f"{inst_id} {bar}: only {len(closed)} closed candles; need {required_closed}")
    for previous, current in zip(closed, closed[1:]):
        if current["ts"] - previous["ts"] != interval_ms:
            raise RuntimeError(f"{inst_id} {bar}: candle gap between {previous['ts']} and {current['ts']}")
    return candles


def fetch_candles(symbol):
    return fetch_candle_pages(SWAP_IDS[symbol], BAR, MIN_CLOSED_CANDLES)


def fetch_hourly_candles(symbol):
    return fetch_candle_pages(SWAP_IDS[symbol], HTF_BAR, HTF_EMA_PERIOD + 50)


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
    if stops:
        stops[0] = 0.0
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


def higher_timeframe_trend(candles):
    closed = [item for item in candles if item["confirmed"]]
    if len(closed) < HTF_EMA_PERIOD:
        return None
    closes = [item["close"] for item in closed]
    ema_value = calculate_ema(closes, HTF_EMA_PERIOD)[-1]
    return "BUY" if closes[-1] > ema_value else "SELL" if closes[-1] < ema_value else None


def calculate_sma(values, period):
    result = [None] * len(values)
    for index in range(period - 1, len(values)):
        window = values[index - period + 1:index + 1]
        if all(value is not None for value in window):
            result[index] = sum(window) / period
    return result


def passes_entry_filters(symbol, direction, candle, atr_value, atr_sma, ema_now, rsi_value):
    if atr_value is None or atr_value <= 0 or atr_sma is None or atr_sma <= 0:
        return False
    if atr_value < atr_sma or rsi_value is None or ema_now <= 0:
        return False
    if abs(candle["close"] - ema_now) / ema_now <= EMA_DEAD_ZONE:
        return False
    body_size = abs(candle["close"] - candle["open"])
    if body_size > BODY_ATR_MAX * atr_value:
        return False
    # Strict inclusive RSI corridors requested for the EMA200 + UT Bot strategy.
    if direction == "BUY" and not (50.0 <= rsi_value <= 64.5):
        return False
    if direction == "SELL" and not (35.5 <= rsi_value <= 50.0):
        return False
    return direction in ("BUY", "SELL")

def candidate_sort_key(candidate):
    return (candidate["body_atr"], candidate["priority_index"])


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
    print("UT Bot Telegram sendMessage OK:", result.get("result", {}).get("message_id"))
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
    """Send queued signal alerts even when the PAPER entry window has expired."""
    queue = state.setdefault("pending_signal_notifications", [])
    pending = state.setdefault("pending_entries", [])
    notified_keys = set(state.setdefault("notified_signal_keys", []))
    known = {
        signal_key(item["symbol"], item["signal_bar"], item["direction"])
        for item in queue
    }
    for candidate in pending:
        key = signal_key(candidate["symbol"], candidate["signal_bar"], candidate["direction"])
        if key not in known and key not in notified_keys and not candidate.get("signal_notified", False):
            queue.append(dict(candidate))
            known.add(key)

    remaining = []
    for candidate in queue:
        key = signal_key(candidate["symbol"], candidate["signal_bar"], candidate["direction"])
        entry_ts = int(candidate["expected_entry_bar"])
        window_status, delay_sec = classify_entry_window(
            entry_ts, int(datetime.now(timezone.utc).timestamp() * 1000)
        )
        message = (
            "📡 НОВЫЙ СИГНАЛ — EMA 200 + UT Bot\n"
            + candidate["symbol"] + "\n"
            + "Направление: " + candidate["direction"] + "\n"
            + "EMA 200: " + format(candidate["ema200"], ".8f") + "\n"
            + "RSI(14): " + format(candidate["rsi14"], ".2f") + "\n"
            + "Тело/ATR: " + format(candidate["body_atr"], ".3f") + "\n"
            + "Закрытие сигнальной свечи: " + format(candidate["signal_close"], ".8f") + "\n"
            + "Плановый виртуальный вход: " + utc_text(entry_ts) + "\n"
            + "Статус входа: " + window_status + "\n"
            + "Экспирация: 10 минут. Только сигналы; реальные ордера не открываются."
        )
        try:
            if send_telegram(message):
                notified_keys.add(key)
                for item in pending:
                    if signal_key(item["symbol"], item["signal_bar"], item["direction"]) == key:
                        item["signal_notified"] = True
            else:
                remaining.append(candidate)
        except Exception as error:
            print(candidate["symbol"], "Telegram signal notification failed:", error)
            remaining.append(candidate)
    state["pending_signal_notifications"] = remaining
    state["notified_signal_keys"] = sorted(notified_keys)[-5000:]


def fetch_expiry_close(symbol, expiry_ts, attempts=3):
    """Fetch the exact closed 5m kline ending at expiry, retrying transient failures."""
    target_candle_ts = int(expiry_ts) - BAR_MS
    for attempt in range(1, attempts + 1):
        try:
            # Query OKX historical 5m klines for the exact candle ending at expiry.
            params = {
                "instId": SWAP_IDS[symbol],
                "bar": BAR,
                "after": str(target_candle_ts + 1),
                "limit": "100",
            }
            payload = api(
                "https://www.okx.com/api/v5/market/history-candles?"
                + urllib.parse.urlencode(params)
            )
            if payload.get("code") != "0":
                raise RuntimeError("OKX history-candles returned code " + str(payload.get("code")))
            row = next(
                (item for item in payload.get("data", [])
                 if int(item[0]) == target_candle_ts and item[8] == "1"),
                None,
            )
            if row is not None:
                return float(row[4])
            print(symbol, "expiry history kline not confirmed yet; attempt", attempt, "of", attempts)
        except Exception as error:
            print(symbol, "expiry kline fetch failed; attempt", attempt, "of", attempts, error)
        if attempt < attempts:
            time.sleep(attempt)
    return None


def notify_unreported_results(history):
    """Retry Telegram result delivery until Telegram confirms acceptance."""
    for trade in history:
        if trade.get("status") not in ("WIN", "LOSS", "DRAW"):
            continue
        if trade.get("result_notified", False):
            continue
        expiry_price = trade.get("expiry_price")
        if expiry_price is None:
            continue
        result_message = (
            "⏱ РЕЗУЛЬТАТ СИГНАЛА — EMA 200 + UT Bot\n"
            + trade["symbol"] + " " + trade["direction"] + "\n"
            + "Результат: " + trade["status"] + "\n"
            + "Вход: " + format(trade["entry_price"], ".8f") + "\n"
            + "Цена закрытия через 10 минут: " + format(expiry_price, ".8f") + "\n"
            + "Сигнальная свеча: " + utc_text(trade["signal_bar"])
        )
        try:
            if send_telegram(result_message):
                trade["result_notified"] = True
        except Exception as error:
            print(trade["symbol"], "Telegram result notification failed; will retry:", error)


def resolve_expired_trades(history, candles_by_symbol, now_ms):
    """Resolve at expiry using the close of the 5m kline that ends at expiry."""
    for trade in history:
        if trade.get("status") != "PENDING":
            continue
        expiry_ts = int(trade["expiry_bar"])
        if not expiry_is_due(now_ms, expiry_ts):
            continue
        expiry_price = fetch_expiry_close(trade["symbol"], expiry_ts, attempts=3)
        if expiry_price is None:
            # Keep PENDING; the next scheduled cycle will retry the exact kline.
            continue
        outcome = classify_expiry(trade["direction"], trade["entry_price"], expiry_price)
        trade["expiry_price"] = expiry_price
        trade["status"] = outcome
        trade["resolved_time_utc"] = utc_text(expiry_ts)
        trade["result_notified"] = False



def scan_symbol(symbol, candles, hourly_candles, last_scanned, common_closed_ts, history, pending_entries):
    closed = [item for item in candles if item["confirmed"]]
    if len(closed) < MIN_CLOSED_CANDLES:
        print(symbol, "not enough closed 5m candles")
        return None, (closed[-1]["ts"] if closed else last_scanned)
    if any(b["ts"] - a["ts"] != BAR_MS for a, b in zip(closed, closed[1:])):
        print(symbol, "5m candle series has a gap; skipping signal calculation")
        return None, closed[-1]["ts"]
    htf_direction = higher_timeframe_trend(hourly_candles or [])
    if htf_direction is None:
        print(symbol, "1H trend unavailable; skipping")
        return None, closed[-1]["ts"]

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
    if direction is None or direction != htf_direction:
        return None, latest_ts

    key = signal_key(symbol, latest_ts, direction)
    if key in known_keys:
        return None, latest_ts

    atr_value = atr_values[index]
    atr_sma = calculate_sma(atr_values, ATR_SMA_PERIOD)[index]
    rsi_value = rsi_values[index]
    if not passes_entry_filters(
        symbol, direction, closed[index], atr_value, atr_sma,
        ema_values[index], rsi_value,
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
        "atr_sma50": atr_sma,
        "htf_trend": htf_direction,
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
    chosen = dict(candidates[0])
    key = signal_key(chosen["symbol"], chosen["signal_bar"], chosen["direction"])
    chosen["signal_notified"] = key in set(state.get("notified_signal_keys", []))
    state["pending_entries"] = [chosen]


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
            candidate["symbol"], "signal entry missed:",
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
        "status": "PENDING",
    }
    history.append(trade)
    state["pending_entries"] = []
    print(candidate["symbol"], "virtual entry recorded at", utc_text(entry_ts))


def notify_entries(history):
    for trade in history:
        if trade.get("status") != "PENDING" or trade.get("entry_notified", False):
            continue
        entry_message = (
            "🟢 ВИРТУАЛЬНЫЙ ВХОД ПО СИГНАЛУ — EMA 200 + UT Bot\n"
            + trade["symbol"] + " " + trade["direction"] + "\n"
            + "Виртуальная цена входа: " + format(trade["entry_price"], ".8f") + "\n"
            + "Время входа: " + trade["entry_time_utc"] + "\n"
            + "Экспирация 10 минут: " + trade["expiry_time_utc"] + "\n"
            + "Виртуальный учёт результата; реальная сделка не открывается."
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
        if item.get("status") != "MISSED"
        and datetime.fromtimestamp(int(item["signal_bar"]) / 1000, timezone.utc).date().isoformat() == report_day
    ]
    wins = sum(1 for item in daily if item["status"] == "WIN")
    losses = sum(1 for item in daily if item["status"] == "LOSS")
    ambiguous = sum(1 for item in daily if item["status"] == "AMBIGUOUS")
    opened = sum(1 for item in daily if item["status"] in ("PENDING", "OPEN"))
    total = wins + losses + ambiguous + opened
    message = (
        "📊 ОТЧЁТ — 🤖 EMA 200 + UT BOT\nДата: " + report_day + " UTC\n\n"
        + "Всего сигналов: " + str(total) + "\n"
        + "✅ WIN: " + str(wins) + "\n"
        + "❌ LOSS: " + str(losses) + "\n"
        + "⏳ OPEN: " + str(opened) + "\n"
        + "⚠️ AMBIGUOUS: " + str(ambiguous)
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
    hourly_by_symbol = {}
    market_data_issues = []
    for symbol in SYMBOLS:
        try:
            candles_by_symbol[symbol] = fetch_candles(symbol)
            hourly_by_symbol[symbol] = fetch_hourly_candles(symbol)
        except Exception as error:
            print(symbol, "market-data fetch/validation error:", error)
            market_data_issues.append(f"{symbol}|{BAR}/{HTF_BAR}|{error}")

    notify_market_data_issues(send_telegram, "EMA 200 + UT Bot", market_data_issues, "research/utbot_market_health.json")

    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    resolve_expired_trades(history, candles_by_symbol, now_ms)
    notify_unreported_results(history)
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
            symbol, rows, hourly_by_symbol.get(symbol),
            state["last_scanned_bar"].get(symbol),
            common_closed_ts, history, state["pending_entries"],
        )
        if latest_ts is not None:
            state["last_scanned_bar"][symbol] = latest_ts
        if candidate is not None:
            candidates.append(candidate)

    # All symbols are scanned before selecting one best candidate.
    # Queue and send every newly detected signal, regardless of open PAPER positions.
    notification_keys = {
        signal_key(item["symbol"], item["signal_bar"], item["direction"])
        for item in state.setdefault("pending_signal_notifications", [])
    }
    for candidate in candidates:
        key = signal_key(candidate["symbol"], candidate["signal_bar"], candidate["direction"])
        if key not in notification_keys:
            state["pending_signal_notifications"].append(dict(candidate))
            notification_keys.add(key)
    notify_pending_signal(state)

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
    print("UT Bot signal strategy summary:", {
        "WIN": wins, "LOSS": losses, "DRAW": draws,
        "PENDING": pending, "MISSED": missed,
        "active_trades": pending + len(state["pending_entries"]),
    })


if __name__ == "__main__":
    main()
