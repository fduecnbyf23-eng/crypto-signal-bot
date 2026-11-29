# OKX Trade Price dataset adapter v1

This adapter imports the immutable raw responses produced by
`okx-trade-price-data-probe.yml` into a deterministic CSV for research.

## Usage

1. Download the `okx-trade-price-probe` artifact from the successful Actions run.
2. Run:

```bash
python -m research.okx_trade_price_dataset_v1 --input /path/to/okx-trade-price-probe.zip
```

The importer verifies the frozen UTC window, endpoint, instrument and bar on
every page, API envelope, raw response SHA-256, page record counts, exact 546
timestamp sequence per symbol, closed-candle confirmation, OHLC validity,
volume fields, and absence of duplicate timestamps.

It writes `trade_price_4h.csv` plus a manifest containing the CSV SHA-256.
The resulting CSV contains exactly 2,730 rows (546 per instrument) only when
all five instruments pass every check. It never fills gaps or uses mark-price
candles in place of trade-price candles.

## Research-engine boundary

The CSV has `price_basis=TRADE_PRICE` and retains OKX volume fields. These
are historical aggregated trade-price OHLCV candles, not a record of every
individual trade or a guarantee that a hypothetical order could execute at
the candle's OHLC price. Map these rows to the simulator's `Candle` inputs;
they alone drive next-open entry prices, stop/target triggers, gap-stop fills,
slippage, fees, and realized trade PnL.

A realistic fill model still needs explicit assumptions for next-event timing,
bid/ask spread, order-book depth, slippage, fees, gap-through stops, and
ambiguous intrabar stop/target ordering. Mark Price remains a separate dataset
for mark-based risk analysis and any future liquidation model.

Funding history and historical maintenance-margin tiers remain separate
unresolved datasets. The importer does not invent funding events, margin
tiers, execution fills, or liquidation outcomes. No network, API credentials,
Telegram, production bot, or order routing is used.
