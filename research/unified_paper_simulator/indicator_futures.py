"""Indicator Futures V2.0 signal adapter recovered from main/indicator_futures_paper.py.

Input candles must contain confirmed/closed OHLC bars, oldest first. This module
is deterministic and has no network, Telegram, filesystem, or order execution.
"""
from __future__ import annotations

from typing import Any


def _ema(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    alpha = 2.0 / (period + 1.0)
    current = sum(values[:period]) / period
    out[period - 1] = current
    for i in range(period, len(values)):
        current = values[i] * alpha + current * (1.0 - alpha)
        out[i] = current
    return out


def _rsi(closes: list[float], period: int = 14) -> list[float | None]:
    out: list[float | None] = [None] * len(closes)
    if len(closes) <= period:
        return out
    changes = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [max(x, 0.0) for x in changes]
    losses = [max(-x, 0.0) for x in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    def value(gain: float, loss: float) -> float:
        if loss == 0:
            return 100.0 if gain > 0 else 50.0
        if gain == 0:
            return 0.0
        return 100.0 - 100.0 / (1.0 + gain / loss)

    out[period] = value(avg_gain, avg_loss)
    for i in range(period + 1, len(closes)):
        change = changes[i - 1]
        avg_gain = ((period - 1) * avg_gain + max(change, 0.0)) / period
        avg_loss = ((period - 1) * avg_loss + max(-change, 0.0)) / period
        out[i] = value(avg_gain, avg_loss)
    return out


def _wilder(values: list[float | None], period: int, first_index: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    seed = values[first_index:first_index + period]
    if len(seed) < period or any(v is None for v in seed):
        return out
    current = sum(float(v) for v in seed) / period
    idx = first_index + period - 1
    out[idx] = current
    for i in range(idx + 1, len(values)):
        if values[i] is not None:
            current = ((period - 1) * current + float(values[i])) / period
            out[i] = current
    return out


def _ranges(candles: list[dict[str, Any]]) -> list[float | None]:
    closes = [float(x["close"]) for x in candles]
    result: list[float | None] = [None] * len(candles)
    for i in range(1, len(candles)):
        high, low = float(candles[i]["high"]), float(candles[i]["low"])
        result[i] = max(high - low, abs(high - closes[i - 1]), abs(low - closes[i - 1]))
    return result


def _atr(candles: list[dict[str, Any]], period: int = 14) -> list[float | None]:
    return _wilder(_ranges(candles), period, 1)


def _adx(candles: list[dict[str, Any]], period: int = 14) -> list[float | None]:
    n = len(candles)
    highs = [float(x["high"]) for x in candles]
    lows = [float(x["low"]) for x in candles]
    tr = _ranges(candles)
    plus: list[float | None] = [None] * n
    minus: list[float | None] = [None] * n
    for i in range(1, n):
        up, down = highs[i] - highs[i - 1], lows[i - 1] - lows[i]
        plus[i] = up if up > down and up > 0 else 0.0
        minus[i] = down if down > up and down > 0 else 0.0
    atr = _wilder(tr, period, 1)
    psm = _wilder(plus, period, 1)
    msm = _wilder(minus, period, 1)
    dx: list[float | None] = [None] * n
    for i in range(n):
        if atr[i] is None or atr[i] == 0 or psm[i] is None or msm[i] is None:
            continue
        pdi, mdi = 100.0 * float(psm[i]) / float(atr[i]), 100.0 * float(msm[i]) / float(atr[i])
        denom = pdi + mdi
        dx[i] = 0.0 if denom == 0 else 100.0 * abs(pdi - mdi) / denom
    first = next((i for i, v in enumerate(dx) if v is not None), None)
    return [None] * n if first is None else _wilder(dx, period, first)


def _macd(closes: list[float], fast: int = 12, slow: int = 26, signal: int = 9):
    fast_line, slow_line = _ema(closes, fast), _ema(closes, slow)
    line: list[float | None] = [
        None if fast_line[i] is None or slow_line[i] is None
        else float(fast_line[i]) - float(slow_line[i])
        for i in range(len(closes))
    ]
    first = next((i for i, v in enumerate(line) if v is not None), None)
    signal_line: list[float | None] = [None] * len(closes)
    if first is not None:
        compact = [float(v) for v in line[first:] if v is not None]
        compact_signal = _ema(compact, signal)
        signal_line[first:] = compact_signal
    return line, signal_line


def indicator_futures_signal(
    candles_15m: list[dict[str, Any]],
    candles_1h: list[dict[str, Any]],
    index: int | None = None,
) -> dict[str, Any] | None:
    """Return V2.0 signal on one closed 15m bar using the latest closed 1h bar."""
    if index is None:
        index = len(candles_15m) - 1
    if index < 1 or index >= len(candles_15m) or len(candles_1h) < 200:
        return None
    closes = [float(x["close"]) for x in candles_15m]
    ema50, rsi14 = _ema(closes, 50), _rsi(closes, 14)
    atr14, adx14 = _atr(candles_15m), _adx(candles_15m)
    macd, macd_signal = _macd(closes)
    prev = index - 1
    required = (ema50[index], rsi14[index], atr14[index], adx14[index],
                macd[index], macd_signal[index], macd[prev], macd_signal[prev])
    if any(v is None for v in required) or float(atr14[index]) <= 0:
        return None
    closes_1h = [float(x["close"]) for x in candles_1h]
    ema200_1h = _ema(closes_1h, 200)
    h = len(candles_1h) - 1
    if ema200_1h[h] is None:
        return None
    direction = None
    if macd[prev] <= macd_signal[prev] and macd[index] > macd_signal[index]:
        if (closes[index] > ema50[index] and closes_1h[h] > ema200_1h[h]
                and 50.0 <= rsi14[index] <= 68.0 and adx14[index] > 20.0):
            direction = "LONG"
    elif macd[prev] >= macd_signal[prev] and macd[index] < macd_signal[index]:
        if (closes[index] < ema50[index] and closes_1h[h] < ema200_1h[h]
                and 32.0 <= rsi14[index] <= 50.0 and adx14[index] > 20.0):
            direction = "SHORT"
    if direction is None:
        return None
    return {
        "strategy_id": "INDICATOR_FUTURES_V2",
        "direction": direction,
        "signal_ts": int(candles_15m[index]["ts"]),
        "signal_close": closes[index],
        "atr14": float(atr14[index]),
        "rsi14": float(rsi14[index]),
        "adx14": float(adx14[index]),
        "ema50_15m": float(ema50[index]),
        "ema200_1h": float(ema200_1h[h]),
        "entry_rule": "NEXT_15M_OPEN_WITHIN_60_SECONDS",
        "stop_atr": 1.5,
        "target_r": 2.0,
        "min_risk_fraction": 0.005,
        "round_trip_cost_rate": 0.0014,
    }


def indicator_futures_entry_levels(
    signal: dict[str, Any], next_open: float
) -> dict[str, float] | None:
    """Apply original ATR stop/2R target and minimum risk fraction."""
    entry = float(next_open)
    if entry <= 0:
        raise ValueError("next_open must be positive")
    risk = 1.5 * float(signal["atr14"])
    if risk / entry < 0.005:
        return None
    if signal["direction"] == "LONG":
        stop, target = entry - risk, entry + 2.0 * risk
    elif signal["direction"] == "SHORT":
        stop, target = entry + risk, entry - 2.0 * risk
    else:
        raise ValueError("direction must be LONG or SHORT")
    return {"raw_entry": entry, "stop": stop, "target": target, "risk_distance": risk}
