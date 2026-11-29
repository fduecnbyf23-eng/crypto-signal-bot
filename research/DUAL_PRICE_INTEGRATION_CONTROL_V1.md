# Dual-price historical integration control v1

This workflow verifies that the two frozen OKX datasets are independently
imported, exactly aligned, and passed into the research portfolio simulator
without substituting one price basis for the other.

## Frozen source artifacts

- Mark Price: workflow run 46187393300, artifact okx-public-data-probe.
- Trade Price: workflow run 46243963188, artifact okx-trade-price-probe.

These are immutable GitHub Actions artifacts with a finite retention period.
The workflow downloads them read-only using the repository Actions permission.
It does not call OKX, use API credentials, or change source artifacts.

## What the integration workflow does

1. Re-runs both deterministic importers against the original raw snapshots.
2. Verifies each CSV against its manifest SHA-256, expected schema, price basis,
   exact five-symbol set, 546 candles per symbol, and the frozen UTC window.
3. Requires exact equality of every (symbol, timestamp_ms) key across Trade
   Price and Mark Price.
4. Runs a no-signal baseline with require_mark_price_data=True; equity must
   remain at the initial 1,000 USDT across all 546 event times.
5. Runs one fixed, deliberately wide-stop/wide-target BTC probe signal on the
   penultimate candle. It is only a plumbing test: entry must use the next
   Trade Price open (with configured slippage), while final unrealized PnL and
   equity must use the Mark Price close.
6. Uploads the validated CSVs, manifests, and JSON control report as an Actions
   artifact.

## Interpretation

The fixed signal is not a strategy, not an optimization, and not a performance
result. It only demonstrates that real historical data reaches the correct
simulator inputs. No strategy signals are generated from indicators here.

Trade-price OHLC aggregates do not guarantee executable fills. Spread, order
book depth, realistic slippage, fees under the actual contract, and intrabar
execution ordering still need separate treatment. Historical funding for this
old window and historical maintenance-margin tiers remain unavailable in the
current verified source set. Exact liquidation simulation remains disabled.

No production Telegram bot, main branch, real order, or live/paper trading
account is involved.