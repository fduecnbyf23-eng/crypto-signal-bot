# Frozen all_filters dual-price replay v1

## Purpose

Replay the already selected `all_filters` candidate through the dual-price portfolio simulator. The candidate is not retuned or reselected.

## Frozen source

- Source branch: `independent-all-filters-holdout`.
- Source commit: `206b2b8a76bb967c528ad29afaa40897b713e059`.
- Source files: `research/research_ema_filters.py`, `research/backtest_strategy.py`, and `research/test_frozen_all_filters.py`.
- Candidate: `all_filters` only.
- Base signal: 15m EMA50 direction, RSI14 LONG 52–68 / SHORT 32–48, volume greater than 1.2x the previous 20 closed 15m candles.
- Filters: MTF agreement with last fully closed 1H and 4H EMA50; ADX14 >= 18; at least 0.5 ATR room to prior 20-bar high/low; ATR/price between 0.5x and 2.0x the median of prior 96 15m bars.
- Risk rules: ATR stop 1.5x, target 2R; next 15m Trade Price open; one open position per symbol; maximum 15 entries per UTC day; stop-first when both stop and target touch.

## Data window

- Indicator warm-up: 2025-08-11 00:00 UTC.
- Test window: 2025-08-25 00:00 UTC inclusive to 2025-11-23 00:00 UTC exclusive.
- Instruments: BTC/ETH/SOL/BNB/XRP USDT-SWAP.
- Trade Price: 15m, 1H, 4H. Mark Price: 15m.
- Each symbol has 10,080 15m candles, 2,520 1H candles, 630 4H candles, and 10,080 Mark Price 15m candles in the archive. The test period contains 8,640 15m bars per symbol.
- The raw archive was independently re-read by the offline importer; all 1,175 raw pages were verified by SHA-256 and all expected timestamp sequences were complete with no gaps.

## Simulator assumptions

- Initial cash: 1,000 USDT.
- Risk sizing: 1% of equity per trade.
- Leverage: 1x, unleveraged. Available collateral can reject entries; this run recorded insufficient-margin rejections.
- Fee: 0.05% per side. Slippage: 0.02% per side, applied to entry and exit fill prices.
- Trade Price OHLC determines entry/stop/target fills. Mark Price is used for open-position valuation and collateral.
- Funding is excluded because verified public historical funding data is not available for this 2025 window.
- Liquidation is not modeled because historical maintenance tiers and event-level liquidation data are unavailable.

## Result

The result is a portfolio-constrained reproduction on a previously used holdout period. It is not a new independent validation and is not directly numerically comparable to the earlier R-only study because this simulator applies 1x collateral constraints, risk-based sizing, and fill-price slippage.

Run report and trades are stored in the `frozen-all-filters-dual-price-replay` Actions artifact. The exact result is `frozen_all_filters_dual_price_replay.json`.

No production bot, `main` branch, Telegram, live orders, or paper-trading account is involved.