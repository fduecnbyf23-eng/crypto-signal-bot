"""Exact signal adapter(s) recovered for the unified PAPER simulator.

No networking or order execution is implemented here. Inputs are confirmed OHLC
candles and outputs are deterministic signal/entry specifications.
"""
from __future__ import annotations

from typing import Any


def _ema(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    current = sum(values[:period]) / period
    out[period - 1] = current
    alpha = 2.0 / (period + 1.0)
    for i in range(period, len(values)):
        current = alpha * values[i] + (1.0 - alpha) * current
        out[i] = current
    return out


def _wilder(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    current = sum(values[:period]) / period
    out[period - 1] = current
    for i in range(period, len(values)):
        current = (current * (period - 1) + values[i]) / period
        out[i] = current
    return out


def _macd(values: list[float], fast: int = 12, slow: int = 26, signal: int = 9):
    fast_line = _ema(values, fast)
    slow_line = _ema(values, slow)
    line: list[float | None] = [
        None if fast_line[i] is None or slow_line[i] is None
        else float(fast_line[i]) - float(slow_line[i])
        for i in range(len(values))
    ]
    valid = [x for x in line if x is not None]
    signal_valid = _ema([float(x) for x in valid], signal)
    offset = len(line) - len(signal_valid)
    signal_line: list[float | None] = [None] * offset + signal_valid
    return line, signal_line


def _atr14(candles: list[dict[str, Any]]) -> list[float | None]:
    closes = [float(x["close"]) for x in candles]
    trs: list[float] = []
    for i, candle in enumerate(candles):
        previous = closes[i - 1] if i else closes[i]
        trs.append(max(
            float(candle["high"]) - float(candle["low"]),
            abs(float(candle["high"]) - previous),
            abs(float(candle["low"]) - previous),
        ))
    return _wilder(trs, 14)


def ema_macd_short_4h_signal(
    candles: list[dict[str, Any]], index: int
) -> dict[str, Any] | None:
    """Signal from the source's closed 4H candle rules; never looks ahead."""
    if index < 1 or index >= len(candles):
        return None
    closes = [float(x["close"]) for x in candles]
    e20, e50, e200 = _ema(closes, 20), _ema(closes, 50), _ema(closes, 200)
    macd_line, macd_signal = _macd(closes, 12, 26, 9)
    atr = _atr14(candles)
    required = (e20[index], e50[index], e200[index], macd_line[index],
                macd_signal[index], macd_line[index - 1],
                macd_signal[index - 1], atr[index])
    if any(value is None for value in required):
        return None
    bearish_stack = closes[index] < e20[index] < e50[index] < e200[index]
    bearish_cross = (
        macd_line[index - 1] >= macd_signal[index - 1]
        and macd_line[index] < macd_signal[index]
    )
    if not (bearish_stack and bearish_cross and float(atr[index]) > 0):
        return None
    return {
        "strategy_id": "EMA_MACD_SHORT_4H",
        "direction": "SHORT",
        "signal_ts": int(candles[index]["ts"]),
        "signal_close": closes[index],
        "atr14": float(atr[index]),
        "ema20": float(e20[index]),
        "ema50": float(e50[index]),
        "ema200": float(e200[index]),
        "macd": float(macd_line[index]),
        "macd_signal": float(macd_signal[index]),
        "entry_rule": "NEXT_4H_OPEN",
    }


def ema_macd_short_4h_entry_levels(
    signal: dict[str, Any], next_open: float, slippage_per_side: float = 0.0002
) -> dict[str, float] | None:
    """Match the recovered source: stop anchored to signal close + 1.5 ATR."""
    raw_open = float(next_open)
    slip = float(slippage_per_side)
    if raw_open <= 0 or slip < 0 or slip >= 1:
        raise ValueError("Invalid next_open or slippage")
    entry_fill = raw_open * (1.0 - slip)
    stop = float(signal["signal_close"]) + 1.5 * float(signal["atr14"])
    risk = stop - entry_fill
    if risk <= 0:
        return None
    return {
        "raw_entry": raw_open,
        "entry_fill_reference": entry_fill,
        "stop": stop,
        "target": entry_fill - 2.0 * risk,
        "risk_distance": risk,
    }
