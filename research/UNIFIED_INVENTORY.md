# Unified Paper Simulator — source inventory (phase 1)

Status: source inventory and machine-readable manifest completed; shared PAPER accounting core implemented and its first regression suite passes. Strategy adapters and unified runner are not yet complete.
Target branch: `unified-paper-simulator`.
Safety: paper-only. No exchange order endpoints, API keys, or live execution are to be added.

## Branches discovered
- ai-adaptive-strategy-research
- ai-trend-pullback-research
- chart-pattern-final-validation
- chart-pattern-paper-integration
- chart-pattern-paper-v2
- chart-pattern-quality-filter
- chart-pattern-research
- cross-exchange-ema-macd-validation
- crypto-trading-room-ai
- ema-macd-paper-preparation
- fix/utbot-ema200-filters-single-trade
- fix/utbot-telegram-alert-timing
- frozen-short-candidate-validation
- independent-all-filters-holdout
- indicator-futures-v2-paper
- indicator-research-preparation
- live-trading
- main
- merge-paper-updates-to-main
- okx-market-data-feed-test
- okx-microstructure-shadow
- okx-spot-futures-data-audit
- paper-accounting-settlement-notifications
- paper-simulator-strategy-registry
- paper-trading-simulation
- professional-strategies-paper
- reliable-backtest-engine
- replace-active-strategies
- replace-ema-macd-with-utbot-ema200
- six-strategy-comparison
- unified-paper-simulator
- utbot-ema200-paper

## Distinct source families identified so far

### Existing forward paper simulators
- EMA/MACD short paper simulator: `research/ema_macd_paper_simulator.py`
- Recovered 4H paper simulator: `research/recovered_4h_paper_simulator.py`
- RSI70 short 1H paper simulator: `research/rsi70_short_1h_paper_simulator.py`
- Frozen chart-pattern research candidates: `chart-pattern-research/research/chart_pattern_paper_simulator.py` (distinct research project; not the active Telegram bot strategy)
- Trading Room AI: `research/trading_room_ai.py`
- Professional strategy paper simulator: `research/professional_strategies_paper_simulator.py`

### Professional strategy family
- Donchian Ensemble
- Turtle Style
- Holy Grail
- 5 OKX USDT-SWAP instruments × 1H and 4H; 30 isolated virtual accounts in the existing professional simulator.

### Six-strategy historical comparison
- TURTLE_DONCHIAN
- VCP_BREAKOUT
- QUANT_CROSS_MOMENTUM
- REGIME_ADAPTIVE
- TIME_SERIES_MOMENTUM
- TREND_PULLBACK
Source: `research/six_strategy_comparison.py`. This is a historical comparison engine, not yet a forward paper runner.

### Indicator and filter research variants
- EMA + RSI + Volume
- Bollinger + MACD
- Derivatives filters: open interest, taker flow, top-trader position ratio, top-trader account ratio, all-trader account ratio, and combined variants
- MFI / OBV research
- EMA20 Pullback + ADX25 4H
- MFI50 + EMA200 4H
- EMA / MACD / RSI / VWAP research candidates and independent validation scripts
- Frozen-indicator and all-filter research/backtests

### Chart-pattern candidates
- Rounding top (1H, SHORT)
- Ascending wedge (1H, SHORT)
- Inverted cup (1H, SHORT)
- Double top (1H, SHORT)
- Double bottom (4H, LONG)
The research detector, quality/holdout validation, and forward paper monitor are separate source components and must not be collapsed into one strategy without preserving their behavior.

### Registry and candidate statuses
- Existing paper registry includes active/provisional entries and an entry with missing rules.
- Candidate research registry includes REJECTED and INCONCLUSIVE candidates.
- All candidates are included in the unified test inventory as requested, but their original status and exact parameters must remain visible. Missing rules must be recovered from source before execution; never invent rules.
- Historical-only strategies must be explicitly labeled as historical until an exact forward execution model is found.

## Migration rules
1. Preserve original source files and parameters; do not silently tune or rewrite strategy rules.
2. Keep each distinct strategy/version separate, including variants that share indicators.
3. Give each independently testable strategy/account its own state, history, and report namespace.
4. Preserve old state/history/report files; do not reset or overwrite them during migration.
5. Keep research-only, rejected, inconclusive, provisional, and missing-rules statuses as metadata. They are not silently promoted to proven strategies.
6. No live trading. No order placement endpoints or exchange credentials.
7. Do not disable old workflows or delete old branches until migration, regression tests, controlled paper run, and state/history reconciliation all pass.

