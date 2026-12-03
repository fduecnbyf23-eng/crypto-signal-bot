# Unified Paper Simulator — source inventory (phase 1)

Status: source inventory, shared PAPER accounting core, multiple source-faithful family runners and regression tests are implemented. A single master orchestrator, combined Russian report, and controlled live public-data runs remain pending.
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
- Unrecoverable or unverified configurations are not included in the unified simulator registry.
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


## Unified simulator implementation progress (2026-12-03)
- Added `research/unified_strategy_manifest.json` with source refs, exact known parameters, account configurations, and preserved historical statuses.
- Added `research/unified_paper_simulator/core.py`: isolated account ledger, adverse entry/exit fills, fees, funding cashflows, stop-first candle settlement, gap-stop handling, mark-to-market Equity, and per-account metrics.
- Added 9 shared-core unit tests and 3 EMA/MACD adapter tests; latest adapter run `47038891930` completed successfully (`Ran 12 tests ... OK`).
- Added `.github/workflows/unified-paper-simulator-tests.yml` scoped to the target branch and core/test paths.
- Exact `EMA_MACD_SHORT_4H_BTC_ETH` signal adapter implemented and tested against its recovered source rules.
- Signal adapters implemented for `DONCHIAN_ENSEMBLE`, `TURTLE_STYLE`, and `HOLY_GRAIL`, including their distinct filters, ATR stop distances, channel exits and 2R target behavior.
- Latest GitHub Actions run `47039231061`: all 17 core/adapter tests passed.
- No old simulator or workflow has been deleted. Remaining strategy adapters and the live-data orchestration runner are still pending.


## Active Telegram bot strategies — explicitly outside this simulator (2026-12-03)
- `CHART_PATTERN_V2` — active strategy in `main`; do not migrate.
- `INDICATOR_FUTURES_V2` — active strategy in `main`; do not migrate.
- `UTBOT_EMA200` — active strategy in `main`; do not migrate.
These three production strategies remain in the Telegram bot only. Their source files, workflows, settings, histories, and `main` branch must not be changed as part of unified research simulator work.

## Current migration boundary
- Forward adapter implemented: `EMA_MACD_SHORT_4H_BTC_ETH`.
- Signal adapters implemented and unit-tested: `DONCHIAN_ENSEMBLE`, `TURTLE_STYLE`, `HOLY_GRAIL`; 30 isolated account configurations still need unified orchestration and state/report parity.
- Five frozen chart-pattern research candidates: causal signal detector and forward execution adapter implemented and unit-tested; outer market-data orchestration remains pending.
- Six-strategy comparison and AI adaptive candidate registry: rules/statuses inventoried; still historical/research-only pending source-complete replay or forward adapters.
- No legacy simulator runner or workflow has been removed. No old state/history has been overwritten.


## Chart-pattern research adapter progress (2026-12-03)
- Ported the causal detector verbatim from `chart-pattern-research/research/chart_pattern_detectors.py` to `research/unified_paper_simulator/chart_pattern_detector.py`.
- Added the five frozen research candidate configurations and causal signal mapping in `research/unified_paper_simulator/chart_patterns.py`.
- Added five unit tests covering frozen configurations, empty-history behavior, signal mapping, timeframe separation, and chronological input validation.
- Signal generation only: execution is intentionally disabled. The source monitor uses first public ticker quote after signal, 1-minute stop/target triggers, mark-price feeds for four candidates, trade-price feed for double-bottom, funding accrual, and separate baseline/stress slippage. The generic shared candle settlement would alter those rules, so a faithful execution adapter is still required before these candidates can run paper accounts.


## User rule for unrecoverable strategies (confirmed 2026-12-03)
- A strategy whose original entry, exit, stop/target, timeframe, or execution rules cannot be recovered is removed entirely from the unified simulator registry and test scope.
- Do not retain unrecoverable candidates as disabled, provisional, placeholder, or pending strategies.
- The three active Telegram bot strategies remain outside the unified research simulator and are not changed.

