"""Frozen chart-pattern research candidates and causal signal adapter.

Detector logic is copied verbatim from chart-pattern-research. This module
only generates signal candidates. It deliberately does NOT route them through
the shared candle-settlement engine: the source forward monitor enters at the
first post-signal public ticker quote and manages exits on 1-minute candles,
with distinct mark/trade price bases and funding. That execution adapter remains
pending so the unified runner cannot silently change the source fill model.
"""
from __future__ import annotations

from typing import Any

from .chart_pattern_detector import Candle, Signal, detect

SYMBOLS = (
    "BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
    "BNB-USDT-SWAP", "XRP-USDT-SWAP",
)
START_BALANCE_USDT = 1000.0
ORDER_NOTIONAL_USDT = 10.0
FEE_PER_SIDE = 0.0005
COST_SCENARIOS = {"baseline": 0.0002, "stress": 0.001}
BAR_MS = {"1H": 3_600_000, "4H": 14_400_000}

CONFIGS = (
    {"id": "rounding_top_mark_1h", "pattern": "rounding_top", "direction": "SHORT", "timeframe": "1H", "basis": "mark"},
    {"id": "ascending_wedge_mark_1h", "pattern": "ascending_wedge", "direction": "SHORT", "timeframe": "1H", "basis": "mark"},
    {"id": "inverted_cup_mark_1h", "pattern": "inverted_cup_and_handle", "direction": "SHORT", "timeframe": "1H", "basis": "mark"},
    {"id": "double_top_mark_1h", "pattern": "double_top", "direction": "SHORT", "timeframe": "1H", "basis": "mark"},
    {"id": "double_bottom_trade_4h", "pattern": "double_bottom", "direction": "LONG", "timeframe": "4H", "basis": "trade"},
)


def _to_candle(row: dict[str, Any]) -> Candle:
    return Candle(
        ts=int(row["ts"]), open=float(row["open"]), high=float(row["high"]),
        low=float(row["low"]), close=float(row["close"]),
        volume=float(row.get("volume", 0.0)),
    )


def chart_pattern_signal_candidates(
    candles: list[dict[str, Any]], timeframe: str
) -> dict[str, list[dict[str, Any]]]:
    """Return causal signals grouped by frozen candidate ID.

    Inputs must be chronological, confirmed OHLC candles of one price basis.
    For each timeframe, the detector is evaluated using the same settings as
    the source monitor. The placeholder only enables detection on the newest
    closed candle; it is never used for pattern geometry.
    """
    if timeframe not in BAR_MS:
        raise ValueError("timeframe must be 1H or 4H")
    if len(candles) < 80:
        return {cfg["id"]: [] for cfg in CONFIGS if cfg["timeframe"] == timeframe}
    ts = [int(row["ts"]) for row in candles]
    if any(b <= a for a, b in zip(ts, ts[1:])):
        raise ValueError("candles must be strictly chronological")
    bars = [_to_candle(row) for row in candles]
    last = bars[-1]
    step = BAR_MS[timeframe]
    placeholder = Candle(last.ts + step, last.close, last.close, last.close, last.close, 0.0)
    found = detect(bars + [placeholder], max_span=120 if timeframe == "1H" else 90)
    out: dict[str, list[dict[str, Any]]] = {}
    for cfg in CONFIGS:
        if cfg["timeframe"] != timeframe:
            continue
        out[cfg["id"]] = [
            {
                "strategy_id": cfg["id"],
                "pattern": signal.pattern,
                "direction": signal.direction,
                "signal_index": signal.signal_index,
                "signal_ts": int(bars[signal.signal_index].ts),
                "entry_index_reference": signal.entry_index,
                "entry_rule_source": "FIRST_PUBLIC_TICKER_QUOTE_AFTER_SIGNAL",
                "stop_reference": float(signal.invalidation),
                "target_r": float(signal.target_r),
                "boundary": float(signal.boundary),
                "pivot_indices": list(signal.pivot_indices),
                "price_basis": cfg["basis"],
                "execution_status": "SIGNAL_ADAPTER_ONLY_EXECUTION_PENDING",
            }
            for signal in found
            if signal.pattern == cfg["pattern"] and signal.direction == cfg["direction"]
        ]
    return out


def chart_pattern_configurations() -> list[dict[str, Any]]:
    """Return immutable-by-convention config copies for inventory/reporting."""
    return [dict(cfg) for cfg in CONFIGS]
