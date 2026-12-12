"""Indicator Futures V2.0 — isolated PAPER-only simulator.

This module never submits exchange orders. It reads public OKX market candles
and maintains its own virtual balance, state, and trade history.
"""
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from research.paper_entry_window import classify_entry_window

SYMBOLS = [
    "BTC-USDT-SWAP", "ETH-USDT-SWAP", "BNB-USDT-SWAP",
    "SOL-USDT-SWAP", "XRP-USDT-SWAP",
]
TIMEFRAME = "15m"
HIGHER_TIMEFRAME = "1H"
CANDLE_LIMIT = 300
INITIAL_BALANCE = 1000.0
POSITION_NOTIONAL = 10.0
MAX_OPEN_TRADES = 2
MAX_SIGNALS_PER_DAY = None  # No daily signal cap; only open-position limit applies.
RISK_ATR_MULTIPLIER = 2.1
REWARD_RISK = 2.0
MIN_RISK_FRACTION = 0.011
ROUND_TRIP_COST_RATE = 0.0014
STATE_FILE = "indicator_futures_paper_state.json"
HISTORY_FILE = "indicator_futures_paper_history.json"
SYMBOL_PRIORITY = {symbol: i for i, symbol in enumerate(SYMBOLS)}
BAR_MS = 15 * 60 * 1000
ENTRY_WINDOW_MS = 60 * 1000  # Only the first 60 seconds of the next candle.


def _ema_series(values, period):
    """SMA-seeded EMA; None until the seed is available."""
    out = [None] * len(values)
    if len(values) < period:
        return out
    alpha = 2.0 / (period + 1.0)
    current = sum(values[:period]) / period
    out[period - 1] = current
    for i in range(period, len(values)):
        current = values[i] * alpha + current * (1.0 - alpha)
        out[i] = current
    return out


