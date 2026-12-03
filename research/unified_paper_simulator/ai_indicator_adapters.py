"""Recovered AI/adaptive indicator candidate adapters for the unified PAPER simulator.

Signal definitions and feature calculations are transcribed from the frozen
ai-adaptive-strategy-research sources. This module is pure/deterministic:
it does not download data, place orders, or send Telegram messages.
"""
from __future__ import annotations

from typing import Any

from .indicator_features import apply_timeframe_scope, build_features


AI_CANDIDATES = (
    "OKX_SWAP_RSI14_CROSSDOWN70_SHORT_1H",
    "OKX_SWAP_RSI_VOLUME_SHORT_1H_EXIT_RSI30_ETH_SOL_BNB_XRP",
    "OKX_SWAP_RSI_VOLUME_SHORT_1H_BASE_2R_ALL5",
    "OKX_SWAP_VWAP_EMA_SHORT_1H_BTC",
    "OKX_SWAP_VWAP_EMA_SHORT_1H_ETH",
    "OKX_SWAP_VWAP_EMA_SHORT_1H_SOL",
    "OKX_SWAP_VWAP_EMA_SHORT_1H_BNB",
    "OKX_SWAP_VWAP_EMA_SHORT_1H_XRP",
    "OKX_SWAP_EMA_MACD_SHORT_4H_ALL5",
    "AI_EMA20_PULLBACK_ADX25_SHORT_4H_ALL5",
    "AI_MFI50_EMA200_4H_ALL5",
)

INDICATOR_FAMILIES = {
    "ema20_bounce": {"timeframes": ("1H", "4H", "1Dutc"), "long": "ema20_bounce_long", "short": "ema20_bounce_short"},
    "rsi_extreme": {"timeframes": ("15m", "1H", "4H"), "long": "rsi_cross_up_30", "short": "rsi_cross_down_70"},
    "rsi_divergence": {"timeframes": ("15m", "1H", "4H"), "long": "rsi_bullish_divergence", "short": "rsi_bearish_divergence"},
    "vpvr_value_area": {"timeframes": ("1H", "4H"), "long": "vpvr_bounce_long", "short": "vpvr_bounce_short"},
    "bb_squeeze_breakout": {"timeframes": ("1H", "4H"), "long": "bb_breakout_up", "short": "bb_breakout_down"},
    "macd_cross": {"timeframes": ("4H", "1Dutc"), "long": "macd_cross_up", "short": "macd_cross_down"},
    "vwap_bounce": {"timeframes": ("15m", "1H"), "long": "vwap_bounce_long", "short": "vwap_bounce_short"},
    "ema_macd": {"timeframes": ("4H", "1Dutc"), "long": "ema_macd_long", "short": "ema_macd_short"},
    "rsi_volume": {"timeframes": ("15m", "1H", "4H"), "long": "rsi_volume_long", "short": "rsi_volume_short"},
    "vwap_ema": {"timeframes": ("1H",), "long": "vwap_ema_long", "short": "vwap_ema_short"},
}


def adx_wilder(candles: list[dict[str, Any]], period: int = 14) -> list[float | None]:
    n = len(candles)
    high = [float(x["high"]) for x in candles]
    low = [float(x["low"]) for x in candles]
    close = [float(x["close"]) for x in candles]
    tr, plus, minus = [0.0] * n, [0.0] * n, [0.0] * n
    for i in range(1, n):
        up, down = high[i] - high[i-1], low[i-1] - low[i]
        plus[i] = up if up > down and up > 0 else 0.0
        minus[i] = down if down > up and down > 0 else 0.0
        tr[i] = max(high[i]-low[i], abs(high[i]-close[i-1]), abs(low[i]-close[i-1]))
    out, dx = [None] * n, [None] * n
    if n <= period * 2:
        return out
    sm_tr, sm_plus, sm_minus = sum(tr[1:period+1]), sum(plus[1:period+1]), sum(minus[1:period+1])
    for i in range(period, n):
        if i > period:
            sm_tr = sm_tr - sm_tr/period + tr[i]
            sm_plus = sm_plus - sm_plus/period + plus[i]
            sm_minus = sm_minus - sm_minus/period + minus[i]
        pdi = 100.0 * sm_plus / sm_tr if sm_tr else 0.0
        mdi = 100.0 * sm_minus / sm_tr if sm_tr else 0.0
        denom = pdi + mdi
        dx[i] = 100.0 * abs(pdi-mdi) / denom if denom else 0.0
    first = period * 2 - 1
    seed = [dx[i] for i in range(period, first+1) if dx[i] is not None]
    if len(seed) != period:
        return out
    out[first] = sum(seed) / period
    for i in range(first+1, n):
        out[i] = (out[i-1] * (period-1) + dx[i]) / period
    return out


