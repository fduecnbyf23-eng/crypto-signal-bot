"""Professional Donchian/Turtle/Holy-Grail signal adapters.

Rules are copied from the audited source branch
professional-strategies-paper/research/professional_strategies_paper_simulator.py.
No networking, account state, or order placement lives in this module.
"""
from __future__ import annotations

from typing import Any

from .adapters import _ema


def _source_wilder(values: list[float], period: int) -> list[float | None]:
    """Wilder seed exactly matching the original professional simulator."""
    out: list[float | None] = [None] * len(values)
    if len(values) <= period:
        return out
    current = sum(values[1:period + 1]) / period
    out[period] = current
    for i in range(period + 1, len(values)):
        current = (current * (period - 1) + values[i]) / period
        out[i] = current
    return out


def professional_features(candles: list[dict[str, Any]]) -> dict[str, list[float | None]]:
    highs = [float(x["high"]) for x in candles]
    lows = [float(x["low"]) for x in candles]
    closes = [float(x["close"]) for x in candles]
    tr = [0.0]
    plus = [0.0]
    minus = [0.0]
    for i in range(1, len(closes)):
        tr.append(max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]),
                      abs(lows[i] - closes[i - 1])))
        up = highs[i] - highs[i - 1]
        down = lows[i - 1] - lows[i]
        plus.append(max(up, 0.0) if up > down else 0.0)
        minus.append(max(down, 0.0) if down > up else 0.0)
    atr20 = _source_wilder(tr, 20)
    sm_plus = _source_wilder(plus, 14)
    sm_minus = _source_wilder(minus, 14)
    sm_tr = _source_wilder(tr, 14)
    dx: list[float | None] = [None] * len(closes)
    for i in range(len(closes)):
        if sm_plus[i] is None or sm_minus[i] is None or sm_tr[i] in (None, 0):
            continue
        pdi = 100.0 * float(sm_plus[i]) / float(sm_tr[i])
        mdi = 100.0 * float(sm_minus[i]) / float(sm_tr[i])
        denominator = pdi + mdi
        dx[i] = 100.0 * abs(pdi - mdi) / denominator if denominator else 0.0
    adx: list[float | None] = [None] * len(closes)
    valid_dx = [float(x) for x in dx if x is not None]
    first_dx = next((i for i, x in enumerate(dx) if x is not None), None)
    if first_dx is not None and len(valid_dx) >= 14:
        seed_idx = first_dx + 13
        value = sum(valid_dx[:14]) / 14.0
        adx[seed_idx] = value
        for j in range(seed_idx + 1, len(closes)):
            if dx[j] is not None:
                value = (value * 13.0 + float(dx[j])) / 14.0
                adx[j] = value
    return {
        "high": highs, "low": lows, "close": closes,
        "atr20": atr20, "adx14": adx,
        "ema20": _ema(closes, 20), "ema50": _ema(closes, 50),
        "ema200": _ema(closes, 200),
    }


def _max_prior(values: list[float], index: int, period: int) -> float | None:
    if index < period:
        return None
    return max(values[index - period:index])


def _min_prior(values: list[float], index: int, period: int) -> float | None:
    if index < period:
        return None
    return min(values[index - period:index])


