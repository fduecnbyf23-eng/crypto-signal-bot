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

The CSV schema is compatible with the simulator's separate `MarkPriceCandle`
input (symbol, timestamp_ms, open, high, low, close), and its `price_basis` is
explicitly `MARK_PRICE`. Supply it through `simulate_portfolio(...,
mark_candles=...)` alongside the ordinary trade-price `Candle` inputs.
Mark opens/closes are used only for portfolio valuation and collateral. They
never trigger stops/targets or supply execution fills. The trade and mark
symbol/timestamp sets must match exactly or the simulator rejects the run.
Set `SimConfig(require_mark_price_data=True)` to reject any run without this
separate mark dataset. Legacy runs without it remain available for compatibility
but are explicitly reported as `LEGACY_TRADE_PRICE_FALLBACK` and are not
considered dual-price validated.

Funding history and historical maintenance-margin tiers remain unavailable
for this old period. The adapter does not invent funding events, margin tiers,
or liquidation outcomes. `require_liquidation_model=True` must continue to
fail closed. No network, API credentials, Telegram, production bot, or order
routing is used.
