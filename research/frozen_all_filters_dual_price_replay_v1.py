"""Replay the frozen all_filters candidate through the dual-price portfolio simulator.

Research only. The signal rules are copied from the predeclared candidate source;
this runner does not optimize, retune, or place orders.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import math
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from research.portfolio_simulator_v2 import (
    Candle, MarkPriceCandle, Signal, SimConfig, Trade, simulate_portfolio,
)

SYMBOLS = ("BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP",
           "BNB-USDT-SWAP", "XRP-USDT-SWAP")
WARMUP_START = datetime(2025, 8, 11, tzinfo=timezone.utc)
TEST_START = datetime(2025, 8, 25, tzinfo=timezone.utc)
TEST_END = datetime(2025, 11, 23, tzinfo=timezone.utc)  # exclusive, frozen source
DATA_END = datetime(2025, 11, 24, tzinfo=timezone.utc)
INTERVAL_15M = 900_000
INTERVAL_1H = 3_600_000
INTERVAL_4H = 14_400_000
EXPECTED = {
    "trade_price_15m.csv": ("TRADE_PRICE", "15m", INTERVAL_15M),
    "trade_price_1h.csv": ("TRADE_PRICE", "1H", INTERVAL_1H),
    "trade_price_4h.csv": ("TRADE_PRICE", "4H", INTERVAL_4H),
    "mark_price_15m.csv": ("MARK_PRICE", "15m", INTERVAL_15M),
}


class ReplayDataError(ValueError):
    pass


def _ms(dt: datetime) -> int:
    return int(dt.timestamp() * 1000)


def _read_dataset(root: Path, filename: str) -> dict[str, list[dict]]:
    basis, bar, interval = EXPECTED[filename]
    path = root / filename
    manifest_path = root / filename.replace(".csv", ".manifest.json")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        raw = path.read_bytes()
    except (OSError, json.JSONDecodeError) as exc:
        raise ReplayDataError(f"cannot read {filename} and manifest: {exc}") from exc
    if manifest.get("schema_version") != "okx-all-filters-dataset-v1":
        raise ReplayDataError(f"{filename}: manifest schema mismatch")
    if manifest.get("price_basis") != basis or manifest.get("bar") != bar:
        raise ReplayDataError(f"{filename}: manifest basis/bar mismatch")
    if manifest.get("window_start_utc") != WARMUP_START.isoformat() or manifest.get("window_end_exclusive_utc") != DATA_END.isoformat():
        raise ReplayDataError(f"{filename}: manifest window mismatch")
    if hashlib.sha256(raw).hexdigest() != manifest.get("csv_sha256"):
        raise ReplayDataError(f"{filename}: CSV SHA-256 mismatch")

    expected_stamps = list(range(_ms(WARMUP_START), _ms(DATA_END), interval))
    expected_per_symbol = len(expected_stamps)
    by_symbol = {symbol: [] for symbol in SYMBOLS}
    try:
        reader = csv.DictReader(raw.decode("utf-8-sig").splitlines())
        required = {"symbol", "timestamp_ms", "open", "high", "low", "close", "bar", "price_basis"}
        if basis == "TRADE_PRICE":
            required.add("volume")
        if not required.issubset(set(reader.fieldnames or [])):
            raise ReplayDataError(f"{filename}: required CSV columns missing")
        for row in reader:
            symbol = row["symbol"]
            if symbol not in by_symbol or row["bar"] != bar or row["price_basis"] != basis:
                raise ReplayDataError(f"{filename}: unexpected symbol, bar, or price basis")
            try:
                ts = int(row["timestamp_ms"])
                values = {key: float(row[key]) for key in ("open", "high", "low", "close")}
                volume = float(row["volume"]) if basis == "TRADE_PRICE" else 0.0
            except (TypeError, ValueError):
                raise ReplayDataError(f"{filename}: invalid numeric value") from None
            if ts <= 0 or any(not math.isfinite(v) or v <= 0 for v in values.values()):
                raise ReplayDataError(f"{filename}: invalid timestamp or OHLC")
            if not math.isfinite(volume) or volume < 0:
                raise ReplayDataError(f"{filename}: invalid volume")
            if values["high"] < max(values["open"], values["close"], values["low"]):
                raise ReplayDataError(f"{filename}: invalid high")
            if values["low"] > min(values["open"], values["close"], values["high"]):
                raise ReplayDataError(f"{filename}: invalid low")
            by_symbol[symbol].append({"ts": ts, **values, "v": volume})
    except UnicodeDecodeError as exc:
        raise ReplayDataError(f"{filename}: invalid UTF-8") from exc

    for symbol, rows in by_symbol.items():
        rows.sort(key=lambda x: x["ts"])
        stamps = [x["ts"] for x in rows]
        if len(stamps) != expected_per_symbol or stamps != expected_stamps:
            raise ReplayDataError(f"{filename}: exact timestamp coverage mismatch for {symbol}")
        if manifest.get("symbols", {}).get(symbol) != expected_per_symbol:
            raise ReplayDataError(f"{filename}: manifest row count mismatch for {symbol}")
    if sum(map(len, by_symbol.values())) != manifest.get("total_rows"):
        raise ReplayDataError(f"{filename}: total row count mismatch")
    return by_symbol


def ema(values: list[float], period: int) -> list[float]:
    if not values:
        return []
    alpha = 2.0 / (period + 1.0)
    out = [values[0]]
    for value in values[1:]:
        out.append(value * alpha + out[-1] * (1.0 - alpha))
    return out


def adx_series(bars: list[dict], period: int = 14) -> list[float | None]:
    out: list[float | None] = [None] * len(bars)
    tr, pdm, mdm = [], [], []
    for i in range(1, len(bars)):
        current, previous = bars[i], bars[i-1]
        up = current["high"] - previous["high"]
        down = previous["low"] - current["low"]
        pdm.append(up if up > down and up > 0 else 0.0)
        mdm.append(down if down > up and down > 0 else 0.0)
        tr.append(max(current["high"]-current["low"],
                      abs(current["high"]-previous["close"]),
                      abs(current["low"]-previous["close"])))
    if len(tr) < period * 2:
        return out
    smooth_tr, smooth_pdm, smooth_mdm = sum(tr[:period]), sum(pdm[:period]), sum(mdm[:period])
    dx = []
    for j in range(period-1, len(tr)):
        if j > period-1:
            smooth_tr = smooth_tr - smooth_tr/period + tr[j]
            smooth_pdm = smooth_pdm - smooth_pdm/period + pdm[j]
            smooth_mdm = smooth_mdm - smooth_mdm/period + mdm[j]
        pdi = 100.0 * smooth_pdm / smooth_tr if smooth_tr else 0.0
        mdi = 100.0 * smooth_mdm / smooth_tr if smooth_tr else 0.0
        denominator = pdi + mdi
        dx.append(100.0 * abs(pdi-mdi) / denominator if denominator else 0.0)
        index = j + 1
        if len(dx) == period:
            out[index] = sum(dx) / period
        elif len(dx) > period and out[index-1] is not None:
            out[index] = (out[index-1] * (period-1) + dx[-1]) / period
    return out


def atr_for_bar(bars: list[dict], index: int) -> float:
    window = bars[max(0, index-99):index+1]
    ranges = []
    for k in range(1, len(window)):
        current, previous = window[k], window[k-1]
        ranges.append(max(
            current["high"] - current["low"],
            abs(current["high"] - previous["close"]),
            abs(current["low"] - previous["close"]),
        ))
    return sum(ranges[-14:]) / 14.0


def rsi14(closes: list[float], index: int) -> float:
    changes = [closes[k] - closes[k-1] for k in range(index-13, index+1)]
    gains = [max(value, 0.0) for value in changes]
    losses = [max(-value, 0.0) for value in changes]
    average_gain = sum(gains) / 14.0
    average_loss = sum(losses) / 14.0
    if average_loss == 0:
        return 100.0 if average_gain else 50.0
    return 100.0 - 100.0 / (1.0 + average_gain / average_loss)


def build_frozen_signals(
    symbol: str, bars: list[dict], h1: list[dict], h4: list[dict]
) -> tuple[list[Signal], int]:
    closes = [bar["close"] for bar in bars]
    volumes = [bar["v"] for bar in bars]
    ema50 = ema(closes, 50)
    adx = adx_series(bars, 14)
    h1_close_times = [bar["ts"] + INTERVAL_1H for bar in h1]
    h4_close_times = [bar["ts"] + INTERVAL_4H for bar in h4]
    h1_ema = ema([bar["close"] for bar in h1], 50)
    h4_ema = ema([bar["close"] for bar in h4], 50)
    atr_pct_history: list[float] = []
    signals: list[Signal] = []
    candidates_after_all_filters = 0
    test_start_ms, test_end_ms = _ms(TEST_START), _ms(TEST_END)

    for i in range(99, len(bars)-1):
        atr = atr_for_bar(bars, i)
        atr_pct = atr / closes[i]
        strength = rsi14(closes, i)
        prior_volumes = volumes[i-20:i]
        volume_ok = len(prior_volumes) == 20 and volumes[i] > statistics.mean(prior_volumes) * 1.2
        direction = None
        if closes[i] > ema50[i] and 52.0 < strength < 68.0 and volume_ok:
            direction = "LONG"
        elif closes[i] < ema50[i] and 32.0 < strength < 48.0 and volume_ok:
            direction = "SHORT"

        prior_atr = atr_pct_history[-96:]
        atr_median = statistics.median(prior_atr) if len(prior_atr) == 96 else None
        atr_regime_ok = (
            atr_median is not None and atr_median > 0
            and 0.5 * atr_median <= atr_pct <= 2.0 * atr_median
        )

        signal_close_ts = bars[i]["ts"] + INTERVAL_15M
        j1 = bisect.bisect_right(h1_close_times, signal_close_ts) - 1
        j4 = bisect.bisect_right(h4_close_times, signal_close_ts) - 1
        if direction and j1 >= 49 and j4 >= 49:
            mtf_ok = (
                h1[j1]["close"] > h1_ema[j1] and h4[j4]["close"] > h4_ema[j4]
                if direction == "LONG" else
                h1[j1]["close"] < h1_ema[j1] and h4[j4]["close"] < h4_ema[j4]
            )
        else:
            mtf_ok = False

        adx_ok = adx[i] is not None and adx[i] >= 18.0
        prior_bars = bars[i-20:i]
        if len(prior_bars) == 20:
            prior_high = max(bar["high"] for bar in prior_bars)
            prior_low = min(bar["low"] for bar in prior_bars)
            sr_room_ok = (
                prior_high - closes[i] >= 0.5 * atr
                if direction == "LONG" else
                closes[i] - prior_low >= 0.5 * atr
            ) if direction else False
        else:
            sr_room_ok = False

        if direction and mtf_ok and adx_ok and sr_room_ok and atr_regime_ok:
            signal_ts = bars[i]["ts"]
            next_bar = bars[i+1]
            if test_start_ms <= signal_ts < test_end_ms and next_bar["ts"] < test_end_ms:
                risk = atr * 1.5
                entry_reference = next_bar["open"]
                if direction == "LONG":
                    stop, target = entry_reference-risk, entry_reference+2.0*risk
                else:
                    stop, target = entry_reference+risk, entry_reference-2.0*risk
                if stop > 0 and target > 0:
                    signals.append(Signal(symbol, signal_ts, direction, stop, target))
                    candidates_after_all_filters += 1
        atr_pct_history.append(atr_pct)
    return signals, candidates_after_all_filters


def _trade_metrics(trades: list[Trade], stop_by_entry: dict) -> dict:
    rows = []
    for trade in trades:
        stop = stop_by_entry.get((trade.symbol, trade.entry_timestamp_ms))
        if stop is None:
            raise AssertionError("closed trade cannot be linked to its frozen signal stop")
        risk_usdt = abs(trade.entry_price-stop) * trade.quantity
        net_r = trade.net_pnl / risk_usdt if risk_usdt > 0 else 0.0
        rows.append((trade, net_r, risk_usdt))
    wins = [r for _, r, _ in rows if r > 0]
    losses = [r for _, r, _ in rows if r < 0]
    gross_profit_r = sum(wins)
    gross_loss_r = -sum(losses)
    return {
        "closed_trades": len(rows),
        "wins_net": len(wins),
        "losses_net": len(losses),
        "win_rate_pct": 100.0*len(wins)/(len(wins)+len(losses)) if wins or losses else 0.0,
        "closed_net_R": sum(r for _, r, _ in rows),
        "average_closed_net_R": statistics.mean([r for _, r, _ in rows]) if rows else 0.0,
        "profit_factor_R": gross_profit_r/gross_loss_r if gross_loss_r else None,
        "net_pnl_usdt": sum(t.net_pnl for t, _, _ in rows),
        "fees_paid_usdt": sum(t.fees for t, _, _ in rows),
        "long_trades": sum(t.direction == "LONG" for t, _, _ in rows),
        "short_trades": sum(t.direction == "SHORT" for t, _, _ in rows),
    }


def _max_drawdown(curve: list[tuple[int, float]]) -> float:
    peak = 0.0
    maximum = 0.0
    for _, equity in curve:
        peak = max(peak, equity)
        if peak > 0:
            maximum = max(maximum, (peak-equity)/peak)
    return maximum


def run_replay(data_dir: Path, output_dir: Path) -> dict:
    datasets = {name: _read_dataset(data_dir, name) for name in EXPECTED}
    test_start_ms, test_end_ms = _ms(TEST_START), _ms(TEST_END)
    trade_bars: list[Candle] = []
    mark_bars: list[MarkPriceCandle] = []
    all_signals: list[Signal] = []
    signal_counts = {}
    stop_by_entry = {}

    for symbol in SYMBOLS:
        all_15m = datasets["trade_price_15m.csv"][symbol]
        h1 = datasets["trade_price_1h.csv"][symbol]
        h4 = datasets["trade_price_4h.csv"][symbol]
        mark_15m = datasets["mark_price_15m.csv"][symbol]
        signals, count = build_frozen_signals(symbol, all_15m, h1, h4)
        signal_counts[symbol] = count
        selected = [bar for bar in all_15m if test_start_ms <= bar["ts"] < test_end_ms]
        selected_marks = [bar for bar in mark_15m if test_start_ms <= bar["ts"] < test_end_ms]
        if len(selected) != 8640 or len(selected_marks) != 8640:
            raise ReplayDataError(f"{symbol}: test-period 15m trade/mark bars must both equal 8640")
        if [b["ts"] for b in selected] != [b["ts"] for b in selected_marks]:
            raise ReplayDataError(f"{symbol}: test-period trade/mark timestamps do not align")
        trade_bars.extend(Candle(symbol, b["ts"], b["open"], b["high"], b["low"], b["close"])
                          for b in selected)
        mark_bars.extend(MarkPriceCandle(symbol, b["ts"], b["open"], b["high"], b["low"], b["close"])
                         for b in selected_marks)
        for signal in signals:
            next_bar = next((b for b in selected if b["ts"] > signal.timestamp_ms), None)
            if next_bar is None:
                continue
            all_signals.append(signal)
            stop_by_entry[(symbol, next_bar["ts"])] = signal.stop_price

    config = SimConfig(
        risk_fraction=0.01,
        max_notional_usdt=1_000_000_000.0,
        max_gross_notional_usdt=1_000_000_000.0,
        fee_rate=0.0005,
        slippage_rate=0.0002,
        max_entries_per_utc_day=15,
        max_concurrent_positions=5,
        expected_interval_ms=INTERVAL_15M,
        strict_missing_intervals=True,
        max_total_risk_fraction=0.99,
        max_leverage=1.0,
        require_mark_price_data=True,
        discard_signals_while_position_open=True,
    )
    result = simulate_portfolio(
        trade_bars, all_signals, {}, 1000.0, config, mark_candles=mark_bars
    )
    overall = _trade_metrics(result.trades, stop_by_entry)
    per_symbol = {}
    per_direction = {}
    for symbol in SYMBOLS:
        per_symbol[symbol] = _trade_metrics(
            [t for t in result.trades if t.symbol == symbol], stop_by_entry
        )
    for direction in ("LONG", "SHORT"):
        per_direction[direction] = _trade_metrics(
            [t for t in result.trades if t.direction == direction], stop_by_entry
        )

    rejection_counts = Counter(reason for _, reason in result.rejected_signals)
    open_position_rows = []
    for position in result.open_positions:
        last_mark = next(b for b in datasets["mark_price_15m.csv"][position.symbol]
                         if b["ts"] == test_end_ms-INTERVAL_15M)
        unrealized = (
            (last_mark["close"]-position.entry_price)*position.quantity
            if position.direction == "LONG"
            else (position.entry_price-last_mark["close"])*position.quantity
        )
        open_position_rows.append({
            "symbol": position.symbol, "direction": position.direction,
            "entry_timestamp_ms": position.entry_timestamp_ms,
            "entry_price": position.entry_price, "quantity": position.quantity,
            "mark_price_final_close": last_mark["close"],
            "unrealized_pnl_mark_basis_usdt": unrealized,
        })

    report = {
        "status": "PASS",
        "classification": "FROZEN_ALL_FILTERS_REPLAY_ON_PREVIOUSLY_USED_HOLDOUT_PERIOD_NOT_NEW_INDEPENDENT_VALIDATION",
        "candidate": "all_filters",
        "source_rule_set": {
            "baseline": "15m close above/below EMA50; RSI14 LONG 52-68 / SHORT 32-48; volume greater than 1.2x mean of previous 20 closed 15m candles",
            "filters": {
                "mtf": "15m direction agrees with last fully closed 1H and 4H EMA50",
                "adx": "ADX(14) >= 18 on 15m",
                "sr_room": "at least 0.5 ATR room to prior 20-bar high (LONG) or low (SHORT)",
                "atr_regime": "current ATR/price between 0.5x and 2.0x median of prior 96 15m bars",
            },
            "stop_target": "ATR(14) stop distance 1.5x; target 2R",
            "entry": "next 15m Trade Price candle open",
            "position_rules": "one open position per symbol; maximum 15 entries per UTC day; no same-bar re-entry after an existing position exits",
        },
        "period": {
            "warmup_start_utc": WARMUP_START.isoformat(),
            "test_start_utc_inclusive": TEST_START.isoformat(),
            "test_end_utc_exclusive": TEST_END.isoformat(),
            "source_archive_end_utc_exclusive": DATA_END.isoformat(),
        },
        "data": {
            "trade_15m_rows_per_symbol": 10080,
            "trade_1h_rows_per_symbol": 2520,
            "trade_4h_rows_per_symbol": 630,
            "mark_15m_rows_per_symbol": 10080,
            "test_15m_rows_per_symbol": 8640,
            "test_symbols": list(SYMBOLS),
            "trade_15m_sha256": json.loads((data_dir/"trade_price_15m.manifest.json").read_text())["csv_sha256"],
            "trade_1h_sha256": json.loads((data_dir/"trade_price_1h.manifest.json").read_text())["csv_sha256"],
            "trade_4h_sha256": json.loads((data_dir/"trade_price_4h.manifest.json").read_text())["csv_sha256"],
            "mark_15m_sha256": json.loads((data_dir/"mark_price_15m.manifest.json").read_text())["csv_sha256"],
        },
        "candidate_signals_after_all_filters_by_symbol": signal_counts,
        "candidate_signals_after_all_filters_total": sum(signal_counts.values()),
        "simulation_assumptions": {
            "initial_balance_usdt": 1000.0,
            "risk_fraction_per_trade": 0.01,
            "max_leverage": 1.0,
            "fee_per_side": 0.0005,
            "slippage_per_side": 0.0002,
            "max_entries_per_utc_day": 15,
            "max_concurrent_positions": 5,
            "funding": "NOT_INCLUDED: historical funding for this 2025 window is unavailable in the verified public source set",
            "liquidation": "NOT_SIMULATED: historical maintenance tiers and event-level liquidation data unavailable",
        },
        "overall": {
            **overall,
            "open_positions_at_end": len(result.open_positions),
            "final_balance_usdt": result.cash,
            "final_equity_mark_basis_usdt": result.equity_curve[-1][1] if result.equity_curve else result.cash,
            "max_drawdown_fraction": result.max_drawdown_fraction,
            "max_drawdown_from_equity_curve_pct": _max_drawdown(result.equity_curve)*100,
            "mark_price_data_status": result.mark_price_data_status,
            "missing_candle_intervals": len(result.missing_candle_intervals),
            "ambiguous_funding_events": len(result.ambiguous_funding),
            "rejected_signals_by_reason": dict(rejection_counts),
        },
        "per_symbol": per_symbol,
        "per_direction": per_direction,
        "open_positions_marked_to_final_mark_close": open_position_rows,
        "limitations": [
            "This is a reproduction on the same Aug 25-Nov 22, 2025 period previously used by the frozen holdout, not a new independent test.",
            "Funding is excluded because the verified public historical source does not cover this old window; results are before funding.",
            "1x unleveraged collateral and 1% risk sizing are explicit portfolio assumptions and differ from the original R-only report.",
            "The portfolio simulator applies slippage to actual entry and exit fill prices; the earlier R-only study deducted fixed per-side costs, so exact numerical equality is not expected.",
            "Mark Price is used for valuation only; Trade Price OHLC triggers stop/target fills. No liquidation simulation is performed.",
            "Trade OHLC candles do not guarantee executable fills; spread, order-book depth, and intrabar sequence are unavailable.",
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir/"frozen_all_filters_dual_price_replay.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf-8"
    )
    fields = [
        "symbol", "direction", "entry_timestamp_ms", "exit_timestamp_ms",
        "entry_price", "exit_price", "quantity", "gross_pnl", "fees",
        "funding", "net_pnl", "exit_reason",
    ]
    with (output_dir/"trades.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for trade in result.trades:
            writer.writerow({field: getattr(trade, field) for field in fields})
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    report = run_replay(args.data_dir, args.output_dir)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
