"""Pure accounting primitives for the research-only backtest engine v2.

This module deliberately has no exchange, network, Telegram, or order-routing code.
"""
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class FundingEvent:
    timestamp_ms: int
    rate: float
    # Exchange mark price at the exact settlement timestamp; required by the simulator.
    mark_price: float | None = None


@dataclass(frozen=True)
class FundingResult:
    cashflow_usdt: float
    ambiguous_boundary_timestamps: tuple[int, ...]


def apply_slippage(price: float, direction: str, side: str, rate: float) -> float:
    """Return adverse fill price. direction is LONG/SHORT; side is ENTRY/EXIT."""
    _validate_price(price)
    if direction not in {"LONG", "SHORT"}:
        raise ValueError("direction must be LONG or SHORT")
    if side not in {"ENTRY", "EXIT"}:
        raise ValueError("side must be ENTRY or EXIT")
    if not 0 <= rate < 1:
        raise ValueError("slippage rate must be in [0, 1)")
    adverse = (direction == "LONG" and side == "ENTRY") or (
        direction == "SHORT" and side == "EXIT"
    )
    return price * (1 + rate if adverse else 1 - rate)


def stop_fill_price(open_price: float, stop_price: float, direction: str) -> float:
    """Conservative stop-market fill: use the worse of stop and candle open."""
    _validate_price(open_price)
    _validate_price(stop_price)
    if direction == "LONG":
        return min(open_price, stop_price)
    if direction == "SHORT":
        return max(open_price, stop_price)
    raise ValueError("direction must be LONG or SHORT")


def funding_for_holding(
    events: Iterable[FundingEvent],
    entry_timestamp_ms: int,
    exit_timestamp_ms: int,
    direction: str,
    notional_usdt: float,
) -> FundingResult:
    """Apply interior settlements; flag entry/exit timestamp collisions as ambiguous.

    Positive funding rate means longs pay shorts. Events exactly at entry or exit
    are not silently included: candle data alone cannot establish event ordering.
    """
    if exit_timestamp_ms < entry_timestamp_ms:
        raise ValueError("exit must not precede entry")
    if direction not in {"LONG", "SHORT"}:
        raise ValueError("direction must be LONG or SHORT")
    if notional_usdt < 0:
        raise ValueError("notional must be non-negative")
    total = 0.0
    boundary = set()
    seen = set()
    for event in events:
        ts = event.timestamp_ms
        if ts in seen:
            raise ValueError(f"duplicate funding timestamp: {ts}")
        seen.add(ts)
        if ts in {entry_timestamp_ms, exit_timestamp_ms}:
            boundary.add(ts)
        elif entry_timestamp_ms < ts < exit_timestamp_ms:
            total += (-1 if direction == "LONG" else 1) * notional_usdt * event.rate
    return FundingResult(total, tuple(sorted(boundary)))


def mark_to_market_pnl(
    entry_fill: float, mark_price: float, quantity: float, direction: str
) -> float:
    _validate_price(entry_fill)
    _validate_price(mark_price)
    if quantity < 0:
        raise ValueError("quantity must be non-negative")
    if direction == "LONG":
        return (mark_price - entry_fill) * quantity
    if direction == "SHORT":
        return (entry_fill - mark_price) * quantity
    raise ValueError("direction must be LONG or SHORT")


def max_drawdown(equity_curve: Iterable[float]) -> float:
    """Maximum peak-to-trough drawdown as a fraction of prior equity peak."""
    values = list(equity_curve)
    if not values:
        return 0.0
    if any(v < 0 for v in values):
        raise ValueError("equity values must be non-negative")
    peak = values[0]
    worst = 0.0
    for value in values:
        peak = max(peak, value)
        if peak > 0:
            worst = max(worst, (peak - value) / peak)
    return worst


def risk_sized_quantity(
    equity_usdt: float, risk_fraction: float, entry_price: float, stop_price: float
) -> float:
    """Quantity sized so entry-to-stop loss equals equity * risk_fraction (pre-cost)."""
    _validate_price(entry_price)
    _validate_price(stop_price)
    if equity_usdt <= 0:
        raise ValueError("equity must be positive")
    if not 0 < risk_fraction < 1:
        raise ValueError("risk_fraction must be between 0 and 1")
    distance = abs(entry_price - stop_price)
    if distance == 0:
        raise ValueError("entry and stop must differ")
    return equity_usdt * risk_fraction / distance


def _validate_price(price: float) -> None:
    if price <= 0:
        raise ValueError("price must be positive")
