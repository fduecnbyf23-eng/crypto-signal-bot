"""Deterministic, research-only event-driven portfolio simulator.

Input candles are ordered by timestamp per symbol. A signal generated at a candle
close is eligible only at the next candle open. No exchange/network/order code.
"""
from dataclasses import dataclass, field
from typing import Iterable, Mapping, Sequence

from research.backtest_engine_v2 import (
    apply_slippage,
    mark_to_market_pnl,
    risk_sized_quantity,
    stop_fill_price,
)


@dataclass(frozen=True)
class Candle:
    symbol: str
    timestamp_ms: int
    open: float
    high: float
    low: float
    close: float

    def validate(self) -> None:
        if not self.symbol or min(self.open, self.high, self.low, self.close) <= 0:
            raise ValueError("candle requires symbol and positive OHLC prices")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("invalid candle high")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("invalid candle low")


@dataclass(frozen=True)
class MarkPriceCandle:
    """Separate exchange mark-price OHLC candle aligned to a trade-price candle."""

    symbol: str
    timestamp_ms: int
    open: float
    high: float
    low: float
    close: float

    def validate(self) -> None:
        if not self.symbol or min(self.open, self.high, self.low, self.close) <= 0:
            raise ValueError("mark candle requires symbol and positive OHLC prices")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("invalid mark candle high")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("invalid mark candle low")


@dataclass(frozen=True)
class Signal:
    symbol: str
    timestamp_ms: int
    direction: str
    stop_price: float
    target_price: float


@dataclass(frozen=True)
class SimConfig:
    risk_fraction: float = 0.01
    max_notional_usdt: float = 100.0
    max_gross_notional_usdt: float = 300.0
    fee_rate: float = 0.0005
    slippage_rate: float = 0.0005
    max_entries_per_utc_day: int = 15
    max_concurrent_positions: int = 3
    expected_interval_ms: int | None = None
    strict_missing_intervals: bool = True
    max_total_risk_fraction: float = 0.03
    max_group_gross_notional_usdt: float | None = None
    symbol_groups: Mapping[str, str] = field(default_factory=dict)
    max_leverage: float = 1.0
    require_liquidation_model: bool = False
    require_mark_price_data: bool = False
    discard_signals_while_position_open: bool = False
    daily_entry_utc_offset_ms: int = 0

    def validate(self) -> None:
        if not 0 < self.risk_fraction < 1:
            raise ValueError("risk_fraction must be between 0 and 1")
        if self.max_notional_usdt <= 0 or self.max_gross_notional_usdt <= 0 or self.fee_rate < 0:
            raise ValueError("invalid notional or fee")
        if not 0 <= self.slippage_rate < 1:
            raise ValueError("invalid slippage")
        if self.max_entries_per_utc_day < 1 or self.max_concurrent_positions < 1:
            raise ValueError("position and daily limits must be positive")
        if not 0 < self.max_total_risk_fraction < 1:
            raise ValueError("max_total_risk_fraction must be between 0 and 1")
        if self.max_group_gross_notional_usdt is not None and self.max_group_gross_notional_usdt <= 0:
            raise ValueError("max_group_gross_notional_usdt must be positive")
        if not 1.0 <= self.max_leverage <= 20.0:
            raise ValueError("max_leverage must be between 1 and 20")
        if self.expected_interval_ms is not None and self.expected_interval_ms <= 0:
            raise ValueError("expected_interval_ms must be positive")
        if self.daily_entry_utc_offset_ms < 0:
            raise ValueError("daily_entry_utc_offset_ms must be non-negative")


@dataclass
class Position:
    symbol: str
    direction: str
    entry_timestamp_ms: int
    entry_price: float
    quantity: float
    stop_price: float
    target_price: float
    entry_fee: float
    funding_cashflow: float = 0.0
    last_funding_check_timestamp_ms: int = 0
    initial_margin_usdt: float = 0.0


