# Crypto Trading Room AI — six-agent virtual crypto research

This is an isolated research branch: \`crypto-trading-room-ai\`. It does not modify the main Telegram bot or the separate five-chart-pattern simulator.

## Safety mode

- **PAPER ONLY.** The program contains public-data GET requests only. It has no exchange account credentials, wallet access, private endpoints, or order-placement code.
- Starting balance: **1,000 USDT per cost scenario**.
- Risk budget: **up to 1% of the lower current virtual equity**, including the stress-cost allowance.
- Position notional cap: **10% of virtual equity**.
- Initial stop: **1.5 ATR**; target: **2R**.
- Baseline and stress cost books are separate and must not be added together.
- Stop/target checks use completed 1H candles. If a candle touches both stop and target, the simulator conservatively records the stop first.
- A stop is not a guaranteed maximum loss: gaps and execution uncertainty can exceed the planned 1% budget.

## The six roles

The six roles are implemented as separate deterministic Python modules/functions. They exchange structured findings through the orchestrator and leave an auditable decision record. They are **not six paid or independent hosted LLMs**; no AI API key or subscription is required.

1. **Шеф (Chief):** combines the findings and approves or rejects a paper entry.
2. **Разведчик (Scout):** scans BTC, ETH, SOL, BNB and XRP USDT spot pairs for a closed-candle trend/momentum setup.
3. **Новости (News):** reads public CoinDesk and Cointelegraph RSS headlines and looks for basic positive/negative keywords. This is a lightweight filter, not deep semantic news analysis.
4. **Настроение (Mood):** reads the public Alternative.me Fear & Greed index.
5. **Графики (Charts):** calculates EMA, MACD, RSI and ATR and prepares entry/stop/target levels.
6. **Скептик (Skeptic):** blocks entries when mandatory checks fail, including stale quotes, missing news feed data, weak technical score, conflicting headline mood, extreme sentiment or insufficient time-machine support.

The **Time Machine** is an additional analysis module, not a seventh agent. It runs 10,000 bootstrap paths over a 12-hour horizon using the latest 60 hourly returns. It is scenario analysis, not a forecast and not proof of an edge.

## Data and execution

- Market data: OKX public endpoints only, for BTC-USDT, ETH-USDT, SOL-USDT, BNB-USDT and XRP-USDT.
- Signal timeframe: 1H, using closed candles only.
- Entry reference: a fresh public ticker quote after the candle closes. A setup is skipped if the quote is more than 30 minutes old relative to the signal close or price has moved too far against the setup.
- Exit monitoring: every run reviews all available closed 1H candles after entry. If stop and target are both touched in one candle, stop wins (conservative ambiguity rule).
- Costs: 0.05% fee per side; baseline slippage 0.02% per side; stress slippage 0.10% per side.
- No funding cost model is included in this first version; this uses USDT spot instruments, not perpetual swaps.
- News and sentiment feeds can be unavailable or incomplete. Missing all news headlines blocks new entries. A successful RSS fetch does not guarantee every material news item is covered.

## Run locally

Python 3.11+; standard library only:

\`\`\`bash
python -m py_compile research/trading_room_ai.py
python -m unittest discover -s tests -p "test_trading_room_ai.py" -v
python research/trading_room_ai.py
\`\`\`

The program writes:
- \`research/trading_room_state.json\` — persistent virtual balances, positions and trade ledger.
- \`research/trading_room_report.json\` — machine-readable report.
- \`research/trading_room_report.md\` — readable Russian report with agent findings.

## GitHub Actions

The workflow supports push-triggered runs on this branch and manual \`workflow_dispatch\`. It also contains a 15-minute cron schedule.

**Important GitHub limitation:** scheduled workflows run only when the workflow file is present on the repository's default branch. Because this research work is intentionally isolated and the default branch has not been changed, the 15-minute schedule will not become active until the user reviews and merges the workflow into the default branch. Until then, branch pushes and manual runs are available. The feature branch does not alter \`main\`.

## Research cautions

This is a first working research implementation, not a profitable strategy claim. It has no proof of positive expectancy. The rules, indicators, sentiment filters and bootstrap model need a long independent forward paper sample. Do not connect real funds or enable live trading based on these results.
