# Chart Pattern Research — frozen first-pass protocol

Status: isolated historical research; no trading integration.
Branch: `chart-pattern-research`
Market: OKX USDT-SWAP perpetuals.
Symbols: BTC, ETH, SOL, BNB, XRP.
Timeframes: 1H and 4H, evaluated separately.

## Objective

Test each registered chart formation independently. Do not combine patterns before independent holdout review. A green Actions run means code completed, not that a strategy is profitable.

## Pattern inventory

1. Double top — bearish reversal (SHORT).
2. Head and shoulders — bearish reversal (SHORT).
3. Ascending wedge — bearish breakdown (SHORT).
4. Double bottom — bullish reversal (LONG).
5. Inverse head and shoulders — bullish reversal (LONG).
6. Descending wedge — bullish breakout (LONG).
7. Triple top — bearish reversal (SHORT).
8. Trend reversal / break of market structure — bearish and bullish versions (SHORT and LONG).
9. Bearish broadening formation — expanding swings, downside confirmation (SHORT).
10. Rounding top — bearish reversal (SHORT).
11. Inverted cup and handle — bearish continuation/reversal (SHORT).
12. Diamond top — bearish reversal (SHORT).
13. Bullish broadening formation — expanding swings, upside confirmation (LONG).

The first-pass detector tests the direction shown above. It does not silently assume that every named pattern is tested in both directions.

## Data sources and alignment

- Trade Price OHLCV: OKX public `GET /api/v5/market/history-candles`.
- Mark Price OHLC: OKX public `GET /api/v5/market/history-mark-price-candles`.
- Funding: OKX public `GET /api/v5/public/funding-rate-history`.
- All data is read-only and requires no API credentials.
- Only completed candles are retained.
- Mark Price and Trade Price candles must have exactly matching timestamps for every symbol/timeframe. Missing, extra, duplicate, malformed, or gapped candles fail the archive audit.
- Funding rates must have usable numeric values and exact settlement timestamps. Missing/misaligned data fails the replay.

## Price and execution model (user-approved)

- Independent price-basis replays: (1) signals, entry, and exits on Trade Price; (2) signals, entry, and exits on Mark Price; (3) Trade Price signals and entry with Mark Price exits. The third is the original hybrid baseline. Funding notional remains based on Mark Price in all modes.

- Pattern detection and breakout confirmation use closed Trade Price OHLCV candles only.
- Signal is confirmed at the Trade Price candle close.
- Entry is the next candle's Trade Price open.
- Stop-loss and take-profit triggers are checked only against Mark Price OHLC.
- The initial stop is the detector's frozen invalidation level; target is fixed at 2R from the Trade Price entry using the entry-to-stop distance.
- Exit valuation is Mark Price: the trigger level on an intrabar touch, Mark Price open on a gap through a trigger, or Mark Price close at the end of a split if the position remains open.
- If Mark Price touches both stop and target in one candle, stop is assumed first.
- This is a candle-resolution approximation. It does not claim tick-by-tick execution or prove that a live market order would fill exactly at Mark Price.
- Taker fee assumption: 0.05% per side.
- Baseline adverse slippage: 0.02% per side. Stress scenario: 0.10% per side.
- Historical funding eligibility is evaluated at the exact OKX settlement timestamp while the simulated position is already open. Because OKX may timestamp settlement at `HH:00:01`, the timestamp is mapped to the Mark Price candle interval containing it; that candle's open is used as the notional proxy. For settlements strictly inside an intrabar exit candle, the event is charged conservatively unless the exit is a gap at the candle open; a settlement exactly at the exit candle's right boundary is excluded because the simulated position has closed. OHLC cannot reveal the exact order of events within a candle. Missing containing Mark Price intervals still fail the replay.
- No leverage-based liquidation model is included. Results are per-unit price-return/R research, not a live execution promise.

## Anti-lookahead rules

- Use only closed Trade Price OHLCV bars.
- Swing pivots require 3 bars on both sides. A pivot at bar i becomes available only after bar i+3 has closed.
- Pattern geometry may use only pivots confirmed by the decision timestamp.
- Breakout is valid only on a candle close beyond the frozen neckline/boundary plus the volatility buffer.
- Entry is next candle open, never the breakout close.
- Pattern expiry and invalidation are frozen at signal time; no retroactive redrawing.
- A completed formation emits at most one breakout signal, keyed by its selected pivot set; later closes beyond the same boundary are not duplicate signals.
- One position at a time per symbol/timeframe/pattern/direction in each independent replay. Colliding signals are counted and skipped.
- If stop and target are both touched in one Mark Price candle, stop first. A gap through stop exits at Mark Price open.

## Initial fixed detector parameters (not optimized on holdout)

- Pivot confirmation: 3 bars left + 3 bars right.
- Minimum separation between major pivots: 5 bars.
- Maximum formation span: 120 bars on 1H, 90 bars on 4H.
- Relative pivot/neckline tolerance: 0.50 ATR(14), computed using data available at the time.
- Breakout buffer: 0.10 ATR(14).
- Maximum wait for breakout after a complete formation: 30 bars.
- Stop: beyond formation invalidation extreme plus 0.10 ATR(14).
- Target: fixed 2R.
- Same-bar ambiguity: stop first.

## Validation and reporting

- Each pattern/direction is replayed independently for every symbol and timeframe.
- Chronological split: 60% train, 20% validation, 20% holdout. Detector rules and parameters are fixed before the holdout is evaluated.
- Report trade count, wins/losses, win rate, net R after fees/slippage/funding, expectancy, profit factor, max drawdown, average hold, skipped collisions, and exit reasons.
- Baseline and stress-slippage scenarios are reported separately.
- A group needs at least 30 closed trades before it can be ranked. Smaller groups are labelled inconclusive.
- The current 85-day funding-limited window is an exploratory screen, not proof of durable edge. Its holdout segment is short; low-count results must remain inconclusive.
- No parameter optimization or winner selection is performed on holdout. Any later sensitivity test must be predeclared.
- Ensemble construction is prohibited until independent holdout and stability checks pass; any ensemble then needs a fresh forward paper test.
- If no pattern passes, report no demonstrated edge.

## Ambiguities / limitations

- "Trend reversal" is operationalized as a confirmed break of the last opposing swing structure after a prior directional swing sequence.
- Broadening formations are defined by expanding swing highs/lows and close-confirmed breakout in the stated direction.
- Inverted cup-and-handle is defined as a rounded top with comparable lower rims, a weak upward handle, and a downside support break; an ordinary U-shaped cup is not accepted. Cup/handle and diamond formations remain subjective in discretionary chart reading; these detectors use explicit pivot/geometry constraints and may be inconclusive.
- Candle OHLC cannot reveal the exact order of intrabar events; the stop-first rule is deliberately conservative.
- No leverage/liquidation model, order-book queue, partial fills, or tick-level fill simulation is claimed.

## Safety boundary

Research only. Do not edit production `bot.py`, production workflows, Telegram secrets/state, or live-trading configuration. No order endpoints, API credentials, Telegram messages, real trades, or paper account changes.