@dataclass(frozen=True)
class Trade:
    symbol: str
    direction: str
    entry_timestamp_ms: int
    exit_timestamp_ms: int
    entry_price: float
    exit_price: float
    quantity: float
    gross_pnl: float
    fees: float
    funding: float
    net_pnl: float
    exit_reason: str


@dataclass
class SimulationResult:
    initial_cash: float
    cash: float
    equity_curve: list[tuple[int, float]] = field(default_factory=list)
    trades: list[Trade] = field(default_factory=list)
    open_positions: list[Position] = field(default_factory=list)
    rejected_signals: list[tuple[Signal, str]] = field(default_factory=list)
    ambiguous_funding: list[tuple[str, int]] = field(default_factory=list)
    missing_candle_intervals: list[tuple[str, int, int]] = field(default_factory=list)
    fees_paid: float = 0.0
    funding_cashflow: float = 0.0
    max_drawdown_fraction: float = 0.0
    reserved_margin_usdt: float = 0.0
    available_cash_usdt: float = 0.0
    available_collateral_usdt: float = 0.0
    margin_curve: list[tuple[int, float, float]] = field(default_factory=list)
    liquidation_model_status: str = "NOT_IMPLEMENTED_REQUIRES_MARK_PRICE_AND_TIER_DATA"
    mark_price_data_status: str = "LEGACY_TRADE_PRICE_FALLBACK"


def _validate_signal(signal: Signal) -> None:
    if signal.direction not in {"LONG", "SHORT"}:
        raise ValueError("signal direction must be LONG or SHORT")
    if signal.stop_price <= 0 or signal.target_price <= 0:
        raise ValueError("stop and target must be positive")
    if signal.direction == "LONG" and not signal.stop_price < signal.target_price:
        raise ValueError("long stop must be below target")
    if signal.direction == "SHORT" and not signal.target_price < signal.stop_price:
        raise ValueError("short target must be below stop")


def _exit_hit(position: Position, candle: Candle):
    """Return (raw price, reason); stop wins if both stop and target touch."""
    if position.direction == "LONG":
        stop_hit, target_hit = candle.low <= position.stop_price, candle.high >= position.target_price
    else:
        stop_hit, target_hit = candle.high >= position.stop_price, candle.low <= position.target_price
    if stop_hit:
        return stop_fill_price(candle.open, position.stop_price, position.direction), "STOP"
    if target_hit:
        return position.target_price, "TARGET"
    return None


