"""Control-only integration run for real aligned OKX trade/mark 4H data.

This is not a strategy backtest and its single fixed probe signal is not a
performance result. It verifies the real CSVs reach the simulator on separate
price bases without look-ahead or accidental price substitution.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from research.backtest_engine_v2 import apply_slippage
from research.okx_dual_price_dataset_v1 import (
    INTERVAL_MS, load_dual_price_datasets,
)
from research.portfolio_simulator_v2 import (
    Signal, SimConfig, simulate_portfolio,
)


def run_control(trade_csv: Path, trade_manifest: Path,
                mark_csv: Path, mark_manifest: Path,
                output_json: Path) -> dict:
    trade, mark, dataset_summary = load_dual_price_datasets(
        trade_csv, trade_manifest, mark_csv, mark_manifest
    )
    symbols = sorted({c.symbol for c in trade})
    config = SimConfig(
        expected_interval_ms=INTERVAL_MS,
        strict_missing_intervals=True,
        require_mark_price_data=True,
        max_notional_usdt=100.0,
        max_gross_notional_usdt=300.0,
    )
    initial_cash = 1000.0

    baseline = simulate_portfolio(
        trade, [], {}, initial_cash, config, mark_candles=mark
    )
    if baseline.mark_price_data_status != "SEPARATE_MARK_PRICE_CANDLES":
        raise AssertionError("baseline did not use separate mark-price data")
    if len(baseline.equity_curve) != 546 or baseline.trades or baseline.open_positions:
        raise AssertionError("no-signal baseline did not remain flat over all 546 bars")
    if abs(baseline.equity_curve[-1][1] - initial_cash) > 1e-9:
        raise AssertionError("no-signal baseline equity must remain equal to initial cash")
    if baseline.missing_candle_intervals:
        raise AssertionError("baseline reported missing intervals")

    btc_trade = sorted((c for c in trade if c.symbol == "BTC-USDT-SWAP"),
                       key=lambda c: c.timestamp_ms)
    btc_mark = sorted((c for c in mark if c.symbol == "BTC-USDT-SWAP"),
                      key=lambda c: c.timestamp_ms)
    if len(btc_trade) != 546 or len(btc_mark) != 546:
        raise AssertionError("BTC probe series must contain exactly 546 aligned candles")

    last_trade = btc_trade[-1]
    last_mark = btc_mark[-1]
    signal_timestamp = btc_trade[-2].timestamp_ms
    probe_signal = Signal(
        symbol="BTC-USDT-SWAP",
        timestamp_ms=signal_timestamp,
        direction="LONG",
        stop_price=last_trade.open * 0.1,
        target_price=last_trade.open * 10.0,
    )
    smoke = simulate_portfolio(
        trade, [probe_signal], {}, initial_cash, config, mark_candles=mark
    )
    if smoke.mark_price_data_status != "SEPARATE_MARK_PRICE_CANDLES":
        raise AssertionError("signal smoke test did not use separate mark-price data")
    if len(smoke.open_positions) != 1 or smoke.trades:
        raise AssertionError("fixed final-bar probe signal did not remain one open position")
    position = smoke.open_positions[0]
    expected_entry = apply_slippage(
        last_trade.open, "LONG", "ENTRY", config.slippage_rate
    )
    if position.entry_timestamp_ms != last_trade.timestamp_ms:
        raise AssertionError("signal did not execute on the next trade candle")
    if abs(position.entry_price - expected_entry) > 1e-10:
        raise AssertionError("entry fill did not use trade-price next-bar open")
    expected_mark_pnl = (last_mark.close - position.entry_price) * position.quantity
    expected_equity = smoke.cash + expected_mark_pnl
    if not smoke.equity_curve or abs(smoke.equity_curve[-1][1] - expected_equity) > 1e-7:
        raise AssertionError("final equity does not reconcile using mark-price close")
    if smoke.missing_candle_intervals:
        raise AssertionError("signal smoke test reported missing intervals")

    trade_close_pnl = (last_trade.close - position.entry_price) * position.quantity
    result = {
        "status": "PASS",
        "classification": "DATA_AND_SIMULATOR_INTEGRATION_CONTROL_ONLY_NOT_STRATEGY_PERFORMANCE",
        "dataset": dataset_summary,
        "baseline_no_signals": {
            "status": "PASS",
            "bars": len(baseline.equity_curve),
            "initial_cash_usdt": initial_cash,
            "final_equity_usdt": baseline.equity_curve[-1][1],
            "trades": len(baseline.trades),
            "open_positions": len(baseline.open_positions),
            "mark_price_data_status": baseline.mark_price_data_status,
        },
        "fixed_signal_smoke_test": {
            "status": "PASS",
            "signal_timestamp_ms": signal_timestamp,
            "entry_timestamp_ms": position.entry_timestamp_ms,
            "entry_price_trade_basis_with_slippage": position.entry_price,
            "trade_price_final_close": last_trade.close,
            "mark_price_final_close": last_mark.close,
            "unrealized_pnl_mark_basis_usdt": expected_mark_pnl,
            "hypothetical_unrealized_pnl_trade_close_usdt_not_used": trade_close_pnl,
            "final_equity_mark_basis_usdt": smoke.equity_curve[-1][1],
            "open_positions": len(smoke.open_positions),
            "closed_trades": len(smoke.trades),
            "mark_price_data_status": smoke.mark_price_data_status,
        },
        "limits": [
            "The fixed signal is only a plumbing probe, not a strategy or performance result.",
            "Trade OHLC candles do not guarantee executable fills; spread, depth and realistic slippage remain unresolved.",
            "Historical funding and maintenance-margin tiers are unavailable for this period.",
            "No liquidation simulation, exchange execution, real order, Telegram, or production bot is involved.",
        ],
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                            encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trade-csv", type=Path, required=True)
    parser.add_argument("--trade-manifest", type=Path, required=True)
    parser.add_argument("--mark-csv", type=Path, required=True)
    parser.add_argument("--mark-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("dual-price-control-result.json"))
    args = parser.parse_args()
    result = run_control(
        args.trade_csv, args.trade_manifest, args.mark_csv,
        args.mark_manifest, args.output,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