## Chart-pattern forward execution adapter (2026-12-03)
- Added `research/unified_paper_simulator/chart_pattern_execution.py`, reproducing first post-signal ticker entry, adverse fills, 1-minute stop/target handling, gap behavior, stop-first both-touched handling, funding accrual, isolated baseline/stress accounts, and floating PnL/equity.
- Added six execution tests; full suite now reports 28 passing tests.
- The five candidates' signal and execution logic are now recoverable. The unified outer data-fetch/orchestration layer is still pending and must supply correctly aligned public market data.


## Six-family comparison source recovery (2026-12-03)
- Copied `research/six_strategy_comparison.py` verbatim to `research/unified_paper_simulator/six_strategy_source.py`.
- This preserves all six strategy families and their exact historical execution semantics, including indicator formulas, entry at next candle open, ATR stops/targets, channel/momentum/cross-sectional exits, gap-aware stop handling, stop-first ambiguous candles, fees, slippage, funding, and source daily entry cap.
- Added six signal tests plus an exit-family test. These are not yet wired to live public-data orchestration or the unified account/report runner.


## AI indicator research audit (2026-12-03)
- Audited `INDICATOR_RESEARCH_SPEC.md`, `indicator_features.py`, and `backtest_frozen_indicators.py`.
- Ten frozen indicator families have complete signal and historical execution definitions: EMA20 bounce, RSI extreme reversal, RSI divergence, VPVR value-area bounce, Bollinger squeeze breakout, MACD cross, UTC VWAP bounce, EMA+MACD, RSI+volume, VWAP+EMA.
- The source execution model is next-candle-open entry, 1.5 ATR initial stop, base 2R target with stop-first ambiguity, plus a separately reported RSI-extreme exit variant for RSI entry families. It also specifies fees, slippage, funding validation, isolated symbol/timeframe/market results and untouched holdout gates.
- The exact feature builder and historical execution engine are now copied into research/unified_paper_simulator/indicator_features.py and frozen_indicator_engine.py; signal adapters are in ai_indicator_adapters.py. Unified public-data orchestration and isolated account/report integration remain pending.
- All nine candidate-registry records are included in the new simulator test scope because their rules are recoverable: eight historically REJECTED RSI/RSI-volume/VWAP-EMA variants and one INCONCLUSIVE_LOW_SAMPLE EMA-MACD candidate. Keep historical labels as metadata only; they do not block new-simulator testing.
- Two additional frozen 4H candidates are also included in the new simulator test scope: `AI_EMA20_PULLBACK_ADX25_SHORT_4H_ALL5` and `AI_MFI50_EMA200_4H_ALL5`. Their complete signal, risk, entry, fee and funding rules are represented in the new adapters.
- All 11 recovered AI candidates and all 10 frozen indicator families are registered for testing. No production or live trading approval is implied.



## Corrected user decision and AI indicator migration (2026-12-03)
- User clarified the admission rule: every strategy whose complete original rules can be recovered is admitted to the unified simulator; evaluate results there. Old REJECTED/INCONCLUSIVE labels are retained as historical evidence only and must not block testing.
- Only genuinely unrecoverable strategies are removed from the unified simulator list. Never invent missing parameters.
- Recovered and copied indicator_features.py and backtest_frozen_indicators.py into the unified package; only the package import was adjusted in the latter.
- Added ai_indicator_adapters.py for all 10 frozen indicator families and 11 registry/spec candidates (9 registry entries plus EMA20 Pullback + ADX25 and MFI50 + EMA200).
- Added tests/test_unified_paper_ai_indicator_adapters.py (5 tests). GitHub Actions run 47043059250 passed all 41 unified tests.
- These adapters recover features and signals. Full unified market-data orchestration, independent account state, settlement, and report integration for these families are still pending. No real orders, Telegram, or production bot files are involved.