def simulate_portfolio(
    candles: Iterable[Candle],
    signals: Iterable[Signal],
    funding_by_symbol: Mapping[str, Sequence],
    initial_cash: float,
    config: SimConfig = SimConfig(),
    mark_candles: Iterable[MarkPriceCandle] | None = None,
) -> SimulationResult:
    """Replay candles chronologically; signal timestamp must match a candle close.

    Signals execute at the next available candle open for that symbol. Stop/target
    is evaluated conservatively on that entry candle too. Open positions at the
    end are marked, not force-closed. Funding at exact entry/exit timestamps is
    flagged ambiguous and excluded pending finer-grained event ordering.
    """
    config.validate()
    if config.require_mark_price_data and mark_candles is None:
        raise ValueError("separate mark-price candles are required but were not supplied")
    if config.require_liquidation_model:
        raise ValueError(
            "liquidation model is not implemented; exact mark-price events, "
            "instrument-specific maintenance tiers, account mode, and liquidation "
            "fee rules are required"
        )
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")
    bars: dict[str, list[Candle]] = {}
    for candle in candles:
        candle.validate()
        bars.setdefault(candle.symbol, []).append(candle)
    for symbol, rows in bars.items():
        rows.sort(key=lambda c: c.timestamp_ms)
        stamps = [c.timestamp_ms for c in rows]
        if len(stamps) != len(set(stamps)):
            raise ValueError(f"duplicate candle timestamp for {symbol}")

    mark_bars: dict[str, dict[int, MarkPriceCandle]] = {}
    if mark_candles is not None:
        for mark_candle in mark_candles:
            mark_candle.validate()
            symbol_marks = mark_bars.setdefault(mark_candle.symbol, {})
            if mark_candle.timestamp_ms in symbol_marks:
                raise ValueError(
                    f"duplicate mark-price candle timestamp for {mark_candle.symbol}"
                )
            symbol_marks[mark_candle.timestamp_ms] = mark_candle
        if set(mark_bars) != set(bars):
            raise ValueError("mark-price symbols must exactly match trade-price symbols")
        for symbol, trade_rows in bars.items():
            trade_stamps = {row.timestamp_ms for row in trade_rows}
            mark_stamps = set(mark_bars[symbol])
            if trade_stamps != mark_stamps:
                raise ValueError(
                    f"mark-price timestamps must exactly match trade-price timestamps for {symbol}"
                )

    # Funding timestamps must be unique per instrument; settlement mark prices are
    # validated before replay so malformed data cannot silently alter accounting.
    for symbol, events in funding_by_symbol.items():
        seen_funding = set()
        for event in events:
            if event.timestamp_ms in seen_funding:
                raise ValueError(f"duplicate funding timestamp for {symbol}: {event.timestamp_ms}")
            seen_funding.add(event.timestamp_ms)
            if event.mark_price is not None and event.mark_price <= 0:
                raise ValueError(f"invalid funding mark price for {symbol}: {event.timestamp_ms}")

    signal_map: dict[tuple[str, int], list[Signal]] = {}
    for signal in signals:
        _validate_signal(signal)
        key = (signal.symbol, signal.timestamp_ms)
        if key in signal_map:
            raise ValueError(f"duplicate signal for {signal.symbol} at {signal.timestamp_ms}")
        signal_map.setdefault(key, []).append(signal)

    timeline = sorted({c.timestamp_ms for rows in bars.values() for c in rows})
    by_time = {
        ts: {
            symbol: candle
            for symbol in sorted(bars)
            for candle in bars[symbol]
            if candle.timestamp_ms == ts
        }
        for ts in timeline
    }
    result = SimulationResult(
        initial_cash=initial_cash, cash=initial_cash, available_cash_usdt=initial_cash
    )
    result.mark_price_data_status = (
        "SEPARATE_MARK_PRICE_CANDLES" if mark_candles is not None
        else "LEGACY_TRADE_PRICE_FALLBACK"
    )
    available_signal_keys = {
        (symbol, candle.timestamp_ms)
        for symbol, rows in bars.items() for candle in rows
    }
    for key in list(signal_map):
        if key not in available_signal_keys:
            result.rejected_signals.extend(
                (sig, "SIGNAL_TIMESTAMP_NOT_FOUND") for sig in signal_map.pop(key)
            )
    positions: dict[str, Position] = {}
    pending: dict[str, list[Signal]] = {}
    daily_entries: dict[tuple[str, str], int] = {}
    last_ts: dict[str, int] = {}
    marks: dict[str, float] = {}
    equity_values = [initial_cash]

    for ts in timeline:
        current = by_time[ts]
        exited_this_timestamp: set[str] = set()
        # Mark every instrument at the same event time before processing any entry;
        # this avoids symbol-order bias in cross-portfolio collateral calculations.
        for symbol, candle in current.items():
            mark_candle = (
                mark_bars[symbol][ts] if mark_candles is not None else None
            )
            # Trade OHLC is reserved for fills/stops/targets. Mark OHLC is used
            # only for portfolio valuation and collateral at the event timestamp.
            marks[symbol] = mark_candle.open if mark_candle is not None else candle.open
        # Keep all instruments at their event-time mark opens while entries are
        # sized; publish mark closes only after every symbol at this timestamp is
        # processed, so symbol iteration order cannot affect collateral checks.
        close_marks: dict[str, float] = {}
        # At each instrument's new candle, execute only signals from its prior close.
        for symbol, candle in current.items():
            previous = last_ts.get(symbol)
            if previous is not None and config.expected_interval_ms:
                if ts - previous != config.expected_interval_ms:
                    result.missing_candle_intervals.append((symbol, previous, ts))
                    if config.strict_missing_intervals:
                        raise ValueError(
                            f"missing candle interval for {symbol}: {previous} -> {ts}"
                        )
            if symbol in positions:
                pos = positions[symbol]
                # Resolve the candle exit before charging funding. If this candle
                # exits the position, OHLC cannot tell whether an intrabar settlement
                # happened before or after the stop/target: fail closed and flag it.
                hit = _exit_hit(pos, candle)
                events = [e for e in funding_by_symbol.get(symbol, ())
                          if pos.last_funding_check_timestamp_ms < e.timestamp_ms <= ts]
                for event in events:
                    # Candle timestamps represent candle opens. A settlement strictly
                    # before this open occurred before any stop/target inside this candle,
                    # so it is known to have happened while the prior position was open.
                    # Only an exact open/entry boundary is ambiguous at this resolution.
                    if event.timestamp_ms in {pos.entry_timestamp_ms, ts}:
                        result.ambiguous_funding.append((symbol, event.timestamp_ms))
                    elif event.mark_price is None or event.mark_price <= 0:
                        result.ambiguous_funding.append((symbol, event.timestamp_ms))
                    else:
                        sign = -1 if pos.direction == "LONG" else 1
                        cashflow = sign * event.mark_price * pos.quantity * event.rate
                        result.cash += cashflow
                        result.funding_cashflow += cashflow
                        pos.funding_cashflow += cashflow
                pos.last_funding_check_timestamp_ms = ts
                if hit:
                    raw_exit, reason = hit
                    exit_price = apply_slippage(raw_exit, pos.direction, "EXIT", config.slippage_rate)
                    exit_fee = exit_price * pos.quantity * config.fee_rate
                    gross = mark_to_market_pnl(pos.entry_price, exit_price, pos.quantity, pos.direction)
                    total_fees = pos.entry_fee + exit_fee
                    net = gross - total_fees + pos.funding_cashflow
                    result.cash += gross - exit_fee
                    result.fees_paid += exit_fee
                    result.trades.append(Trade(symbol, pos.direction, pos.entry_timestamp_ms,
                        ts, pos.entry_price, exit_price, pos.quantity, gross, total_fees,
                        pos.funding_cashflow, net, reason))
                    del positions[symbol]
                    exited_this_timestamp.add(symbol)
                else:
                    # Entry fee already deducted from cash; unrealized PnL is marked below.
                    pass
            if symbol not in positions and symbol in pending:
                for sig in pending.pop(symbol):
                    day = str((ts + config.daily_entry_utc_offset_ms) // 86_400_000)
                    day_key = (symbol, day)
                    total_day = sum(v for (s, d), v in daily_entries.items() if d == day)
                    if total_day >= config.max_entries_per_utc_day:
                        result.rejected_signals.append((sig, "DAILY_ENTRY_LIMIT")); continue
                    if len(positions) >= config.max_concurrent_positions:
                        result.rejected_signals.append((sig, "MAX_CONCURRENT_POSITIONS")); continue
                    if symbol in positions:
                        result.rejected_signals.append((sig, "SYMBOL_ALREADY_OPEN")); continue
                    entry = apply_slippage(candle.open, sig.direction, "ENTRY", config.slippage_rate)
                    if ((sig.direction == "LONG" and (sig.stop_price >= entry or sig.target_price <= entry)) or
                        (sig.direction == "SHORT" and (sig.stop_price <= entry or sig.target_price >= entry))):
                        result.rejected_signals.append((sig, "INVALID_STOP_OR_TARGET_RELATIVE_TO_FILL")); continue
                    marked_unrealized = sum(
                        mark_to_market_pnl(p.entry_price, marks.get(sym, p.entry_price),
                                            p.quantity, p.direction)
                        for sym, p in positions.items()
                    )
                    equity_for_sizing = result.cash + marked_unrealized
                    qty_risk = risk_sized_quantity(equity_for_sizing, config.risk_fraction, entry, sig.stop_price)
                    stop_distance = abs(entry - sig.stop_price)
                    current_open_risk = sum(
                        abs(p.entry_price - p.stop_price) * p.quantity
                        for p in positions.values()
                    )
                    remaining_total_risk = max(
                        0.0, equity_for_sizing * config.max_total_risk_fraction - current_open_risk
                    )
                    qty_total_risk = remaining_total_risk / stop_distance
                    current_gross = sum(p.entry_price * p.quantity for p in positions.values())
                    remaining_gross = max(0.0, config.max_gross_notional_usdt - current_gross)
                    group = config.symbol_groups.get(symbol, symbol)
                    group_gross = sum(
                        p.entry_price * p.quantity for sym, p in positions.items()
                        if config.symbol_groups.get(sym, sym) == group
                    )
                    if config.max_group_gross_notional_usdt is None:
                        remaining_group = float("inf")
                    else:
                        remaining_group = max(
                            0.0, config.max_group_gross_notional_usdt - group_gross
                        )
                    reserved_now = sum(p.initial_margin_usdt for p in positions.values())
                    available_now = equity_for_sizing - reserved_now
                    # Initial margin is reserved collateral, not an expense: it remains
                    # part of equity but cannot be reused for another position.
                    margin_qty_cap = max(0.0, available_now) / (
                        entry * (1.0 / config.max_leverage + config.fee_rate)
                    )
                    qty = min(
                        qty_risk, qty_total_risk, config.max_notional_usdt / entry,
                        remaining_gross / entry, remaining_group / entry, margin_qty_cap,
                    )
                    if qty <= 0:
                        if available_now <= 0 or margin_qty_cap <= 0:
                            reason = "INSUFFICIENT_AVAILABLE_MARGIN"
                        elif remaining_total_risk <= 0:
                            reason = "TOTAL_RISK_LIMIT"
                        elif remaining_group <= 0:
                            reason = "CORRELATED_GROUP_EXPOSURE_LIMIT"
                        else:
                            reason = "GROSS_EXPOSURE_LIMIT"
                        result.rejected_signals.append((sig, reason)); continue
                    fee = entry * qty * config.fee_rate
                    initial_margin = entry * qty / config.max_leverage
                    if initial_margin + fee > available_now + 1e-9:
                        result.rejected_signals.append((sig, "INSUFFICIENT_AVAILABLE_MARGIN")); continue
                    pos = Position(
                        symbol, sig.direction, ts, entry, qty, sig.stop_price,
                        sig.target_price, fee, 0.0, ts, initial_margin
                    )
                    if any(e.timestamp_ms == ts for e in funding_by_symbol.get(symbol, ())):
                        result.ambiguous_funding.append((symbol, ts))
                    positions[symbol] = pos
                    result.cash -= fee
                    result.fees_paid += fee
                    daily_entries[day_key] = daily_entries.get(day_key, 0) + 1
                    # Entry candle is eligible for stop/target after the open fill.
                    hit = _exit_hit(pos, candle)
                    if hit:
                        raw_exit, reason = hit
                        exit_price = apply_slippage(raw_exit, pos.direction, "EXIT", config.slippage_rate)
                        exit_fee = exit_price * qty * config.fee_rate
                        gross = mark_to_market_pnl(entry, exit_price, qty, pos.direction)
                        net = gross - fee - exit_fee
                        result.cash += gross - exit_fee
                        result.fees_paid += exit_fee
                        result.trades.append(Trade(symbol, pos.direction, ts, ts, entry,
                            exit_price, qty, gross, fee + exit_fee, 0.0, net, reason))
                        del positions[symbol]
            # New signals created at this candle close are queued for the next bar.
            new_signals = signal_map.get((symbol, ts), ())
            if config.discard_signals_while_position_open and (
                symbol in positions or symbol in exited_this_timestamp
            ):
                result.rejected_signals.extend(
                    (sig, "SIGNAL_WHILE_POSITION_OPEN_OR_EXITED") for sig in new_signals
                )
            else:
                pending.setdefault(symbol, []).extend(new_signals)
            mark_candle = (
                mark_bars[symbol][ts] if mark_candles is not None else None
            )
            close_marks[symbol] = (
                mark_candle.close if mark_candle is not None else candle.close
            )
            last_ts[symbol] = ts

        marks.update(close_marks)
        unrealized = sum(mark_to_market_pnl(p.entry_price, marks.get(s, p.entry_price),
                        p.quantity, p.direction) for s, p in positions.items())
        equity = result.cash + unrealized
        result.equity_curve.append((ts, equity))
        equity_values.append(equity)
        reserved = sum(p.initial_margin_usdt for p in positions.values())
        available = equity - reserved
        result.margin_curve.append((ts, reserved, available))

    # Resolve funding settlements inside the final observed candle. No later
    # candle exists to advance the normal event loop, but a position that survived
    # the final candle's OHLC remained open throughout that candle.
    for symbol, pos in list(positions.items()):
        final_candle = bars[symbol][-1]
        unprocessed = [
            event for event in funding_by_symbol.get(symbol, ())
            if pos.last_funding_check_timestamp_ms < event.timestamp_ms
        ]
        if config.expected_interval_ms is None:
            result.ambiguous_funding.extend(
                (symbol, event.timestamp_ms) for event in unprocessed
            )
            continue
        horizon = final_candle.timestamp_ms + config.expected_interval_ms
        for event in unprocessed:
            if event.timestamp_ms > horizon:
                continue  # Settlement is after the test's final candle horizon.
            if event.timestamp_ms == horizon or event.mark_price is None or event.mark_price <= 0:
                result.ambiguous_funding.append((symbol, event.timestamp_ms))
                continue
            sign = -1 if pos.direction == "LONG" else 1
            cashflow = sign * event.mark_price * pos.quantity * event.rate
            result.cash += cashflow
            result.funding_cashflow += cashflow
            pos.funding_cashflow += cashflow
        pos.last_funding_check_timestamp_ms = horizon

    # Final-candle settlements change cash after the normal mark loop; refresh the
    # final equity point and drawdown input so the ledger still reconciles exactly.
    if result.equity_curve:
        final_ts = result.equity_curve[-1][0]
        final_unrealized = sum(
            mark_to_market_pnl(p.entry_price, marks.get(sym, p.entry_price),
                               p.quantity, p.direction)
            for sym, p in positions.items()
        )
        final_equity = result.cash + final_unrealized
        result.equity_curve[-1] = (final_ts, final_equity)
        equity_values[-1] = final_equity

    # Report any pending signal that never had a following executable candle.
    for queued in pending.values():
        for sig in queued:
            result.rejected_signals.append((sig, "NO_NEXT_CANDLE"))
    result.open_positions = list(positions.values())
    result.reserved_margin_usdt = sum(p.initial_margin_usdt for p in positions.values())
    result.available_cash_usdt = result.cash - result.reserved_margin_usdt
    final_equity_for_collateral = (
        result.equity_curve[-1][1] if result.equity_curve else result.cash
    )
    result.available_collateral_usdt = (
        final_equity_for_collateral - result.reserved_margin_usdt
    )
    if result.margin_curve and result.equity_curve:
        result.margin_curve[-1] = (
            result.equity_curve[-1][0], result.reserved_margin_usdt,
            result.available_collateral_usdt,
        )
    result.max_drawdown_fraction = _drawdown(equity_values)
    # Reconciliation invariant: cash + current marked unrealized PnL = final marked equity.
    if result.equity_curve:
        final_equity = result.equity_curve[-1][1]
        unrealized = sum(mark_to_market_pnl(p.entry_price, marks.get(p.symbol, p.entry_price),
                            p.quantity, p.direction) for p in positions.values())
        if abs((result.cash + unrealized) - final_equity) > 1e-7:
            raise AssertionError("cash plus unrealized PnL does not reconcile to equity")
    return result


def _drawdown(values: Sequence[float]) -> float:
    peak = values[0] if values else 0.0
    worst = 0.0
    for value in values:
        peak = max(peak, value)
        if peak > 0:
            worst = max(worst, (peak - value) / peak)
    return worst
