# Six Strategy Families — Frozen Historical Comparison

Status: FROZEN BEFORE RESULTS. Research only; no order endpoints, secrets, Telegram, production bot changes, or live/paper execution.

## Objective
Compare six distinct strategy families on identical OKX USDT-SWAP data and execution assumptions. The comparison is exploratory, not a promise of profitability. No parameter grid or post-result tuning is permitted in this phase.

## Data universe
- Instruments: BTC-USDT-SWAP, ETH-USDT-SWAP, SOL-USDT-SWAP, BNB-USDT-SWAP, XRP-USDT-SWAP.
- Timeframes: 1H and 4H.
- Period: 365 days ending at the download cutoff.
- Only confirmed closed candles.
- Spot is excluded; all results refer strictly to USDT perpetual swaps.
- Development segment: first 70% of the common UTC interval.
- Untouched chronological holdout: final 30%. Holdout starts flat, while indicator warm-up may use preceding candles. No strategy changes after viewing holdout results.

## Common execution and account model
- Each strategy family has one independent virtual account per segment, starting at 1,000 USDT.
- Fixed position notional: 10 USDT per entry; no leverage or compounding.
- Maximum 15 new entries per UTC day per strategy family across all five symbols and both timeframes.
- One open position per symbol/timeframe per strategy family.
- Signal is evaluated after candle close; entry is at the next candle open.
- Taker fee assumption: 0.05% per side. Adverse slippage: 0.02% per side.
- Apply actual historical OKX funding rates at settlement timestamps while a position is open, using fixed entry notional for each settlement cashflow. If funding coverage is insufficient or contains an unexplained gap during an open position, mark the affected result invalid; do not silently substitute zero.
- If stop and target are both touched in one candle, stop is assumed first.
- Stop gaps are filled at the worse of the stop and candle open, before adverse slippage. Target gaps are conservatively filled at target, before adverse slippage.
- Remaining open positions at segment end are marked to close separately and excluded from closed-trade win rate and PF.
- Report gross and net PnL, net R, expectancy, PF, max drawdown, trade count, per-symbol/timeframe/direction breakdown, monthly breakdown, and costs/funding.

## Frozen strategy rules
All periods below are bars on the selected timeframe. Indicators use only data available at the signal candle close.

### 1. Turtle / Donchian breakout
- LONG when close breaks above the prior 20-bar high; SHORT when close breaks below the prior 20-bar low.
- Entry next bar open.
- Initial protective stop: 2 × ATR(20) from actual entry.
- Exit on opposite 10-bar Donchian channel close, executed next bar open, or protective stop.
- This is a mechanical 20/10 Turtle-style adaptation, not a claim to reproduce the original portfolio sizing or all original rules.

### 2. VCP / Minervini-style contraction breakout
- LONG only.
- Trend gate: close > EMA(50) > EMA(200).
- The 15 bars before the signal candle are split into three consecutive 5-bar blocks. Each block's high-low range and mean quote volume must contract versus the immediately preceding block; the final block range must be <=65% of the first block range and final mean quote volume <=80% of the first block mean.
- Breakout: signal close > prior 20-bar high and current quote volume >=1.5 × mean quote volume of the prior 20 bars.
- Entry next bar open; stop 1.5 × ATR(20); target 2R.
- This is a transparent mechanical approximation, not the complete discretionary Minervini method.

### 3. Quantitative cross-sectional momentum model
- For each timeframe and candle close, rank the five instruments by 20-bar return; separately require 60-bar return to have the same sign.
- LONG the top two instruments when both returns are positive; SHORT the bottom two when both are negative.
- Re-evaluate ranks each candle. Exit next open if an open instrument falls outside the selected top/bottom two or its 20-bar return changes sign.
- Protective stop: 2.5 × ATR(20). No profit target.
- Rank ties are broken by instrument ticker in ascending lexical order.
- This is a small cross-sectional model, not machine learning and not a claim of institutional quant replication.

### 4. Market-regime adaptive system
- Trend regime: ADX(14) >=25 and EMA(50)>EMA(200) for LONG, or EMA(50)<EMA(200) for SHORT. Entry on a 20-bar Donchian breakout in the matching direction.
- Range regime: ADX(14) <=18. LONG when RSI(2) <=10; SHORT when RSI(2) >=90.
- No new entry when ADX is between 18 and 25 or when the trend and range definitions do not agree.
- Entry next open; stop 1.5 × ATR(20); target 2R. Trend regime exits additionally on close through the opposite 10-bar channel, next open.
- This is a rule-based regime switch, not a macroeconomic forecasting model.

### 5. Time-series momentum
- LONG when 50-bar close-to-close return >0 and close > EMA(100).
- SHORT when 50-bar return <0 and close < EMA(100).
- Entry next open; stop 2.5 × ATR(20).
- Exit next open after 20-bar return changes sign or close crosses EMA(20) against the position.

### 6. Trend pullback
- LONG trend: close > EMA(20) > EMA(50) > EMA(200), ADX(14)>=20; signal candle low touches EMA(20), closes above EMA(20), and closes above prior candle high.
- SHORT is mirrored: close < EMA(20) < EMA(50) < EMA(200), ADX>=20; high touches EMA(20), close below EMA(20), and close below prior candle low.
- Entry next open; stop 1.5 × ATR(20); target 2R.

## Evidence gates (preliminary, not automatic promotion)
A strategy family is only a candidate for further discussion if:
- At least 100 closed holdout trades in the relevant aggregate; report if this threshold is not reached.
- Net expectancy >0 after fees, slippage, and funding.
- Profit factor >1.10.
- Drawdown is disclosed and not extreme.
- Performance is not concentrated in a single instrument, timeframe, direction, or brief month.
A low sample is INCONCLUSIVE, not a pass. A holdout failure is REJECTED for this frozen specification. No retuning on the holdout.

## Outputs
- Raw per-trade CSV.
- Summary JSON and human-readable Markdown.
- Data manifest, funding coverage audit, and frozen strategy specification.
- Report each strategy's account balance and PnL separately for development and holdout. Include a Russian balance line of the form: ИТОГ: 1 020 USDT (одна тысяча двадцать долларов).

## Safety and scope
- This workflow only downloads public market data and runs offline simulations.
- No live or paper orders are placed.
- No changes to bot.py, production workflows, Telegram secrets, or the main branch.
- Any future paper-trading activation requires a separate explicit user decision.