## Additional recovered research families (2026-12-03)
- Copied the exact baseline 15m strategy source and four dependent research modules into the unified package: legacy_15m_strategy_source.py, ema_volume_bollinger_source.py, derivatives_filters_source.py, mfi_obv_source.py, and ema_filter_study_source.py. The dependent modules use package-local imports; strategy formulas and thresholds are retained.
- Included fixed EMA/RSI/volume and Bollinger/MACD candidates; 10 predeclared EMA filter variants; 8 derivatives-metric filter variants; and BASELINE/MFI/OBV variants across their source spot/SWAP and 15m/1H/4H scopes.
- Derivatives metrics retain the source's delayed 4H timestamp alignment and 8-hour staleness rejection. Missing required metrics must fail closed.
- The 36-setting SHORT exploratory parameter grid was not turned into 36 strategies: it does not define one frozen candidate and is not a distinct reproducible strategy set.
- Added tests/test_unified_paper_recovered_research_families.py. GitHub Actions run 47043505396 passed all 46 unified tests.
- These exact source modules are recovered and importable; their account-by-account execution still needs to be integrated with the unified market-data/account/report orchestrator.


## Read-only public market-data layer (2026-12-03)
- Added `research/unified_paper_simulator/okx_public_data.py` for bounded, paginated OKX public GET access to trade candles, mark-price candles and historical funding records.
- It normalizes timestamps/OHLCV, ignores unconfirmed candles, rejects OHLC errors and candle gaps, and never fabricates missing funding. No credentials, private endpoints, orders, or Telegram.
- Added `tests/test_unified_paper_okx_public_data.py` (7 tests). GitHub Actions run 47044682159 passed all 53 unified tests.
- This is the data-access layer only. Strategy-specific data-bundle assembly, adapter dispatch, account execution, persistent state, and Russian reporting remain the next orchestration steps; the simulator is not yet an end-to-end runnable unified system.


## First end-to-end historical batch runner (2026-12-03)
- Added `research/unified_paper_simulator/historical_runner.py`, connecting read-only OKX public candle/funding retrieval to the original frozen-indicator feature builder and historical execution engine.
- Supported families: all 10 frozen indicator families; symbols BTC/ETH/SOL/BNB/XRP; SPOT and SWAP; 15m/1H/4H/1Dutc within each source-defined timeframe scope.
- Each strategy/market/symbol/timeframe/exit-mode receives a separate virtual 1,000 USDT ledger with 10 USDT notional per trade. Source R results are converted using the source trade risk distance and fixed notional; closed balance is kept separate from open unrealized PnL/equity.
- JSON reports include full trade history, open trades, WIN/LOSS/DRAW, win rate, profit factor, balance, unrealized PnL estimate, equity estimate, and funding validity.
- Added 5 runner tests. GitHub Actions run 47045367733 passed all 58 tests.
- This is the first connected end-to-end batch for frozen-indicator families only. It has not yet been run against live public OKX data. Six-strategy, professional, chart-pattern, derivatives, EMA filter, MFI/OBV and Trading Room AI source engines still need their own faithful runner integrations; no single all-family run is ready yet.

- Added manual workflow `.github/workflows/unified-paper-historical-run.yml`: choose UTC date range, symbols, markets, timeframes and frozen indicator IDs; the report is uploaded as a 30-day GitHub Actions artifact. It runs only on `unified-paper-simulator`, uses public market data and no secrets.


## Six-strategy historical batch orchestration (2026-12-03)
- Added `research/unified_paper_simulator/six_strategy_runner.py`, connecting the exact six-strategy source engine to public OKX 1H/4H candles and actual funding history for BTC/ETH/SOL/BNB/XRP USDT-SWAP.
- Preserves all six original strategy definitions, cross-sectional rank alignment, source 15-entry daily cap, 10 USDT notional, 0.05% fee/side, 0.02% slippage/side and funding-gap fail-closed behavior.
- Preserves the source's single portfolio ledger per strategy across five symbols and two timeframes; it does not split that source-defined account into independent per-symbol accounts.
- Reports Balance, realized PnL, estimated unrealized PnL/Equity, closed trades, wins/losses/draws, win rate, PF, drawdown and trade history.
- Added 3 runner tests. GitHub Actions run 47045924294 passed all 61 unified tests.
- Added `.github/workflows/unified-six-strategy-paper-run.yml` for manual date-range runs and 30-day report artifact upload. This runner has not yet been executed against live public OKX data.


