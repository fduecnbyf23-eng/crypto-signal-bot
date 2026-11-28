# OKX Mark Price dataset adapter v1

This adapter imports the immutable raw responses produced by
`okx-public-data-availability-probe.yml` into a deterministic CSV for research.

## Usage

1. Download the `okx-public-data-probe` artifact from the successful Actions run.
2. Run:

```bash
python -m research.okx_mark_price_dataset_v1 --input /path/to/okx-public-data-probe.zip
```

The importer verifies the frozen UTC window, each page's request symbol/bar,
API envelope, raw response SHA-256, exact 546 timestamp sequence per symbol,
closed-candle confirmation, OHLC validity, and absence of duplicate timestamps.
It writes `mark_price_4h.csv` plus a manifest containing the CSV SHA-256.

The resulting CSV contains exactly 2,730 rows (546 per instrument) only when
all five instruments pass every check. It never fills gaps or uses trade-price
candles in place of mark price.

## Research-engine boundary

The CSV schema is intentionally compatible with the simulator's Candle fields
(symbol, timestamp_ms, open, high, low, close), but its `price_basis` is
explicitly `MARK_PRICE`. A strategy backtest must not silently treat mark
prices as executable trade prices. Keep mark-price liquidation/marking analysis
separate from trade-price fill assumptions until a separately validated trade
OHLC dataset is ingested.

Funding history and historical maintenance-margin tiers remain unavailable
for this old period. The adapter does not invent funding events, margin tiers,
or liquidation outcomes. `require_liquidation_model=True` must continue to
fail closed. No network, API credentials, Telegram, production bot, or order
routing is used.
