# Six Strategy Families — Final Research Result

**Status: NO STRATEGY PASSED THE COMPLETE VALIDATION SEQUENCE.**

This is a research-only result. No production bot code, Telegram workflow, secrets, or live/paper order logic was changed. All work remains on branch `six-strategy-comparison`; `main` was not modified.

## Frozen comparison

- Market: OKX USDT perpetual swaps.
- Instruments: BTC, ETH, SOL, BNB, XRP.
- Timeframes: 1H and 4H.
- Data interval: 2025-11-28 20:00 UTC to 2026-11-28 16:00 UTC.
- Chronological split: first 70% development, final 30% untouched holdout beginning 2026-08-11 05:12 UTC.
- Account: 1,000 USDT per strategy and segment; fixed 10 USDT notional per entry.
- Costs: 0.05% taker fee and 0.02% adverse slippage per side.
- Funding: historical OKX funding rates; no missing-data substitution.
- Portfolio constraint: no more than 15 new entries per UTC day per strategy family.
- Signals use closed candles and next-candle-open entries. Stop wins same-candle stop/target ambiguity.

### Results

Balances below are realized balances; open positions are reported separately and are not included in closed-trade statistics.

| Strategy | Development: trades / Net R / PF | Development balance | Holdout: trades / Net R / PF | Holdout balance | Assessment |
|---|---:|---:|---:|---:|---|
| Turtle / Donchian | 1,114 / −106.42 / 0.822 | 976.49 USDT | 463 / +135.83 / 1.120 | 1,006.53 USDT | Rejected: holdout result concentrated in August; short side lost 15.79R |
| VCP breakout | 18 / −5.05 / 0.555 | 999.15 USDT | 12 / +1.84 / 1.055 | 1,000.07 USDT | Inconclusive: far below minimum sample |
| Quant cross-sectional momentum | 2,610 / −195.21 / 0.682 | 954.18 USDT | 1,179 / −46.97 / 0.883 | 992.84 USDT | Rejected: negative net result |
| Regime adaptive | 1,266 / −166.57 / 0.913 | 988.58 USDT | 594 / +52.32 / 1.219 | 1,012.02 USDT | Selected for one independent replay; subsequently rejected |
| Time-series momentum | 3,635 / −209.67 / 0.758 | 959.72 USDT | 1,574 / +7.97 / 1.038 | 1,002.58 USDT | Rejected: PF below 1.10 and negligible edge |
| Trend pullback | 538 / −100.99 / 0.723 | 983.68 USDT | 222 / −14.04 / 0.960 | 999.05 USDT | Rejected: negative net result |


### Holdout balances (each strategy starts at 1,000 USDT)

**Turtle / Donchian** — PnL: +6.53 USDT.  
ИТОГ: 1 006.53 USDT (одна тысяча семь долларов).

**VCP breakout** — PnL: +0.07 USDT.  
ИТОГ: 1 000.07 USDT (одна тысяча долларов).

**Quant cross-sectional momentum** — PnL: −7.16 USDT.  
ИТОГ: 992.84 USDT (девятьсот девяносто три доллара).

**Regime adaptive** — PnL: +12.02 USDT.  
ИТОГ: 1 012.02 USDT (одна тысяча двенадцать долларов).

**Time-series momentum** — PnL: +2.58 USDT.  
ИТОГ: 1 002.58 USDT (одна тысяча три доллара).

**Trend pullback** — PnL: −0.95 USDT.  
ИТОГ: 999.05 USDT (девятьсот девяносто девять долларов).

### Holdout observations

- All six families lost money on the development segment.
- Turtle / Donchian made +135.83R on holdout, but +195.72R came from August alone; September and October were negative, and the short direction lost 15.79R. This is not sufficiently stable.
- Regime adaptive was positive on holdout across both timeframes and both directions, with 594 trades and PF 1.219. However, its development result was negative (−166.57R). It was therefore tested once on a separate, non-overlapping historical year.
- VCP produced only 12 closed holdout trades and cannot be judged.
- Quant momentum and pullback were negative on holdout. Time-series momentum was only marginally positive and did not reach the PF threshold.

## One independent replay: REGIME_ADAPTIVE

**Status: REJECTED.**

- Independent interval: 2024-11-26 00:00 UTC to 2025-11-26 00:00 UTC.
- Closed trades: 1,905; wins: 628; losses: 1,277; win rate: 32.97%.
- Net result: −196.02R.
- Expectancy: −0.1029R per closed trade.
- Profit factor: 0.8667.
- Realized balance: **967.67 USDT**.
- Realized PnL: **−32.33 USDT**.
- Итоговая строка баланса: **ИТОГ: 967.67 USDT (девятьсот шестьдесят восемь долларов)**.
- Reported closed-trade drawdown: 3.86%.
- Two positions remained open at the end; their combined mark-to-market after estimated costs was approximately +0.02 USDT.
- Historical funding archive coverage was 100% of the expected 8-hour settlements for all five instruments.

The independent interval does not overlap the 2025-11-28 to 2026-11-28 comparison. It has appeared in unrelated historical research elsewhere in this project, so it is independent for this frozen candidate, but not pristine project-wide data.

## Final decision

**No strategy is approved for paper trading.** The regime-adaptive system looked promising on the recent holdout but failed the independent replay. The other five families did not meet the pre-set evidence gates. Do not tune these rules against the same periods or repeat the same parameter search. Preserve the negative results and stop this research cycle here.

The drawdown values in the comparison and independent report are based on realized closed-trade equity; they do not capture every intratrade unrealized drawdown. They must not be interpreted as a guarantee of live risk.

## Reproducibility

- Frozen rules: `research/SIX_STRATEGY_COMPARISON_SPEC.md`
- Historical comparison workflow: https://github.com/fduecnbyf23-eng/crypto-signal-bot/actions/runs/46180365663
- Independent replay workflow: https://github.com/fduecnbyf23-eng/crypto-signal-bot/actions/runs/46180929902
- Branch: `six-strategy-comparison`
