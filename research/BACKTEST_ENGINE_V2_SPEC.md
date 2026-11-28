# Reliable Backtest Engine v2 — frozen engineering specification

Status: implementation baseline with independent hand-calculated ledger fixtures and initial portfolio risk controls; NOT approved for strategy research or trading yet.
Branch: `reliable-backtest-engine`
Base: current `main` snapshot at `c81eb7efef3b693c65d2bea651a1198e321bd24d`.

## Safety boundary
- Research-only code. No exchange order endpoints, API keys, Telegram messages, or production workflow imports.
- Never edit `main` from this work. Do not merge without explicit user approval.
- Existing six-family and independent-regime results remain rejected; this project does not revive them.
- No paper trading until the engine passes all acceptance gates and a separate strategy passes fresh validation.

## Required engine properties
1. Strict chronological event processing; signal from a fully closed candle, fill no earlier than the next executable event.
2. No look-ahead: every indicator and universe membership value must be available at decision time.
3. Explicit execution model: next-open entries, adverse entry/exit slippage, taker/maker fees, gap-through-stop handling, deterministic same-bar stop/target ambiguity policy.
4. Funding charged only when the position is actually open at the exchange settlement event. Settlement timestamps and rates must be instrument-specific. If entry/exit and settlement share an unresolved timestamp, report the event as ambiguous rather than silently charging or omitting it.
5. Portfolio accounting: realized cash, unrealized PnL, fees, funding, gross/net exposure, and equity at every mark.
6. Drawdown from marked-to-market equity, not closed-trade equity alone.
7. Risk sizing from stop distance and an explicit equity-risk budget; notional caps and leverage/margin constraints are separate.
8. Portfolio constraints: daily entry cap, simultaneous position cap, per-symbol, correlated-group gross exposure, and total planned stop-risk caps.
9. End-of-test open positions must be marked and reported, not silently discarded.
10. Deterministic outputs, versioned data manifests, checksums, and reproducible configuration.

## Required validation gates
- Unit tests for fills, gaps, fees, funding timing, PnL, equity, drawdown, risk sizing, daily limits, and event ordering.
- Synthetic path tests for same-candle stop/target, gap-through-stop, settlement boundary, missing candles, duplicate timestamps, and end-of-window positions. When an expected candle interval is configured, missing intervals fail closed by default; permissive recording must be explicitly selected.
- Invariants: no negative quantity; no position without a valid stop/risk; no future data; no duplicate event processing; cash + marked positions reconciles to equity.
- Independent hand-calculated ledger fixtures cover long and short round trips, gap stops, settlement mark-price funding, and open end-of-window positions.
- Walk-forward evaluation across multiple chronological folds; purge/embargo where labels or holding periods overlap.
- PBO/CSCV only after a complete, honest ledger of all candidate configurations exists. PBO does not repair bad data or a flawed simulator.
- Stress costs and parameter perturbations; report confidence intervals and concentration by asset, direction, month, and regime.

## Current limitations requiring later acceptance gates
- Funding events inside an exit candle are conservatively flagged and excluded because OHLC cannot prove intrabar event ordering. This can understate funding; it avoids falsely claiming exact accounting.
- The simulator now reserves generic initial margin per open position and reports reserved margin, free cash, and available collateral. New entries are limited by marked portfolio equity minus reserved initial margin; unrealized losses reduce available collateral. This is a simplified research accounting model, not an exchange-certified margin engine. Maintenance margin, liquidation price/fees, insurance fund, auto-deleveraging, tiered leverage brackets, isolated/cross-margin differences, collateral haircuts, and exchange-specific available-balance rules are not implemented. Point-in-time data audit is also not certified. Initial total planned stop-risk, leverage, and optional correlated-group gross-exposure defaults are research-only and are not user-approved live-trading rules.
- Funding events without an exact settlement mark price are flagged and excluded.

## Known issues in the previous simulator
- Funding was summed using a candle-end exit timestamp even when stop/target could occur earlier inside the candle. That can incorrectly include a settlement after the actual exit.
- Drawdown used closed-trade equity and omitted intratrade unrealized losses.
- Fixed 10 USDT notional does not normalize risk across different stop distances.
- The six-family comparison had a limited one-year main window and a small set of highly correlated crypto instruments.
- The independent regime replay reused the same simulator; it was independent in market dates, not in implementation.
- Existing tests cover only a small subset of the simulation lifecycle.

- Candle timestamps in the simulator represent candle-open timestamps. Funding strictly between the previous and current candle opens is known to precede any stop/target event inside the current candle and is charged if the position was open; exact open-time collisions remain ambiguous and excluded. For the final observed candle, funding inside its interval is charged only when the expected interval is configured and the position survives that candle; exact end-boundary events are ambiguous. Without a configured interval, unprocessed final-candle funding is flagged rather than guessed.

- At each shared timestamp, all available instrument opens are marked before processing entries, so collateral checks do not depend on symbol iteration order. `available_cash_usdt` is cash less reserved initial margin; `available_collateral_usdt` additionally includes marked unrealized PnL.

## Current prototype controls (research defaults only)
- `max_total_risk_fraction=0.03` caps aggregate planned entry-to-stop risk across open positions; this is pre-cost and does not guarantee a maximum realized loss through gaps.
- Optional `symbol_groups` plus `max_group_gross_notional_usdt` can cap gross exposure for a declared correlated group.
- `max_gross_notional_usdt=300` remains a prototype default, not an approved trading allocation.
- `max_leverage` (default 1.0, research-only) sets a generic initial-margin reservation of position notional divided by leverage. Margin remains part of equity but is removed from available collateral while the position is open. The model does not simulate borrowing cash flows or exchange liquidation and must not be interpreted as a complete derivatives account model.
- Unmatched signal timestamps are reported as rejected instead of being silently ignored.
- Determinism is covered by repeated-run tests; missing expected candle intervals fail closed by default when an interval is configured.

## Acceptance order
A. Pure accounting primitives and deterministic unit tests.
B. Event-driven portfolio simulator with marked equity.
C. Independent ledger reconciliation and adversarial synthetic tests.
D. Data-quality and point-in-time audit.
E. Walk-forward / multiple-testing analysis.
F. Only then propose a new frozen strategy hypothesis.

Passing code tests is not evidence that a trading strategy is profitable. No profitability claim or paper-trading authorization follows from this specification.