## Remaining audit work
- Compare each branch's tree and file blobs to identify the latest authoritative version of every source.
- Read every unique simulator, strategy specification, registry, test, workflow, and state/history schema.
- Resolve the two slash-named fix branches and verify their exact differences.
- Build a complete machine-readable manifest with strategy IDs, source branch/path, version, exact parameters, market/timeframe, status, account model, and state/report paths.
- Only then wire the strategies into the unified runner and test them.


## Explicit exclusions by user decision (2026-12-01)
The following entries are excluded from the unified simulator because their original rules could not be fully recovered/verified. Do not implement them or create substitute rules:
- `EMA200_ADX_4H` — direction, ADX parameters, entry/exit and risk rules are missing.
- `XRP_SHORT_4H` — stop-loss anchor remains provisional/unverified.
- `SOL_SHORT_4H` — stop-loss anchor remains provisional/unverified.
- `BNB_LONG_4H` — stop-loss anchor remains provisional/unverified.
- `RSI70_BTC_SHORT_1H` — stop-loss anchor remains provisional/unverified.
- `RSI70_BNB_SHORT_1H` — stop-loss anchor remains provisional/unverified.
- `RSI70_XRP_SHORT_1H` — stop-loss anchor remains provisional/unverified.

Scope: remove these configurations from the new unified simulator's inclusion/registry. Preserve source files and old states only until migration parity and history reconciliation are complete; then remove duplicate legacy simulator runners and their dedicated workflows from `unified-paper-simulator`. Keep original research branches and `main` unchanged. Other strategies remain subject to the full source audit and are included only when their executable rules are recoverable.


## Unified simulator implementation progress (2026-12-03)
- Added `research/unified_strategy_manifest.json` with source refs, exact known parameters, account configurations, and preserved historical statuses.
- Added `research/unified_paper_simulator/core.py`: isolated account ledger, adverse entry/exit fills, fees, funding cashflows, stop-first candle settlement, gap-stop handling, mark-to-market Equity, and per-account metrics.
- Added 9 shared-core unit tests and 3 EMA/MACD adapter tests; latest adapter run `47038891930` completed successfully (`Ran 12 tests ... OK`).
- Added `.github/workflows/unified-paper-simulator-tests.yml` scoped to the target branch and core/test paths.
- Exact `EMA_MACD_SHORT_4H_BTC_ETH` signal adapter implemented and tested against its recovered source rules.
- Signal adapters implemented for `DONCHIAN_ENSEMBLE`, `TURTLE_STYLE`, and `HOLY_GRAIL`, including their distinct filters, ATR stop distances, channel exits and 2R target behavior.
- Latest GitHub Actions run `47039231061`: all 17 core/adapter tests passed.
- No old simulator or workflow has been deleted. Remaining strategy adapters and the live-data orchestration runner are still pending.
- The seven user-excluded configurations remain excluded from the new manifest.


## Active Telegram bot strategies — explicitly outside this simulator (2026-12-03)
- `CHART_PATTERN_V2` — active strategy in `main`; do not migrate.
- `INDICATOR_FUTURES_V2` — active strategy in `main`; do not migrate.
- `UTBOT_EMA200` — active strategy in `main`; do not migrate.
These three production strategies remain in the Telegram bot only. Their source files, workflows, settings, histories, and `main` branch must not be changed as part of unified research simulator work.

## Current migration boundary
- Forward adapter implemented: `EMA_MACD_SHORT_4H_BTC_ETH`.
- Signal adapters implemented and unit-tested: `DONCHIAN_ENSEMBLE`, `TURTLE_STYLE`, `HOLY_GRAIL`; 30 isolated account configurations still need unified orchestration and state/report parity.
- Frozen chart-pattern research candidates: source recovered, adapter pending because the original forward monitor uses a separate mark/trade-price plus 1-minute trigger execution model.
- Six-strategy comparison and AI adaptive candidate registry: rules/statuses inventoried; still historical/research-only pending source-complete replay or forward adapters.
- No legacy simulator runner or workflow has been removed. No old state/history has been overwritten.


## Chart-pattern research adapter progress (2026-12-03)
- Ported the causal detector verbatim from `chart-pattern-research/research/chart_pattern_detectors.py` to `research/unified_paper_simulator/chart_pattern_detector.py`.
- Added the five frozen research candidate configurations and causal signal mapping in `research/unified_paper_simulator/chart_patterns.py`.
- Added five unit tests covering frozen configurations, empty-history behavior, signal mapping, timeframe separation, and chronological input validation.
- Signal generation only: execution is intentionally disabled. The source monitor uses first public ticker quote after signal, 1-minute stop/target triggers, mark-price feeds for four candidates, trade-price feed for double-bottom, funding accrual, and separate baseline/stress slippage. The generic shared candle settlement would alter those rules, so a faithful execution adapter is still required before these candidates can run paper accounts.
