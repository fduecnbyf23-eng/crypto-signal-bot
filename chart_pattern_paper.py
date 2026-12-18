"""Active Telegram signal engine with virtual outcome tracking for selected bearish chart patterns.

V2 collects every symbol/timeframe candidate before opening any virtual position.
It never submits exchange orders.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone, timedelta

from research.chart_pattern_detectors import Candle, detect
from research.paper_entry_window import classify_entry_window
from research.market_data_health import validate_okx_candles, notify_market_data_issues

SYMBOLS = ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "BNB-USDT-SWAP", "SOL-USDT-SWAP", "XRP-USDT-SWAP"]
SYMBOL_PRIORITY = {symbol: i for i, symbol in enumerate(SYMBOLS)}
TIMEFRAMES = {"1H": "1H", "4H": "4H"}
TIMEFRAME_PRIORITY = {"4H": 0, "1H": 1}
SELECTED = {
    "ascending_wedge": "Восходящий клин",
    "rounding_top": "Круглая вершина",
    "double_top": "Двойная вершина",
    "triple_top": "Тройная вершина",
    "double_bottom": "Двойное дно",
    "inverse_head_and_shoulders": "Перевёрнутая голова и плечи",
    "descending_wedge": "Нисходящий клин",
    "bullish_broadening": "Бычья расширяющаяся формация",
}

MAX_OPEN_TRADES = 2
CANDLE_LIMIT = 300
BREAKOUT_ATR = 0.20
STOP_ATR = 0.40
MIN_RSI = 35.0
MIN_STOP_PCT = 0.007
EMA_PERIOD = 200
RSI_PERIOD = 14
VOLUME_PERIOD = 20
VOLUME_MULTIPLIER = 1.5
MIN_BODY_RATIO = 0.60
SAMPLE_VERSION = "breakout_v3_ema200_volume_body"
LEGACY_SAMPLE = "legacy_pre_v2"

STATE_FILE = "chart_pattern_paper_state.json"
HISTORY_FILE = "chart_pattern_paper_history.json"


def api(symbol, bar):
    query = urllib.parse.urlencode({"instId": symbol, "bar": bar, "limit": str(CANDLE_LIMIT)})
    req = urllib.request.Request(
        "https://www.okx.com/api/v5/market/candles?" + query,
        headers={"User-Agent": "CryptoSignalBot-PaperResearch"},
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        payload = json.loads(response.read().decode())
    if payload.get("code") != "0":
        raise RuntimeError(f"OKX {symbol} {bar}: {payload}")
    validate_okx_candles(payload.get("data", []), symbol, bar)
    # OKX returns newest first; internal processing is oldest to newest.
    return list(reversed(payload.get("data", [])))


def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save(state, history):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def candle(row):
    return Candle(int(row[0]), float(row[1]), float(row[2]), float(row[3]),
                  float(row[4]), float(row[5]))


def atr(bars, end, period=14):
    start = max(1, end - period + 1)
    values = []
    for i in range(start, end + 1):
        prev, cur = bars[i - 1].close, bars[i]
        values.append(max(cur.high-cur.low, abs(cur.high-prev), abs(cur.low-prev)))
    return sum(values) / len(values) if values else 0.0


def ema(values, period):
    """Return the latest EMA value; caller supplies confirmed closes only."""
    if len(values) < period:
        return None
    alpha = 2.0 / (period + 1.0)
    value = sum(values[:period]) / period
    for price in values[period:]:
        value = alpha * price + (1.0 - alpha) * value
    return value


def breakout_candle_quality(bar, direction):
    """Require a decisive candle body aligned with the breakout direction."""
    candle_range = bar.high - bar.low
    if candle_range <= 0:
        return False
    body_ratio = abs(bar.close - bar.open) / candle_range
    if body_ratio < MIN_BODY_RATIO:
        return False
    return bar.close > bar.open if direction == "LONG" else bar.close < bar.open


def volume_breakout_ok(bars, signal_index):
    """Compare breakout volume with the prior 20 closed candles only."""
    if signal_index < VOLUME_PERIOD:
        return False
    previous_volumes = [bar.volume for bar in bars[signal_index - VOLUME_PERIOD:signal_index]]
    average_volume = sum(previous_volumes) / VOLUME_PERIOD
    if average_volume <= 0:
        return False
    return bars[signal_index].volume >= average_volume * VOLUME_MULTIPLIER


def trend_allowed(direction, last_4h_close, ema_value):
    """Use only the last confirmed 4H close; keep LONG/SHORT filters symmetric."""
    if ema_value is None:
        return False
    if direction == "LONG":
        return last_4h_close > ema_value
    return last_4h_close < ema_value


def rsi(values, period=RSI_PERIOD):
    """Wilder RSI calculated only from the supplied closed-candle closes."""
    if len(values) < period + 1:
        return None
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = ((period - 1) * avg_gain + gain) / period
        avg_loss = ((period - 1) * avg_loss + loss) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def settle(history, symbol, tf, closed_bars):
    pending = [x for x in history if x["symbol"] == symbol
               and x["timeframe"] == tf and x["status"] == "OPEN"]
    for item in pending:
        exit_price = None
        stop_hit = False
        exit_ts = None
        for bar in closed_bars:
            if bar.ts < item["entry_ts"]:
                continue
            if item["direction"] == "SHORT":
                stop_hit, target_hit = bar.high >= item["stop"], bar.low <= item["target"]
                gap_stop = bar.open >= item["stop"]
            else:
                stop_hit, target_hit = bar.low <= item["stop"], bar.high >= item["target"]
                gap_stop = bar.open <= item["stop"]
            if stop_hit:  # conservative rule: stop wins if both levels touch in one candle
                exit_price = bar.open if gap_stop else item["stop"]
                exit_ts = bar.ts
                break
            if target_hit:
                exit_price = item["target"]
                exit_ts = bar.ts
                break
        if exit_price is None:
            continue
        sign = -1 if item["direction"] == "SHORT" else 1
        gross_r = (exit_price - item["entry"]) * sign / item["risk"]
        # Estimated taker fee 0.05% + slippage 0.02% per side; funding is excluded.
        cost_r = 0.0007 * (item["entry"] + exit_price) / item["risk"]
        item.update({
            "status": "LOSS" if stop_hit else "WIN",
            "exit_ts": exit_ts,
            "exit_price": exit_price,
            "gross_r": gross_r,
            "cost_r": cost_r,
            "realized_r": gross_r - cost_r,
        })


def structure_key(symbol, tf, sig):
    return "|".join(map(str, [symbol, tf, sig.pattern, sig.direction, *sig.pivot_indices]))


def collect_candidates(symbol, tf, raw, closed_4h, state, now_ms=None):
    """Return eligible LONG/SHORT candidates using confirmed candles only."""
    closed_rows = [row for row in raw if row[8] == "1"]
    forming_rows = [row for row in raw if row[8] != "1"]
    if not forming_rows or len(closed_rows) < 60 or len(closed_4h) < EMA_PERIOD:
        return []

    closed = [candle(row) for row in closed_rows]
    entry_bar = candle(forming_rows[-1])
    bars_for_detector = closed + [entry_bar]
    ema_value = ema([bar.close for bar in closed_4h], EMA_PERIOD)
    last_4h_close = closed_4h[-1].close
    # EMA200 context comes only from confirmed 4H candles (confirm == "1").
    if ema_value is None:
        return []

    seen = set(state["seen_structures_v2"])
    candidates = []
    for sig in detect(
        bars_for_detector,
        breakout_atr=BREAKOUT_ATR,
        sl_buffer_atr=STOP_ATR,
    ):
        if sig.pattern not in SELECTED or sig.direction not in ("LONG", "SHORT"):
            continue
        if sig.entry_index != len(bars_for_detector) - 1:
            continue

        signal_bar = closed[sig.signal_index]
        if not trend_allowed(sig.direction, last_4h_close, ema_value):
            continue
        if not breakout_candle_quality(signal_bar, sig.direction):
            continue
        if not volume_breakout_ok(closed, sig.signal_index):
            continue

        signal_rsi = rsi([bar.close for bar in closed[:sig.signal_index + 1]])
        if signal_rsi is None or signal_rsi < MIN_RSI:
            continue

        breakout_atr = atr(closed, sig.signal_index)
        if breakout_atr <= 0:
            continue
        breakout_buffer = BREAKOUT_ATR * breakout_atr
        previous_close = closed[sig.signal_index - 1].close
        if sig.direction == "SHORT":
            if previous_close < sig.boundary - breakout_buffer:
                continue
        elif previous_close > sig.boundary + breakout_buffer:
            continue

        key = structure_key(symbol, tf, sig)
        if key in seen:
            continue

        check_now_ms = (
            int(datetime.now(timezone.utc).timestamp() * 1000)
            if now_ms is None else now_ms
        )
        window_status, delay_sec = classify_entry_window(entry_bar.ts, check_now_ms)
        entry, stop = entry_bar.open, sig.invalidation
        risk = abs(stop - entry)
        if entry <= 0 or risk <= 0 or risk / entry < MIN_STOP_PCT:
            continue
        target = entry + 2.0 * risk if sig.direction == "LONG" else entry - 2.0 * risk
        candidates.append({
            "symbol": symbol,
            "timeframe": tf,
            "direction": sig.direction,
            "entry_ts": entry_bar.ts,
            "signal_ts": closed[sig.signal_index].ts,
            "entry": entry,
            "stop": stop,
            "target": target,
            "target_r": 2.0,
            "risk": risk,
            "rsi": signal_rsi,
            "ema200_4h": ema_value,
            "last_4h_close": last_4h_close,
            "breakout_volume": signal_bar.volume,
            "volume_sma20_previous": sum(bar.volume for bar in closed[sig.signal_index - VOLUME_PERIOD:sig.signal_index]) / VOLUME_PERIOD,
            "breakout_body_ratio": abs(signal_bar.close - signal_bar.open) / (signal_bar.high - signal_bar.low),
            "pattern": sig.pattern,
            "key": key,
            "pivot_indices": list(sig.pivot_indices),
            "entry_window_status": window_status,
            "delay_sec": delay_sec,
            "missed_reason": "ENTRY_WINDOW_EXPIRED" if window_status == "MISSED" else None,
        })
    return candidates


def merge_symbol_candidates(candidates):
    """One candidate per symbol; prefer 4H parameters and merge same-entry patterns."""
    by_symbol = defaultdict(list)
    for candidate in candidates:
        by_symbol[candidate["symbol"]].append(candidate)

    merged = []
    for symbol, rows in by_symbol.items():
        rows.sort(key=lambda x: (
            TIMEFRAME_PRIORITY[x["timeframe"]],
            x["entry_ts"],
            x["pattern"],
        ))
        preferred = rows[0]
        matching = [
            row for row in rows
            if row["entry_ts"] == preferred["entry_ts"]
            and row["direction"] == preferred["direction"]
        ]
        patterns = sorted({row["pattern"] for row in matching})
        pattern_timeframes = {}
        for row in matching:
            pattern_timeframes.setdefault(row["pattern"], set()).add(row["timeframe"])
        item = dict(preferred)
        item["patterns"] = patterns
        item["pattern_timeframes"] = {
            pattern: sorted(timeframes, key=lambda tf: TIMEFRAME_PRIORITY[tf])
            for pattern, timeframes in pattern_timeframes.items()
        }
        item["source_keys"] = sorted({row["key"] for row in matching})
        item["source_timeframes"] = sorted(
            {row["timeframe"] for row in matching},
            key=lambda tf: TIMEFRAME_PRIORITY[tf],
        )
        item["strategy"] = patterns[0]
        merged.append(item)
    return merged


def active_symbols(history):
    return {item["symbol"] for item in history if item.get("status") == "OPEN"}


def max_drawdown_r(closed_trades):
    equity = 0.0
    peak = 0.0
    drawdown = 0.0
    for trade in sorted(closed_trades, key=lambda x: x.get("exit_ts", 0)):
        equity += float(trade.get("realized_r") or 0.0)
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    return drawdown


def daily_report(history, state, send_message):
    day = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
    if state.get("last_reported_day") == day:
        return
    rows_day = [
        x for x in history
        if x.get("sample") == SAMPLE_VERSION
        and x.get("status") != "MISSED"
        and datetime.fromtimestamp(x["signal_ts"] / 1000, timezone.utc).date().isoformat() == day
    ]
    wins = sum(x.get("status") == "WIN" for x in rows_day)
    ambiguous = sum(x.get("status") == "AMBIGUOUS" for x in rows_day)
    losses = sum(x.get("status") == "LOSS" for x in rows_day)
    draws = sum(x.get("status") == "DRAW" for x in rows_day)
    opened = sum(x.get("status") == "OPEN" for x in rows_day)
    message = (
        f"📊 ОТЧЁТ — 📐 ГРАФИЧЕСКИЕ МОДЕЛИ — Chart Pattern V2\nДата: {day} UTC\n\n"
        f"Всего сигналов: {len(rows_day)}\n"
        f"✅ WIN: {wins}\n"
        f"❌ LOSS: {losses}\n"
        f"⏳ OPEN: {opened}\n"
        f"⚠️ AMBIGUOUS: {ambiguous}"
    )
    result = send_message(message)
    if isinstance(result, dict) and result.get("ok"):
        state["last_reported_day"] = day


def run(send_message):
    """Paper only: fetch data, settle paper positions, rank candidates, never send orders."""
    state = load_json(STATE_FILE, {"seen_structures": [], "seen_structures_v2": [], "last_reported_day": ""})
    state.setdefault("seen_structures", [])  # legacy deduplication remains untouched
    state.setdefault("seen_structures_v2", [])
    state.setdefault("notified_structures_v2", [])
    state.setdefault("last_reported_day", "")
    history = load_json(HISTORY_FILE, [])

    # Preserve the two pre-v2 records, but exclude them from every v2 statistic.
    for item in history:
        if "sample" not in item:
            item["sample"] = LEGACY_SAMPLE
            item.setdefault("patterns", [item.get("strategy", "unknown")])

    raw_by_key = {}
    closed_by_key = {}
    all_candidates = []
    market_data_issues = []

    # Phase 1: fetch all five markets and both timeframes; settle existing virtual trades.
    for symbol in SYMBOLS:
        for tf, bar in TIMEFRAMES.items():
            try:
                raw = api(symbol, bar)
                closed = [candle(row) for row in raw if row[8] == "1"]
                raw_by_key[(symbol, tf)] = raw
                closed_by_key[(symbol, tf)] = closed
                settle(history, symbol, tf, closed)
            except Exception as exc:
                print(f"Chart Pattern V2 fetch/settle error {symbol} {tf}: {exc}")
                market_data_issues.append(f"{symbol}|{bar}|{exc}")

    notify_market_data_issues(send_message, "Графические модели", market_data_issues, "chart_pattern_market_health.json")

    # Phase 2: build every eligible candidate only after all 4H context is available.
    for symbol in SYMBOLS:
        closed_4h = closed_by_key.get((symbol, "4H"), [])
        for tf in ("1H", "4H"):
            raw = raw_by_key.get((symbol, tf))
            if raw is None:
                continue
            try:
                all_candidates.extend(
                    collect_candidates(symbol, tf, raw, closed_4h, state)
                )
            except Exception as exc:
                print(f"Paper chart-pattern detection error {symbol} {tf}: {exc}")

    # Phase 3: merge duplicate pattern/timeframe signals per symbol.
    candidates = merge_symbol_candidates(all_candidates)

    # Rank by number of agreeing patterns, then fixed symbol priority.
    candidates.sort(key=lambda x: (
        -len(x["patterns"]),
        SYMBOL_PRIORITY.get(x["symbol"], 999),
    ))

    seen = set(state["seen_structures_v2"])
    notified = set(state["notified_structures_v2"])
    open_coins = active_symbols(history)
    for candidate in candidates:
        symbol = candidate["symbol"]
        source_keys = candidate["source_keys"]
        if set(source_keys).issubset(seen):
            continue

        # Signal notification is independent of whether a PAPER entry is still possible.
        pattern_labels = ", ".join(
            f"{SELECTED.get(name, name)} ({name})" for name in candidate["patterns"]
        )
        message = (
            "📡 НОВЫЙ СИГНАЛ — CHART PATTERN V2\n"
            f"Модели: {pattern_labels}\n"
            f"Пара: {symbol}\nТаймфрейм сделки: {candidate['timeframe']}\n"
            f"Совпавшие таймфреймы: {', '.join(candidate['source_timeframes'])}\n"
            f"Направление: {candidate['direction']}\n"
            f"Вход (open следующей свечи): {candidate['entry']:.8g}\n"
            f"Stop-Loss: {candidate['stop']:.8g}\n"
            f"Take-Profit: {candidate['target']:.8g} (2R)\n"
            f"RSI(14): {candidate['rsi']:.1f}\n"
            f"EMA200 4H: {candidate['ema200_4h']:.8g}\n"
            f"Статус входа: {candidate.get('entry_window_status')}\n"
            f"Буфер пробоя: {BREAKOUT_ATR:.2f} ATR | буфер SL: {STOP_ATR:.2f} ATR\n"
            f"Объём: {candidate['breakout_volume']:.8g} (SMA20 предыдущих свечей: {candidate['volume_sma20_previous']:.8g})\n"
            f"Тело пробоя: {candidate['breakout_body_ratio']:.1%}\n"
            "Только сигнал и виртуальная статистика; реальные ордера не открываются"
        )
        if not set(source_keys).issubset(notified):
            try:
                result = send_message(message)
            except Exception as exc:
                print(f"Paper chart-pattern Telegram error {symbol}: {exc}")
                continue
            if not isinstance(result, dict) or not result.get("ok"):
                print(f"Paper chart-pattern Telegram delivery not confirmed: {symbol}")
                continue
            notified.update(source_keys)

        if candidate.get("entry_window_status") == "WAITING":
            continue

        if candidate.get("entry_window_status") == "MISSED":
            history.append({
                "strategy": candidate["strategy"],
                "patterns": candidate["patterns"],
                "pattern_timeframes": candidate["pattern_timeframes"],
                "symbol": symbol,
                "timeframe": candidate["timeframe"],
                "source_timeframes": candidate["source_timeframes"],
                "direction": candidate["direction"],
                "signal_ts": candidate["signal_ts"],
                "entry_ts": candidate["entry_ts"],
                "status": "MISSED",
                "delay_sec": candidate["delay_sec"],
                "missed_reason": candidate["missed_reason"],
                "paper_only": True,
                "sample": SAMPLE_VERSION,
            })
            seen.update(source_keys)
            print(
                f"Paper chart-pattern entry missed: {symbol}, "
                f"delay_sec={candidate['delay_sec']}"
            )
            continue

        # Paper-position restrictions never suppress the already-sent signal.
        if symbol in open_coins:
            seen.update(source_keys)
            print(f"Paper candidate skipped: {symbol} already has an open paper position")
            continue
        if len(open_coins) >= MAX_OPEN_TRADES:
            seen.update(source_keys)
            print(f"Paper candidate skipped: global open-position cap reached ({MAX_OPEN_TRADES})")
            continue

        item = {
            "strategy": candidate["strategy"],
            "patterns": candidate["patterns"],
            "pattern_timeframes": candidate["pattern_timeframes"],
            "symbol": symbol,
            "timeframe": candidate["timeframe"],
            "source_timeframes": candidate["source_timeframes"],
            "direction": candidate["direction"],
            "signal_ts": candidate["signal_ts"],
            "entry_ts": candidate["entry_ts"],
            "entry": candidate["entry"],
            "stop": candidate["stop"],
            "target": candidate["target"],
            "target_r": 2.0,
            "risk": candidate["risk"],
            "rsi": candidate["rsi"],
            "ema200_4h": candidate["ema200_4h"],
            "status": "OPEN",
            "realized_r": None,
            "paper_only": True,
            "sample": SAMPLE_VERSION,
        }
        history.append(item)
        open_coins.add(symbol)
        seen.update(source_keys)

    state["seen_structures_v2"] = sorted(seen)
    state["notified_structures_v2"] = sorted(notified)[-5000:]
    daily_report(history, state, send_message)
    save(state, history)
