"""Original EMA50 + MACD + RSI strategy, upgraded with strict PAPER filters."""
import json
import os
from datetime import datetime, timezone, timedelta

from indicator_futures_paper import (
    SYMBOLS, _ema_series, _rsi_series, _atr_series, _adx_series,
    _macd_series, _fetch_candles,
)
from research.paper_entry_window import classify_entry_window
from research.market_data_health import notify_market_data_issues

TIMEFRAME = "15m"
HIGHER_TIMEFRAME = "1H"
INITIAL_BALANCE = 1000.0
POSITION_NOTIONAL = 10.0
MAX_OPEN_TRADES = 2
ADX_MIN = 22.0
ATR_MULTIPLIER = 1.5
MIN_STOP_FRACTION = 0.005
REWARD_RISK = 2.0
ROUND_TRIP_COST_RATE = 0.0014
STATE_FILE = "ema50_macd_rsi_paper_state.json"
HISTORY_FILE = "ema50_macd_rsi_paper_history.json"
BAR_MS = 15 * 60 * 1000


def _load(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(path, value):
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(temp, path)


def _risk_distance(entry, atr_value):
    """Use 1.5 ATR, but never allow a stop narrower than 0.50%."""
    return max(ATR_MULTIPLIER * float(atr_value), float(entry) * MIN_STOP_FRACTION)


def _macd_crossed_up(previous_macd, previous_signal, current_macd, current_signal):
    return previous_macd <= previous_signal and current_macd > current_signal


def _macd_crossed_down(previous_macd, previous_signal, current_macd, current_signal):
    return previous_macd >= previous_signal and current_macd < current_signal


def _trend_aligned(direction, close15, ema15, close1h, ema1h):
    if direction == "BUY":
        return close15 > ema15 and close1h > ema1h
    if direction == "SELL":
        return close15 < ema15 and close1h < ema1h
    return False


def _candidate(symbol, candles15, raw15, candles1h, now_ms):
    if len(candles15) < 80 or len(candles1h) < 60:
        return None
    closes = [c["close"] for c in candles15]
    highs = [c["high"] for c in candles15]
    lows = [c["low"] for c in candles15]
    ema50 = _ema_series(closes, 50)
    rsi = _rsi_series(closes, 14)
    atr = _atr_series(highs, lows, closes, 14)
    adx = _adx_series(highs, lows, closes, 14)
    macd, signal = _macd_series(closes, 12, 26, 9)
    i, p = len(candles15) - 1, len(candles15) - 2
    if any(series[k] is None for series in (ema50, rsi, atr, adx, macd, signal) for k in (i, p)):
        return None

    closes1h = [c["close"] for c in candles1h]
    ema50_1h = _ema_series(closes1h, 50)
    h = len(candles1h) - 1
    if ema50_1h[h] is None:
        return None

    adx_ok = adx[i] > ADX_MIN and adx[i] > adx[p]
    above_1h = closes1h[h] > ema50_1h[h]
    below_1h = closes1h[h] < ema50_1h[h]
    cross_up = _macd_crossed_up(macd[p], signal[p], macd[i], signal[i])
    cross_down = _macd_crossed_down(macd[p], signal[p], macd[i], signal[i])

    direction = None
    if cross_up and _trend_aligned("BUY", closes[i], ema50[i], closes1h[h], ema50_1h[h]) and 50.0 <= rsi[i] <= 68.0 and adx_ok:
        direction = "BUY"
    elif cross_down and _trend_aligned("SELL", closes[i], ema50[i], closes1h[h], ema50_1h[h]) and 32.0 <= rsi[i] <= 50.0 and adx_ok:
        direction = "SELL"
    if direction is None:
        return None

    signal_candle = candles15[i]
    entry_ts = signal_candle["ts"] + BAR_MS
    window, delay = classify_entry_window(entry_ts, now_ms)
    common = {
        "strategy": "EMA 50 + MACD + RSI (усиленная)",
        "symbol": symbol, "direction": direction,
        "signal_ts": signal_candle["ts"], "entry_ts": entry_ts,
        "rsi": rsi[i], "adx": adx[i], "adx_previous": adx[p],
        "ema50_1h": ema50_1h[h], "macd": macd[i], "macd_signal": signal[i],
        "atr": atr[i], "delay_sec": delay, "timeframe": TIMEFRAME,
        "higher_timeframe": HIGHER_TIMEFRAME, "paper_only": True,
    }
    if window == "WAITING":
        return {**common, "status": "WAITING"}
    if window == "MISSED":
        return {**common, "status": "MISSED"}

    next_candle = next((c for c in raw15 if c["ts"] == entry_ts), None)
    if next_candle is None or next_candle["confirm"] != "0":
        return None
    entry = next_candle["open"]
    if entry <= 0:
        return None
    risk = _risk_distance(entry, atr[i])
    stop = entry - risk if direction == "BUY" else entry + risk
    target = entry + REWARD_RISK * risk if direction == "BUY" else entry - REWARD_RISK * risk
    return {
        **common, "status": "READY", "entry_price": entry,
        "risk_distance": risk, "stop": stop, "target": target,
        "stop_pct": risk / entry,
        "opened_at_utc": datetime.fromtimestamp(entry_ts / 1000, timezone.utc).isoformat(),
    }


def _settle(history):
    open_trades = [t for t in history if t.get("status") == "OPEN"]
    by_symbol = {}
    for trade in open_trades:
        by_symbol.setdefault(trade["symbol"], []).append(trade)
    for symbol, trades in by_symbol.items():
        candles, _ = _fetch_candles(symbol, TIMEFRAME)
        for trade in trades:
            for candle in candles:
                if candle["ts"] < trade["entry_ts"]:
                    continue
                if trade["direction"] == "BUY":
                    stop_hit, target_hit = candle["low"] <= trade["stop"], candle["high"] >= trade["target"]
                else:
                    stop_hit, target_hit = candle["high"] >= trade["stop"], candle["low"] <= trade["target"]
                if not stop_hit and not target_hit:
                    continue
                ambiguous = stop_hit and target_hit
                won = target_hit and not stop_hit
                exit_price = trade["target"] if won else trade["stop"]
                gross_r = (exit_price - trade["entry_price"]) / trade["risk_distance"]
                if trade["direction"] == "SELL":
                    gross_r = -gross_r
                net_r = gross_r - ROUND_TRIP_COST_RATE * trade["entry_price"] / trade["risk_distance"]
                pnl = POSITION_NOTIONAL * (net_r * trade["risk_distance"] / trade["entry_price"])
                trade.update({
                    "status": "WIN" if won else "LOSS",
                    "result": "WIN" if won else "LOSS",
                    "ambiguous": ambiguous, "exit_price": exit_price,
                    "exit_ts": candle["ts"] + BAR_MS,
                    "exit_reason": "TARGET" if won else ("AMBIGUOUS_STOP_FIRST" if ambiguous else "STOP"),
                    "net_r": net_r, "net_pnl_usdt": pnl,
                    "closed_at_utc": datetime.fromtimestamp((candle["ts"] + BAR_MS) / 1000, timezone.utc).isoformat(),
                })
                break


def _risk_pause(history, today):
    closed = sorted(
        [t for t in history if t.get("status") in ("WIN", "LOSS") and
         datetime.fromtimestamp(t.get("exit_ts", 0) / 1000, timezone.utc).date().isoformat() == today],
        key=lambda t: t.get("exit_ts", 0),
    )
    net_r = sum(float(t.get("net_r", 0.0)) for t in closed)
    streak = 0
    for trade in closed:
        streak = streak + 1 if trade["status"] == "LOSS" else 0
    return streak >= 3 or net_r <= -3.0, streak, net_r


def _daily_report(history, day):
    rows = [
        t for t in history
        if t.get("status") != "MISSED" and t.get("signal_ts")
        and datetime.fromtimestamp(t["signal_ts"] / 1000, timezone.utc).date().isoformat() == day
    ]
    wins = sum(t.get("status") == "WIN" and not t.get("ambiguous") for t in rows)
    ambiguous = sum(bool(t.get("ambiguous")) or t.get("status") == "AMBIGUOUS" for t in rows)
    losses = sum(t.get("status") == "LOSS" and not t.get("ambiguous") for t in rows)
    opened = sum(t.get("status") in ("OPEN", "PENDING") for t in rows)
    total = wins + losses + opened + ambiguous
    return (
        f"📊 ОТЧЁТ — 📈 EMA 50 + MACD + RSI\nДата: {day} UTC\n\n"
        f"Всего сигналов: {total}\n"
        f"✅ WIN: {wins}\n"
        f"❌ LOSS: {losses}\n"
        f"⏳ OPEN: {opened}\n"
        f"⚠️ AMBIGUOUS: {ambiguous}"
    )


def run(send_message):
    state = _load(STATE_FILE, {"last_signal_keys": [], "notified_keys": [], "last_reported_day": ""})
    history = _load(HISTORY_FILE, [])
    _settle(history)

    now = datetime.now(timezone.utc)
    today = now.date().isoformat()
    paused, streak, daily_r = _risk_pause(history, today)

    yesterday = (now.date() - timedelta(days=1)).isoformat()
    if state.get("last_reported_day") != yesterday:
        result = send_message(_daily_report(history, yesterday))
        if isinstance(result, dict) and result.get("ok"):
            state["last_reported_day"] = yesterday

    candidates = []
    market_data_issues = []
    for symbol in SYMBOLS:
        try:
            candles15, raw15 = _fetch_candles(symbol, TIMEFRAME)
            candles1h, _ = _fetch_candles(symbol, HIGHER_TIMEFRAME)
            candidate = _candidate(
                symbol, candles15, raw15, candles1h,
                int(datetime.now(timezone.utc).timestamp() * 1000),
            )
            if candidate:
                candidates.append(candidate)
        except Exception as error:
            print("EMA50 MACD RSI analysis failed", symbol, error)
            market_data_issues.append(f"{symbol}|{TIMEFRAME}/{HIGHER_TIMEFRAME}|{error}")

    notify_market_data_issues(send_message, "EMA 50 + MACD + RSI", market_data_issues, "ema50_macd_rsi_market_health.json")

    seen = set(state.get("last_signal_keys", []))
    notified = set(state.get("notified_keys", []))
    for trade in candidates:
        key = f'{trade["symbol"]}:{trade["signal_ts"]}:{trade["direction"]}'
        if key in seen:
            continue
        if key not in notified:
            msg = (
                f"📡 EMA 50 + MACD + RSI: {trade['symbol']} {trade['direction']}\n"
                f"RSI {trade['rsi']:.2f} | ADX {trade['adx']:.2f} (пред. {trade['adx_previous']:.2f})\n"
                f"EMA50 1H: {trade['ema50_1h']:.8f} | MACD crossover\n"
                "Вход — open следующей 15m свечи, если окно входа не пропущено. PAPER."
            )
            result = send_message(msg)
            if isinstance(result, dict) and result.get("ok"):
                notified.add(key)
        if trade["status"] == "WAITING":
            continue
        if trade["status"] == "MISSED":
            history.append({**trade, "status": "MISSED"})
            seen.add(key)
            continue
        if trade["status"] != "READY":
            continue
        if paused:
            print(f"Daily risk lock active for {today}: loss_streak={streak}, net_R={daily_r:.2f}")
            seen.add(key)
            continue
        open_count = sum(t.get("status") == "OPEN" for t in history)
        if open_count >= MAX_OPEN_TRADES:
            seen.add(key)
            continue
        if any(t.get("status") == "OPEN" and t.get("symbol") == trade["symbol"] for t in history):
            seen.add(key)
            continue
        history.append({**trade, "status": "OPEN", "balance_start_usdt": INITIAL_BALANCE})
        seen.add(key)
        send_message(
            f"🧪 EMA 50 + MACD + RSI — PAPER СДЕЛКА\n"
            f"{trade['symbol']} | {trade['direction']}\n"
            f"Вход: {trade['entry_price']:.8f}\nSL: {trade['stop']:.8f} ({trade['stop_pct']*100:.2f}%)\n"
            f"TP: {trade['target']:.8f} (2R)\n"
            f"RSI: {trade['rsi']:.2f} | ADX: {trade['adx']:.2f}\n"
            "Лимит: максимум 2 открытые сделки по этой стратегии. Только PAPER."
        )

    state["last_signal_keys"] = sorted(seen)[-10000:]
    state["notified_keys"] = sorted(notified)[-10000:]
    _save(STATE_FILE, state)
    _save(HISTORY_FILE, history)
    print(f"EMA50 MACD RSI PAPER: open={sum(t.get('status') == 'OPEN' for t in history)} paused={paused}")