## Professional strategies historical batch orchestration (2026-12-03)
- Added `research/unified_paper_simulator/professional_runner.py`, retaining the original professional simulator's EMA/Wilder/ADX/ATR calculations, Donchian/Turtle/Holy Grail signal rules, next-open entry, stop/target/channel exit logic, gap-through stop behavior, funding, fee/slippage and mark-to-market functions.
- Uses public OKX candles and funding history. Builds 30 separate accounts (3 strategies x 5 USDT-SWAP instruments x 1H/4H), 1,000 USDT each and 10 USDT notional, preserving the source's account scope.
- Added `.github/workflows/unified-professional-paper-run.yml` for manual historical runs and 30-day report artifacts.
- Added 3 runner tests. GitHub Actions run 47046514725 passed all 64 tests.
- Live public-data replay has not yet been executed; unit tests use injected deterministic data.


## Chart-pattern forward PAPER orchestration (2026-12-03)
- Added public current trade ticker and SWAP mark-price retrieval to `okx_public_data.py`.
- Added `research/unified_paper_simulator/chart_pattern_runner.py` to connect the five frozen candidates and their exact source first-post-signal ticker entry rule to 1m trade/mark trigger candles, actual public funding, baseline/stress costs, and resumable per-symbol account state.
- Ten accounts are maintained (5 candidates x baseline/stress), with balance, realized/unrealized PnL, equity, win/loss/draw, win rate, PF, drawdown and trade history.
- Added `.github/workflows/unified-chart-pattern-forward-run.yml`. The prior state can be restored by supplying the previous Actions run ID; the workflow stores the new report and state as a 30-day artifact.
- Important: this is a live-quote forward monitor, not a historical backtest. OHLC archives cannot reconstruct the first public ticker quote after a signal. It has not yet been executed against live OKX data.
- Added 3 runner tests and 3 ticker tests. GitHub Actions run 47046966533 passed all 70 tests.


## MFI/OBV historical PAPER orchestration (2026-12-03)
- Added `research/unified_paper_simulator/mfi_obv_runner.py` to connect the exact recovered MFI/OBV source indicators, signals and replay logic to public OKX candles and funding.
- Supports SPOT and USDT-SWAP, BTC/ETH/SOL/BNB/XRP, 15m/1H/4H, BASELINE/MFI/OBV variants, source 2/3 chronological train-validation split, 15/day entry cap, 1.5 ATR stop and 2R target.
- Uses `volume` for SPOT and `volume_currency` for SWAP; funding is mandatory for SWAP. Separate 1,000 USDT accounts use 10 USDT notional; open-at-end mark results are shown separately from balance.
- Added `.github/workflows/unified-mfi-obv-paper-run.yml`. GitHub Actions run 47047315610 passed all 73 tests. Live OKX batch has not yet been run.


## EMA/RSI/volume, Bollinger/MACD and filter-study orchestration (2026-12-03)
- Added `research/unified_paper_simulator/ema_research_runner.py` to connect original source indicators/signals and the legacy source portfolio simulator to public OKX 15m/1H/4H SWAP candles and funding.
- Integrated legacy EMA/RSI variants (baseline, MTF, ADX, volume, support/resistance room, volatility regime, all filters), all 10 predeclared EMA filter-study combinations, and EMA/RSI/volume plus Bollinger/MACD strategies.
- Preserves causal 15m signal, next 15m open entry, one position per symbol, shared 15/day cap, ATR 1.5 stop, 2R target, stop-first same-candle handling, source costs and historical funding inputs.
- Separate 1,000 USDT report ledgers per variant; 10 USDT fixed notional; open-at-end PnL shown separately from balance/equity.
- Added `.github/workflows/unified-ema-research-paper-run.yml`. GitHub Actions run 47047676257 passed all 76 tests. Live public-data replay has not yet been executed.


