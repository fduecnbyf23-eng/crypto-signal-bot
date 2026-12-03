"""Single entry point for the unified real-time PAPER simulator.

Currently enabled forward monitors:
- Chart Pattern: five recovered candidates, two cost scenarios.
- EMA/MACD SHORT 4H: BTC and ETH.
- Professional: 30 accounts (Donchian Ensemble, Turtle Style, Holy Grail).
- Six Strategy: six frozen shared portfolios.
- MFI/OBV: 90 isolated SPOT/SWAP portfolios.
- EMA Research: 19 shared portfolios (legacy, filter study, EMA/RSI/volume, Bollinger/MACD).
- Frozen Indicators: 320 independent forward accounts across SPOT/SWAP, five symbols and four timeframes.
- AI indicator candidates: 34 separate forward PAPER accounts, retaining their own frozen candidate rules.
- Derivatives Filters: eight shared SWAP portfolios using delayed public 4H OKX Rubik statistics.
- Trading Room AI: six-agent virtual decision system with public OKX, RSS news and Fear & Greed feeds.
- Trading Room AI: six deterministic research roles, spot 1H signals, RSS/Fear & Greed filters, and separate baseline/stress PAPER accounts.

Only families listed in `not_yet_live` below remain outside the forward cycle.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone

from .chart_pattern_runner import run_chart_pattern_forward, save_json
from .ema_macd_live import run_live_cycle as run_ema_macd
from .professional_live import run_live_cycle as run_professional
from .six_strategy_live import run_live_cycle as run_six_strategy
from .mfi_obv_live import run_live_cycle as run_mfi_obv
from .ema_research_live import run_live_cycle as run_ema_research
from .frozen_indicator_live import run_live_cycle as run_frozen_indicators
from .derivatives_filters_live import run_live_cycle as run_derivatives_filters
from .trading_room_ai_source import run_live_cycle as run_trading_room_ai
from .trading_room_ai_live import run_live_cycle as run_trading_room_ai


def run_unified_live_cycle(state_dir: str = "runtime_state",
                           report_path: str = "reports/unified_live_report.json") -> dict:
    os.makedirs(state_dir, exist_ok=True)
    os.makedirs(os.path.dirname(report_path) or ".", exist_ok=True)

    # Each family owns its own source-faithful state file and account boundaries.
    chart = run_chart_pattern_forward(
        state_path=os.path.join(state_dir, "chart_pattern_state.json")
    )
    chart_state = chart.pop("state")
    save_json(os.path.join(state_dir, "chart_pattern_state.json"), chart_state)

    ema = run_ema_macd(os.path.join(state_dir, "ema_macd_state.json"))
    professional = run_professional(os.path.join(state_dir, "professional_state.json"))
    six_strategy = run_six_strategy(os.path.join(state_dir, "six_strategy_state.json"))
    mfi_obv = run_mfi_obv(os.path.join(state_dir, "mfi_obv_state.json"))
    ema_research = run_ema_research(os.path.join(state_dir, "ema_research_state.json"))
    frozen_indicators = run_frozen_indicators(os.path.join(state_dir, "frozen_indicator_state.json"))
    derivatives_filters = run_derivatives_filters(os.path.join(state_dir, "derivatives_filters_state.json"))
    trading_room_ai = run_trading_room_ai(
        state_path=os.path.join(state_dir, "trading_room_ai_state.json"),
        report_json_path="reports/trading_room_ai_report.json",
        report_md_path="reports/trading_room_ai_report.md",
    )

    families = {
        "chart_patterns": chart,
        "ema_macd_short_4h": ema,
        "professional": professional,
        "six_strategy": six_strategy,
        "mfi_obv": mfi_obv,
        "ema_research": ema_research,
        "frozen_indicators": frozen_indicators,
        "derivatives_filters": derivatives_filters,
        "trading_room_ai": trading_room_ai,
    }
    report = {
        "schema_version": 1,
        "mode": "PAPER_ONLY_NO_ORDERS",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "execution": "LIVE_PUBLIC_OKX_DATA_INCREMENTAL",
        "active_families": list(families),
        "families": families,
        "not_yet_live": [
        ],
        "safety": {
            "real_orders": False,
            "private_exchange_credentials": False,
            "telegram": False,
            "source_branch": "unified-paper-simulator",
        },
    }
    temporary = report_path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    os.replace(temporary, report_path)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one unified live PAPER cycle")
    parser.add_argument("--state-dir", default="runtime_state")
    parser.add_argument("--report", default="reports/unified_live_report.json")
    args = parser.parse_args()
    report = run_unified_live_cycle(args.state_dir, args.report)
    print(json.dumps({
        "status": "SUCCESS",
        "mode": report["mode"],
        "active_families": report["active_families"],
        "report": args.report,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
