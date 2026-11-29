# Five chart-pattern strategies — virtual paper report

Updated (UTC): 2026-11-29T19:30:58.555387+00:00

**Mode:** virtual only — no real orders, no account API, no API credentials.
**Starting balance:** 1000.00 USDT per strategy and cost scenario.
**Virtual position notional:** 10.00 USDT.
**Costs:** fee 0.050% per side; baseline slippage 0.020% per side; stress slippage 0.100% per side.

**Forward execution:** signal on a completed 1H/4H candle; entry at the first public ticker quote observed after the signal; stop/target checked on subsequent closed 1-minute candles. This avoids backdated fills but differs from the historical next-timeframe-candle-open replay.

## Strategy results

### Rounding top — Mark Price 1H

- Pattern: rounding_top | 1H | mark price | SHORT
- Historical holdout reference: 61 trades; +15.77R baseline / +12.79R stress.
- Historical caution: Holdout totals are pooled across five symbols; every individual symbol group was below the 30-trade ranking threshold. Several candidates also had negative training results.

**Baseline costs**
- Closed trades: 0 | Wins: 0 | Losses: 0 | Win rate: —%
- Profit factor: —
- Realized PnL: +0.0000 USDT | Open-position PnL estimate: +0.0000 USDT
- Maximum realized drawdown: 0.0000 USDT
- Open positions: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

**Stress costs**
- Closed trades: 0 | Wins: 0 | Losses: 0 | Win rate: —%
- Profit factor: —
- Realized PnL: +0.0000 USDT | Open-position PnL estimate: +0.0000 USDT
- Maximum realized drawdown: 0.0000 USDT
- Open positions: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

### Ascending wedge — Mark Price 1H

- Pattern: ascending_wedge | 1H | mark price | SHORT
- Historical holdout reference: 71 trades; +13.60R baseline / +7.41R stress.
- Historical caution: Holdout totals are pooled across five symbols; every individual symbol group was below the 30-trade ranking threshold. Several candidates also had negative training results.

**Baseline costs**
- Closed trades: 0 | Wins: 0 | Losses: 0 | Win rate: —%
- Profit factor: —
- Realized PnL: +0.0000 USDT | Open-position PnL estimate: +0.0000 USDT
- Maximum realized drawdown: 0.0000 USDT
- Open positions: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

**Stress costs**
- Closed trades: 0 | Wins: 0 | Losses: 0 | Win rate: —%
- Profit factor: —
- Realized PnL: +0.0000 USDT | Open-position PnL estimate: +0.0000 USDT
- Maximum realized drawdown: 0.0000 USDT
- Open positions: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

### Inverted cup-and-handle — Mark Price 1H

- Pattern: inverted_cup_and_handle | 1H | mark price | SHORT
- Historical holdout reference: 51 trades; +12.51R baseline / +10.02R stress.
- Historical caution: Holdout totals are pooled across five symbols; every individual symbol group was below the 30-trade ranking threshold. Several candidates also had negative training results.

**Baseline costs**
- Closed trades: 0 | Wins: 0 | Losses: 0 | Win rate: —%
- Profit factor: —
- Realized PnL: +0.0000 USDT | Open-position PnL estimate: +0.0000 USDT
- Maximum realized drawdown: 0.0000 USDT
- Open positions: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

**Stress costs**
- Closed trades: 0 | Wins: 0 | Losses: 0 | Win rate: —%
- Profit factor: —
- Realized PnL: +0.0000 USDT | Open-position PnL estimate: +0.0000 USDT
- Maximum realized drawdown: 0.0000 USDT
- Open positions: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

### Double top — Mark Price 1H

- Pattern: double_top | 1H | mark price | SHORT
- Historical holdout reference: 109 trades; +11.49R baseline / +2.43R stress.
- Historical caution: Holdout totals are pooled across five symbols; every individual symbol group was below the 30-trade ranking threshold. Several candidates also had negative training results.

**Baseline costs**
- Closed trades: 0 | Wins: 0 | Losses: 0 | Win rate: —%
- Profit factor: —
- Realized PnL: +0.0000 USDT | Open-position PnL estimate: +0.0000 USDT
- Maximum realized drawdown: 0.0000 USDT
- Open positions: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

**Stress costs**
- Closed trades: 0 | Wins: 0 | Losses: 0 | Win rate: —%
- Profit factor: —
- Realized PnL: +0.0000 USDT | Open-position PnL estimate: +0.0000 USDT
- Maximum realized drawdown: 0.0000 USDT
- Open positions: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

### Double bottom — Trade Price 4H

- Pattern: double_bottom | 4H | trade price | LONG
- Historical holdout reference: 25 trades; +3.56R baseline / +2.51R stress.
- Historical caution: Holdout totals are pooled across five symbols; every individual symbol group was below the 30-trade ranking threshold. Several candidates also had negative training results.

**Baseline costs**
- Closed trades: 0 | Wins: 0 | Losses: 0 | Win rate: —%
- Profit factor: —
- Realized PnL: +0.0000 USDT | Open-position PnL estimate: +0.0000 USDT
- Maximum realized drawdown: 0.0000 USDT
- Open positions: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

**Stress costs**
- Closed trades: 0 | Wins: 0 | Losses: 0 | Win rate: —%
- Profit factor: —
- Realized PnL: +0.0000 USDT | Open-position PnL estimate: +0.0000 USDT
- Maximum realized drawdown: 0.0000 USDT
- Open positions: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

## Interpretation

The historical candidate results are pooled across five symbols. Every individual symbol group was below the 30-trade ranking threshold, and several candidates had negative training results. The historical holdout figures are a selection reference, not proof of a durable edge. Forward virtual results must be evaluated independently before any further decision.

All five strategies have separate virtual accounts. Baseline and stress cost scenarios are also separate accounts; their balances must not be added together.