## Runner integration audit update (2026-12-03)
- Verified the six-strategy family already has an end-to-end public-data batch runner: `research/unified_paper_simulator/six_strategy_runner.py`, with its manual workflow `.github/workflows/unified-six-strategy-paper-run.yml`. It preserves one source portfolio account per strategy across five symbols and 1H/4H, the shared 15-entry daily cap, and requires complete public funding coverage. It is unit-tested; no live OKX replay has yet been confirmed.
- Verified the frozen-indicator family runner: `historical_runner.py`, plus the separate MFI/OBV and EMA research runners. These are family-specific runs, not yet one combined run.
- Verified the professional source sets its own starting balance to 1,000 USDT per account. The unified professional runner retains 1,000 USDT; do not change it to 10,000.
- Trading Room AI source and its original workflow are present in this branch. It is a standalone public-data forward monitor, not a historical replay: it reads current RSS and Fear & Greed inputs. Preserve the source behavior when feeds are missing; do not fabricate historical sentiment values. A unified report adapter remains pending.
- Derivatives-metric family remains registered but blocked from execution until all five 4H series (OI USD, taker buy/sell USD, top-trader position ratio, top-trader account ratio, all-trader account ratio) have verified response fields and timestamp coverage. Preserve the 4h delay and 8h maximum age; missing/stale inputs fail closed.
- The next integration milestone is a master PAPER orchestrator that calls the completed family runners over a common period, labels separate forward-only monitors and blocked families, and emits one consolidated Russian report. No production Telegram bot strategy or `main` branch changes are permitted.


## Master orchestrator added (2026-12-03)
- Added `research/unified_paper_simulator/master_runner.py` to call five completed family runners over one common UTC date range: frozen indicators, six-strategy comparison, professional strategies, MFI/OBV, and EMA research.
- The master report nests each original family report and summarizes totals. It does not merge strategy balances or alter source-specific account scope, fees, funding, execution, or strategy logic.
- If any selected family errors or returns a non-PAPER mode, the master run aborts rather than presenting a misleading partial success.
- Chart-pattern and Trading Room AI forward monitors remain separately labelled because they use current post-signal ticker quotes/current external feeds. Derivatives metrics remain blocked until complete verified 4H metric history is available. EMA-MACD short remains signal-adapter-only until its dedicated account runner is added.
- Added five master-runner tests and manual workflow `.github/workflows/unified-master-paper-run.yml`. GitHub Actions validation is pending; a passing unit test run is required before calling this integration complete.

- Validation result: GitHub Actions test run `47048265352` succeeded; all 81 unit tests passed, including five new master-orchestrator tests. The master workflow itself has not yet been manually run against live OKX public data.

- Added `research/unified_paper_simulator/ema_macd_runner.py`: the recovered EMA/MACD SHORT 4H BTC/ETH candidate now has a source-faithful public-data batch runner. It preserves the original shared 1,000 USDT portfolio across BTC and ETH, fixed 10 USDT positions, next-4H-open entry, signal-close-anchored 1.5 ATR stop, 2R target, stop-first ambiguity, fixed-notional fees and actual funding requirements. It is now included in the master runner as family `ema_macd`; regression tests are being validated.

- Added `research/unified_paper_simulator/ema_macd_runner.py` and integrated it into the master family list as `ema_macd`. It preserves the original shared 1,000 USDT BTC/ETH portfolio, 10 USDT fixed notional per position, next-4H-open entry, signal-close-anchored 1.5 ATR stop, 2R target, stop-first ambiguity, fixed-notional fees and funding checks.
- Updated master-runner regression suite: GitHub Actions run `47048584769` passed all 87 tests, including six EMA-MACD runner tests and five master-orchestrator tests.
- Master workflow now defaults to all six completed historical families. Public-data master runs have started, but their results are still pending; unit tests alone do not establish that the full OKX replay succeeded.

- Follow-up aggregation fix: master reports with a singular `account` object (EMA/MACD family) are now included in combined trade totals. GitHub Actions run `47048841143` passed all 88 unit tests.