def add_mfi50_ema200_features(candles: list[dict[str, Any]], features: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Exact MFI/EMA/ATR smoothing used by the frozen independent MFI study."""
    alpha_ema, alpha_atr = 2.0 / 201.0, 1.0 / 14.0
    ema_prev = float(candles[0]["close"])
    tr_prev = float(candles[0]["high"]) - float(candles[0]["low"])
    positive, negative, typical = [], [], []
    for row in candles:
        typical.append((float(row["high"]) + float(row["low"]) + float(row["close"])) / 3.0)
    for i, row in enumerate(candles):
        close, high, low = float(row["close"]), float(row["high"]), float(row["low"])
        if i:
            prev_close = float(candles[i-1]["close"])
            tr = max(high-low, abs(high-prev_close), abs(low-prev_close))
            tr_prev = (1.0-alpha_atr)*tr_prev + alpha_atr*tr
            ema_prev = alpha_ema*close + (1.0-alpha_ema)*ema_prev
        features[i]["ema200_mfi_source"] = ema_prev if i >= 199 else None
        features[i]["atr14_mfi_source"] = tr_prev if i >= 13 else None
        flow = typical[i] * float(row.get("volume_currency", row.get("volume_quote", 0.0)))
        if i == 0 or typical[i] == typical[i-1]:
            positive.append(0.0); negative.append(0.0)
        elif typical[i] > typical[i-1]:
            positive.append(flow); negative.append(0.0)
        else:
            positive.append(0.0); negative.append(flow)
    mfi = [None] * len(candles)
    for i in range(13, len(candles)):
        pos, neg = sum(positive[i-13:i+1]), sum(negative[i-13:i+1])
        if neg == 0:
            mfi[i] = 100.0 if pos > 0 else 50.0
        elif pos == 0:
            mfi[i] = 0.0
        else:
            mfi[i] = 100.0 - 100.0 / (1.0 + pos / neg)
    for i, feat in enumerate(features):
        prev, now = (mfi[i-1] if i else None), mfi[i]
        ready = prev is not None and now is not None and feat["ema200_mfi_source"] is not None
        feat["mfi14_source"] = now
        feat["mfi50_ema200_long"] = bool(ready and prev <= 50.0 and now > 50.0 and feat["close"] > feat["ema200_mfi_source"])
        feat["mfi50_ema200_short"] = bool(ready and prev >= 50.0 and now < 50.0 and feat["close"] < feat["ema200_mfi_source"])
    return features


def build_ai_features(candles: list[dict[str, Any]], timeframe: str) -> list[dict[str, Any]]:
    if not candles:
        return []
    features = apply_timeframe_scope(build_features(candles), timeframe)
    adx = adx_wilder(candles, 14)
    for i, feat in enumerate(features):
        feat["adx14_ai"] = adx[i]
        feat["ema20_pullback_adx25_short"] = bool(
            feat.get("ema20_bounce_short") and adx[i] is not None and adx[i] >= 25.0
        )
    return add_mfi50_ema200_features(candles, features)


def signal_for_family(features: list[dict[str, Any]], index: int, family: str) -> dict[str, Any] | None:
    if index < 0 or index >= len(features):
        return None
    spec = INDICATOR_FAMILIES.get(family)
    if spec is None:
        raise ValueError(f"Unknown frozen indicator family: {family}")
    row = features[index]
    long_signal, short_signal = bool(row.get(spec["long"])), bool(row.get(spec["short"]))
    if long_signal == short_signal:
        return None
    return {"strategy_id": family, "direction": "LONG" if long_signal else "SHORT",
            "signal_ts": int(row["timestamp_ms"]), "atr14": row.get("atr14"),
            "entry_rule": "NEXT_CANDLE_OPEN"}


def candidate_signal(features: list[dict[str, Any]], index: int, candidate_id: str) -> dict[str, Any] | None:
    if index < 0 or index >= len(features):
        return None
    row = features[index]
    if candidate_id == "OKX_SWAP_RSI14_CROSSDOWN70_SHORT_1H":
        valid, direction = bool(row.get("rsi_cross_down_70")), "SHORT"
    elif candidate_id in ("OKX_SWAP_RSI_VOLUME_SHORT_1H_EXIT_RSI30_ETH_SOL_BNB_XRP",
                          "OKX_SWAP_RSI_VOLUME_SHORT_1H_BASE_2R_ALL5"):
        valid, direction = bool(row.get("rsi_volume_short")), "SHORT"
    elif candidate_id.startswith("OKX_SWAP_VWAP_EMA_SHORT_1H_"):
        valid, direction = bool(row.get("vwap_ema_short")), "SHORT"
    elif candidate_id == "OKX_SWAP_EMA_MACD_SHORT_4H_ALL5":
        valid, direction = bool(row.get("ema_macd_short")), "SHORT"
    elif candidate_id == "AI_EMA20_PULLBACK_ADX25_SHORT_4H_ALL5":
        valid, direction = bool(row.get("ema20_pullback_adx25_short")), "SHORT"
    elif candidate_id == "AI_MFI50_EMA200_4H_ALL5":
        long_signal, short_signal = bool(row.get("mfi50_ema200_long")), bool(row.get("mfi50_ema200_short"))
        if long_signal == short_signal:
            return None
        valid, direction = True, "LONG" if long_signal else "SHORT"
    else:
        raise ValueError(f"Unknown recovered AI candidate: {candidate_id}")
    if not valid:
        return None
    return {"strategy_id": candidate_id, "direction": direction,
            "signal_ts": int(row["timestamp_ms"]),
            "atr14": row.get("atr14_mfi_source") if candidate_id == "AI_MFI50_EMA200_4H_ALL5" else row.get("atr14"),
            "entry_rule": "NEXT_CANDLE_OPEN"}