def professional_signal(
    kind: str, candles: list[dict[str, Any]], index: int,
    features: dict[str, list[float | None]] | None = None,
) -> dict[str, Any] | None:
    """Return one frozen Donchian/Turtle/Holy Grail signal on a closed candle."""
    kind = kind.upper()
    if kind not in ("DONCHIAN_ENSEMBLE", "TURTLE_STYLE", "HOLY_GRAIL"):
        raise ValueError(f"Unknown professional strategy family: {kind}")
    if index < 1 or index >= len(candles):
        return None
    f = features or professional_features(candles)
    c, h, l = f["close"], f["high"], f["low"]
    atr = f["atr20"][index]
    adx = f["adx14"][index]
    e20, e50, e200 = f["ema20"][index], f["ema50"][index], f["ema200"][index]
    if atr is None or float(atr) <= 0:
        return None

    if kind in ("DONCHIAN_ENSEMBLE", "TURTLE_STYLE"):
        high20, low20 = _max_prior(h, index, 20), _min_prior(l, index, 20)
        high55, low55 = _max_prior(h, index, 55), _min_prior(l, index, 55)
        if None in (high20, low20, high55, low55):
            return None
        long55, short55 = c[index] > high55, c[index] < low55
        long20, short20 = c[index] > high20, c[index] < low20
        if kind == "DONCHIAN_ENSEMBLE":
            if adx is None or adx < 20 or e200 is None:
                return None
            choices = [
                (long55 and c[index] > e200, "LONG", 55, 20),
                (short55 and c[index] < e200, "SHORT", 55, 20),
                (long20 and c[index] > e200, "LONG", 20, 10),
                (short20 and c[index] < e200, "SHORT", 20, 10),
            ]
        else:
            choices = [
                (long55, "LONG", 55, 20),
                (short55, "SHORT", 55, 20),
                (long20, "LONG", 20, 10),
                (short20, "SHORT", 20, 10),
            ]
        for valid, direction, entry_period, exit_period in choices:
            if valid:
                return {
                    "strategy_family": kind, "direction": direction,
                    "signal_ts": int(candles[index]["ts"]),
                    "atr": float(atr), "stop_atr": 2.0,
                    "entry_period": entry_period, "exit_period": exit_period,
                    "target_r": None,
                }
        return None

    # Exact mechanical Holy Grail-style rule in the audited source.
    if adx is None or adx < 30 or e20 is None or e50 is None:
        return None
    if c[index] > e20 > e50 and l[index] <= e20 and c[index] > h[index - 1]:
        direction = "LONG"
    elif c[index] < e20 < e50 and h[index] >= e20 and c[index] < l[index - 1]:
        direction = "SHORT"
    else:
        return None
    return {
        "strategy_family": kind, "direction": direction,
        "signal_ts": int(candles[index]["ts"]),
        "atr": float(atr), "stop_atr": 1.5,
        "entry_period": 0, "exit_period": 0, "target_r": 2.0,
    }


def professional_entry_levels(
    signal: dict[str, Any], next_open: float, slippage_per_side: float = 0.0002
) -> dict[str, float | None]:
    """Professional simulator anchors stops to the actual next-open fill."""
    raw_open = float(next_open)
    slip = float(slippage_per_side)
    if raw_open <= 0 or slip < 0 or slip >= 1:
        raise ValueError("Invalid next_open or slippage")
    direction = signal["direction"]
    entry = raw_open * (1.0 + slip if direction == "LONG" else 1.0 - slip)
    distance = float(signal["atr"]) * float(signal["stop_atr"])
    stop = entry - distance if direction == "LONG" else entry + distance
    target_r = signal.get("target_r")
    target = None
    if target_r is not None:
        risk = abs(entry - stop)
        target = entry + risk * float(target_r) if direction == "LONG" else entry - risk * float(target_r)
    return {"raw_entry": raw_open, "entry_fill_reference": entry,
            "stop": stop, "target": target, "risk_distance": distance}


def professional_channel_exit(
    kind: str, direction: str, candles: list[dict[str, Any]], index: int,
    exit_period: int,
) -> bool:
    """Source behavior: confirmed close outside prior channel; execute next open."""
    if exit_period <= 0 or index < exit_period:
        return False
    highs = [float(x["high"]) for x in candles]
    lows = [float(x["low"]) for x in candles]
    close = float(candles[index]["close"])
    upper = _max_prior(highs, index, exit_period)
    lower = _min_prior(lows, index, exit_period)
    if direction == "LONG":
        return lower is not None and close < lower
    if direction == "SHORT":
        return upper is not None and close > upper
    raise ValueError("direction must be LONG or SHORT")