def _rsi_series(closes, period=14):
    out = [None] * len(closes)
    if len(closes) <= period:
        return out
    changes = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [max(x, 0.0) for x in changes]
    losses = [max(-x, 0.0) for x in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    def value(gain, loss):
        if loss == 0:
            return 100.0 if gain > 0 else 50.0
        if gain == 0:
            return 0.0
        return 100.0 - 100.0 / (1.0 + gain / loss)

    out[period] = value(avg_gain, avg_loss)
    for i in range(period + 1, len(closes)):
        change = changes[i - 1]
        gain = max(change, 0.0)
        loss = max(-change, 0.0)
        avg_gain = ((period - 1) * avg_gain + gain) / period
        avg_loss = ((period - 1) * avg_loss + loss) / period
        out[i] = value(avg_gain, avg_loss)
    return out


def _true_ranges(highs, lows, closes):
    values = [None] * len(closes)
    for i in range(1, len(closes)):
        values[i] = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
    return values


def _wilder_average(values, period, first_index):
    """Wilder smoothing for a series with None values."""
    out = [None] * len(values)
    seed_values = [v for v in values[first_index:] if v is not None]
    if len(seed_values) < period:
        return out
    # Require the first contiguous period from first_index.
    seed = values[first_index:first_index + period]
    if len(seed) < period or any(v is None for v in seed):
        return out
    current = sum(seed) / period
    idx = first_index + period - 1
    out[idx] = current
    for i in range(idx + 1, len(values)):
        if values[i] is None:
            continue
        current = ((period - 1) * current + values[i]) / period
        out[i] = current
    return out


def _atr_series(highs, lows, closes, period=14):
    tr = _true_ranges(highs, lows, closes)
    # First true range is unavailable because previous close is required.
    return _wilder_average(tr, period, 1)


def _adx_series(highs, lows, closes, period=14):
    n = len(closes)
    plus_dm = [None] * n
    minus_dm = [None] * n
    tr = _true_ranges(highs, lows, closes)
    for i in range(1, n):
        up = highs[i] - highs[i - 1]
        down = lows[i - 1] - lows[i]
        plus_dm[i] = up if up > down and up > 0 else 0.0
        minus_dm[i] = down if down > up and down > 0 else 0.0

    atr = _wilder_average(tr, period, 1)
    plus_sm = _wilder_average(plus_dm, period, 1)
    minus_sm = _wilder_average(minus_dm, period, 1)
    dx = [None] * n
    for i in range(n):
        if atr[i] is None or atr[i] == 0 or plus_sm[i] is None or minus_sm[i] is None:
            continue
        plus_di = 100.0 * plus_sm[i] / atr[i]
        minus_di = 100.0 * minus_sm[i] / atr[i]
        denom = plus_di + minus_di
        dx[i] = 0.0 if denom == 0 else 100.0 * abs(plus_di - minus_di) / denom
    first_dx = next((i for i, v in enumerate(dx) if v is not None), None)
    if first_dx is None:
        return [None] * n
    return _wilder_average(dx, period, first_dx)


def _macd_series(closes, fast=12, slow=26, signal=9):
    fast_ema = _ema_series(closes, fast)
    slow_ema = _ema_series(closes, slow)
    macd = [None] * len(closes)
    for i in range(len(closes)):
        if fast_ema[i] is not None and slow_ema[i] is not None:
            macd[i] = fast_ema[i] - slow_ema[i]

    valid_start = next((i for i, v in enumerate(macd) if v is not None), None)
    signal_line = [None] * len(closes)
    if valid_start is None:
        return macd, signal_line
    compact = [v for v in macd[valid_start:] if v is not None]
    compact_signal = _ema_series(compact, signal)
    for j, v in enumerate(compact_signal):
        signal_line[valid_start + j] = v
    return macd, signal_line


def _parse_candle(c):
    return {
        "ts": int(c[0]), "open": float(c[1]), "high": float(c[2]),
        "low": float(c[3]), "close": float(c[4]), "confirm": str(c[8]),
    }


def _fetch_candles(symbol, bar):
    query = urllib.parse.urlencode({
        "instId": symbol, "bar": bar, "limit": str(CANDLE_LIMIT),
    })
    url = "https://www.okx.com/api/v5/market/candles?" + query
    request = urllib.request.Request(url, headers={"User-Agent": "IndicatorFuturesPaper/2.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if payload.get("code") != "0":
        raise RuntimeError("OKX candle error: " + str(payload.get("msg", payload.get("code"))))
    raw = [_parse_candle(c) for c in payload.get("data", [])]
    raw.sort(key=lambda x: x["ts"])
    closed = [c for c in raw if c["confirm"] == "1"]
    return closed, raw


def _is_within_entry_window(entry_ts, now_ms):
    """True only from the scheduled candle open through its first 60 seconds."""
    return entry_ts <= now_ms <= entry_ts + ENTRY_WINDOW_MS


def _candidate(symbol, candles_15m, raw_15m, candles_1h, now_ms=None):
    """Return qualified PAPER candidates for the two approved ADX25 branches."""
    if len(candles_15m) < 220 or len(candles_1h) < 220:
        return []
    closes = [c["close"] for c in candles_15m]
    highs = [c["high"] for c in candles_15m]
    lows = [c["low"] for c in candles_15m]
    ema50 = _ema_series(closes, 50)
    rsi14 = _rsi_series(closes, 14)
    atr14 = _atr_series(highs, lows, closes, 14)
    adx14 = _adx_series(highs, lows, closes, 14)
    macd, macd_signal = _macd_series(closes, 12, 26, 9)
    i = len(candles_15m) - 1
    p = i - 1
    if any(series[i] is None for series in (ema50, rsi14, atr14, adx14, macd, macd_signal)):
        return []
    if any(series[p] is None for series in (macd, macd_signal)):
        return []
    closes_1h = [c["close"] for c in candles_1h]
    ema200_1h = _ema_series(closes_1h, 200)
    h = len(candles_1h) - 1
    if ema200_1h[h] is None:
        return []
    current = candles_15m[i]
    hist_now = macd[i] - macd_signal[i]
    hist_prev = macd[p] - macd_signal[p]
    branch_directions = []
    if macd[p] <= macd_signal[p] and macd[i] > macd_signal[i]:
        branch_directions.append(("ADX25_CROSSOVER", "BUY"))
    if macd[p] >= macd_signal[p] and macd[i] < macd_signal[i]:
        branch_directions.append(("ADX25_CROSSOVER", "SELL"))
    if hist_now > 0 and hist_now > hist_prev:
        branch_directions.append(("ADX25_HIST_GROW", "BUY"))
    if hist_now < 0 and hist_now < hist_prev:
        branch_directions.append(("ADX25_HIST_GROW", "SELL"))
    if now_ms is None:
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    entry_ts = current["ts"] + BAR_MS
    window_status, delay_sec = classify_entry_window(entry_ts, now_ms)
    next_candle = next((c for c in raw_15m if c["ts"] == entry_ts), None)
    candidates = []
    for branch, direction in branch_directions:
        if adx14[i] < 25.0:
            continue
        if direction == "BUY":
            if not (current["close"] > ema50[i] and closes_1h[h] > ema200_1h[h]
                    and 50.0 <= rsi14[i] <= 64.0):
                continue
        else:
            if not (current["close"] < ema50[i] and closes_1h[h] < ema200_1h[h]
                    and 36.0 <= rsi14[i] <= 50.0):
                continue
        common = {
            "strategy_variant": branch, "symbol": symbol, "direction": direction,
            "signal_bar_ts": current["ts"], "entry_ts": entry_ts,
            "rsi": rsi14[i], "adx": adx14[i], "atr": atr14[i],
            "macd": macd[i], "macd_signal": macd_signal[i],
            "macd_histogram": hist_now,
            "ema50_15m": ema50[i], "ema200_1h": ema200_1h[h],
            "timeframe": TIMEFRAME, "higher_timeframe": HIGHER_TIMEFRAME,
            "paper_only": True, "position_notional": POSITION_NOTIONAL,
            "delay_sec": delay_sec,
        }
        if window_status == "WAITING":
            candidates.append({**common, "status": "WAITING"})
            continue
        if window_status == "MISSED":
            candidates.append({**common, "status": "MISSED",
                               "missed_reason": "ENTRY_WINDOW_EXPIRED"})
            continue
        if next_candle is None or next_candle["confirm"] != "0":
            continue
        entry = next_candle["open"]
        if entry <= 0:
            continue
        risk_distance = max(RISK_ATR_MULTIPLIER * atr14[i], entry * MIN_RISK_FRACTION)
        if direction == "BUY":
            stop, target = entry - risk_distance, entry + REWARD_RISK * risk_distance
        else:
            stop, target = entry + risk_distance, entry - REWARD_RISK * risk_distance
        candidates.append({
            **common, "risk_distance": risk_distance,
            "entry_price": entry, "stop": stop, "target": target,
            "status": "PENDING",
            "opened_at_utc": datetime.fromtimestamp(entry_ts / 1000, timezone.utc).isoformat(),
        })
    return candidates



def _signal_key(trade):
    """Stable identity: symbol + timeframe + next 15m candle open + strategy branch."""
    return ":".join(str(trade[field]) for field in (
        "symbol", "timeframe", "entry_ts", "strategy_variant"
    ))


def _load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def _save_json(path, value):
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as file:
        json.dump(value, file, indent=2, ensure_ascii=False)
    os.replace(temp, path)


def _net_r(trade, exit_price):
    if trade["direction"] == "BUY":
        gross = exit_price - trade["entry_price"]
    else:
        gross = trade["entry_price"] - exit_price
    # User-approved formula; do not alter:
    # R_net = (PnL_gross - (0.0014 * EntryPrice)) / RiskDistance
    return (gross - (ROUND_TRIP_COST_RATE * trade["entry_price"])) / trade["risk_distance"]


def _net_pnl_usdt(trade, exit_price):
    if trade["direction"] == "BUY":
        gross_move = exit_price - trade["entry_price"]
    else:
        gross_move = trade["entry_price"] - exit_price
    # 10 USDT is position notional, not risk capital.
    return (trade["position_notional"] / trade["entry_price"]) * (
        gross_move - ROUND_TRIP_COST_RATE * trade["entry_price"]
    )


def _settle_open_trades(history):
    open_trades = [t for t in history if t.get("status") == "PENDING"]
    by_symbol = {}
    for trade in open_trades:
        by_symbol.setdefault(trade["symbol"], []).append(trade)
    for symbol, trades in by_symbol.items():
        try:
            closed, _ = _fetch_candles(symbol, TIMEFRAME)
        except Exception as error:
            print("Settlement fetch failed", symbol, error)
            continue
        for trade in trades:
            for candle in closed:
                if candle["ts"] < trade["entry_ts"]:
                    continue
                if trade["direction"] == "BUY":
                    tp_hit = candle["high"] >= trade["target"]
                    sl_hit = candle["low"] <= trade["stop"]
                else:
                    tp_hit = candle["low"] <= trade["target"]
                    sl_hit = candle["high"] >= trade["stop"]
                if not tp_hit and not sl_hit:
                    continue
                if tp_hit and sl_hit:
                    trade["status"] = "AMBIGUOUS"
                    trade["result"] = "LOSS"
                    trade["exit_reason"] = "BOTH_SL_AND_TP_TOUCHED_STOP_ASSUMED"
                    exit_price = trade["stop"]
                elif sl_hit:
                    trade["status"] = "LOSS"
                    trade["result"] = "LOSS"
                    trade["exit_reason"] = "STOP_LOSS"
                    exit_price = trade["stop"]
                else:
                    trade["status"] = "WIN"
                    trade["result"] = "WIN"
                    trade["exit_reason"] = "TAKE_PROFIT"
                    exit_price = trade["target"]
                trade["exit_price"] = exit_price
                trade["exit_ts"] = candle["ts"]
                trade["net_r"] = _net_r(trade, exit_price)
                trade["gross_pnl_usdt"] = (
                    trade["position_notional"] / trade["entry_price"]
                ) * (
                    (exit_price - trade["entry_price"])
                    if trade["direction"] == "BUY"
                    else (trade["entry_price"] - exit_price)
                )
                trade["net_pnl_usdt"] = _net_pnl_usdt(trade, exit_price)
                trade["closed_at_utc"] = datetime.fromtimestamp(
                    candle["ts"] / 1000, timezone.utc
                ).isoformat()
                break


def _balance(history):
    return INITIAL_BALANCE + sum(
        float(t.get("net_pnl_usdt", 0.0))
        for t in history if t.get("status") in ("WIN", "LOSS", "AMBIGUOUS")
    )


def _max_drawdown(history):
    closed = sorted(
        [t for t in history if t.get("status") in ("WIN", "LOSS", "AMBIGUOUS")],
        key=lambda t: t.get("exit_ts", 0),
    )
    equity = INITIAL_BALANCE
    peak = INITIAL_BALANCE
    max_dd = 0.0
    for trade in closed:
        equity += float(trade.get("net_pnl_usdt", 0.0))
        peak = max(peak, equity)
        if peak > 0:
            max_dd = max(max_dd, (peak - equity) / peak * 100.0)
    return max_dd


def _daily_report(history, report_day):
    daily = [
        t for t in history
        if datetime.fromtimestamp(t["signal_bar_ts"] / 1000, timezone.utc).date().isoformat()
        == report_day
    ]
    wins = sum(1 for t in daily if t.get("result") == "WIN" or t.get("status") == "WIN")
    # Ambiguous candles are conservatively recorded as a LOSS by this simulator.
    losses = sum(1 for t in daily if t.get("result") == "LOSS" or t.get("status") == "LOSS")
    draws = sum(1 for t in daily if t.get("result") == "DRAW" or t.get("status") == "DRAW")
    opened = sum(1 for t in daily if t.get("status") == "PENDING")
    missed = sum(1 for t in daily if t.get("status") == "MISSED")
    decided = wins + losses + draws
    win_rate = 100.0 * wins / decided if decided else 0.0
    return (
        f"📊 ОТЧЁТ — ИНДИКАТОРНАЯ СТРАТЕГИЯ ФЬЮЧЕРСОВ ЗА {report_day} UTC\n\n"
        f"Всего сигналов: {len(daily)}\n"
        f"✅ WIN: {wins}\n"
        f"❌ LOSS: {losses}\n"
        f"➖ DRAW: {draws}\n"
        f"⏳ OPEN: {opened}\n"
        f"🚫 MISSED (вход упущен): {missed}\n\n"
        f"Успешность: {win_rate:.1f}%\n"
        "Только бумажная торговля."
    )


def run(send_message):
    """One 15-minute PAPER cycle, called by the Telegram bot runner."""
    state = _load_json(STATE_FILE, {
        "current_day": "", "daily_count": 0, "last_reported_day": "",
        "last_opened_signal_keys": [],
    })
    history = _load_json(HISTORY_FILE, [])
    _settle_open_trades(history)
    _save_json(HISTORY_FILE, history)

    now = datetime.now(timezone.utc)
    today = now.date().isoformat()
    if state.get("current_day") != today:
        state["current_day"] = today
        state["daily_count"] = 0

    yesterday = (now.date() - timedelta(days=1)).isoformat()
    if state.get("last_reported_day") != yesterday:
        send_message(_daily_report(history, yesterday))
        state["last_reported_day"] = yesterday

    open_count = sum(1 for t in history if t.get("status") == "PENDING")
    open_symbols = {
        t["symbol"] for t in history if t.get("status") == "PENDING"
    }
    candidates = []
    for symbol in SYMBOLS:
        try:
            candles_15m, raw_15m = _fetch_candles(symbol, TIMEFRAME)
            candles_1h, _ = _fetch_candles(symbol, HIGHER_TIMEFRAME)
            now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
            symbol_candidates = _candidate(symbol, candles_15m, raw_15m, candles_1h, now_ms=now_ms)
            candidates.extend(symbol_candidates)
        except Exception as error:
            print("Analysis failed", symbol, error)

    candidates.sort(key=lambda t: (SYMBOL_PRIORITY[t["symbol"]], 0 if t.get("strategy_variant") == "ADX25_CROSSOVER" else 1))
    seen_keys = set(state.get("last_opened_signal_keys", []))
    for trade in candidates:
        key = _signal_key(trade)
        if key in seen_keys:
            continue
        if trade.get("status") == "WAITING":
            continue
        if trade.get("status") == "MISSED":
            history.append({
                "strategy_variant": trade["strategy_variant"],
                "symbol": trade["symbol"],
                "direction": trade["direction"],
                "signal_bar_ts": trade["signal_bar_ts"],
                "entry_ts": trade["entry_ts"],
                "status": "MISSED",
                "delay_sec": trade["delay_sec"],
                "missed_reason": trade["missed_reason"],
                "paper_only": True,
                "timeframe": TIMEFRAME,
            })
            seen_keys.add(key)
            continue
        if trade.get("status") != "PENDING":
            continue
        if open_count >= MAX_OPEN_TRADES:
            break
        if trade["symbol"] in open_symbols:
            continue
        history.append(trade)
        seen_keys.add(key)
        open_symbols.add(trade["symbol"])
        open_count += 1
        state["daily_count"] += 1
        message = (
            f"🧪 INDICATOR FUTURES V2.0 PAPER — {trade['strategy_variant']}: {trade['symbol']}\n"
            f"Направление: {trade['direction']}\n"
            f"Вход (open следующей 15m свечи): {trade['entry_price']:.8f}\n"
            f"SL: {trade['stop']:.8f} | TP: {trade['target']:.8f}\n"
            f"RSI: {trade['rsi']:.2f} | ADX: {trade['adx']:.2f}\n"
            f"Позиция: {POSITION_NOTIONAL:.2f} USDT (виртуально)\n"
            f"Только PAPER — реальных ордеров нет."
        )
        send_message(message)

    state["last_opened_signal_keys"] = sorted(seen_keys)[-5000:]
    _save_json(STATE_FILE, state)
    _save_json(HISTORY_FILE, history)
    print("Indicator Futures V2.0 PAPER balance:", _balance(history))
