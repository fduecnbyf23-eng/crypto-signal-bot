# Frozen all_filters — new holdout replay v2

## Proposed period

- Indicator warm-up: 2025-11-09 00:00 UTC inclusive.
- Test: 2025-11-23 00:00 UTC inclusive to 2026-02-21 00:00 UTC exclusive (90 days).
- Five USDT-SWAP instruments: BTC, ETH, SOL, BNB, XRP.
- Trade Price candles: 15m, 1H, 4H; Mark Price candles: 15m.
- Expected per symbol: 9,984 candles for 15m and 2,496 for 1H and 624 for 4H.

## Frozen strategy and simulator

This runner is copied from v1 and changes only the data window, artifact/report names, and period classification. No strategy parameters or signal rules are retuned. The same 1,000 USDT initial balance, 1% risk sizing, 1x leverage, 0.05% per-side fee, 0.02% per-side slippage, max 15 entries per UTC day, and max five concurrent positions are retained.

Trade Price OHLC determines fills/stops/targets. Mark Price is used for valuation. Funding and liquidation remain excluded for the same documented data limitations.

## Independence safeguard

The date range is a proposed unused gap between the earlier 2025-08-25—2025-11-22 holdout and the known 2026-03-31 onward broad study. The workflow does not itself prove no earlier exploratory run touched this period. Before treating this as independent validation, review all prior project workflows, artifacts, and reports for overlap. If overlap is found, discard this period as an independent holdout.

## Safety

Research only. No live/paper trading, no Telegram, no production files, no main-branch changes, and no strategy tuning.
