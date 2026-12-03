"""Master PAPER orchestrator for completed source-faithful historical families.

Each family keeps its own execution engine, account model and report semantics.
This module only coordinates date ranges and bundles reports; it does not merge
or reinterpret strategy rules. Forward-only monitors and blocked families are
explicitly labelled instead of being silently treated as historical tests.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from typing import Callable

from .historical_runner import run_frozen_indicator_batch
from .six_strategy_runner import run_six_strategy_batch
from .professional_runner import run_professional_batch
from .mfi_obv_runner import run_mfi_obv_batch
from .ema_research_runner import run_ema_research_batch

RUNNERS: dict[str, Callable] = {
    "frozen_indicators": run_frozen_indicator_batch,
    "six_strategy": run_six_strategy_batch,
    "professional": run_professional_batch,
    "mfi_obv": run_mfi_obv_batch,
    "ema_research": run_ema_research_batch,
}
DEFAULT_FAMILIES = tuple(RUNNERS)


def _validate_dates(start_utc: str, end_utc: str) -> None:
    start = datetime.fromisoformat(start_utc.replace("Z", "+00:00"))
    end = datetime.fromisoformat(end_utc.replace("Z", "+00:00"))
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("Both dates must include a timezone")
    if end <= start:
        raise ValueError("end_utc must be after start_utc")


def _accounts(report: dict) -> list[dict]:
    rows = report.get("accounts", [])
    if isinstance(rows, dict):
        return list(rows.values())
    if isinstance(rows, list):
        return rows
    return []


def _family_summary(report: dict) -> dict:
    rows = _accounts(report)
    closed = sum(int(x.get("closed_trades", 0) or 0) for x in rows)
    wins = sum(int(x.get("wins", 0) or 0) for x in rows)
    losses = sum(int(x.get("losses", 0) or 0) for x in rows)
    draws = sum(int(x.get("draws", 0) or 0) for x in rows)
    return {
        "account_count": int(report.get("account_count", len(rows))),
        "closed_trades": closed,
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "win_rate_pct": round(100.0 * wins / closed, 4) if closed else None,
        "mode": report.get("mode"),
    }


def run_master_batch(start_utc: str, end_utc: str, *,
                     families: tuple[str, ...] = DEFAULT_FAMILIES,
                     runner_overrides: dict[str, Callable] | None = None) -> dict:
    """Run all completed historical families over one common UTC period.

    A family failure aborts the master run: partial results are not presented
    as a completed unified report. Individual family engines remain isolated.
    """
    _validate_dates(start_utc, end_utc)
    if not families:
        raise ValueError("Select at least one completed family")
    unknown = set(families) - set(RUNNERS)
    if unknown:
        raise ValueError("Unknown or not-yet-integrated families: " + ", ".join(sorted(unknown)))

    runners = dict(RUNNERS)
    if runner_overrides:
        runners.update(runner_overrides)

    reports = {}
    summaries = {}
    for family in families:
        report = runners[family](start_utc, end_utc)
        if report.get("mode") != "PAPER_ONLY_NO_ORDERS":
            raise RuntimeError(f"{family} returned a non-paper report")
        reports[family] = report
        summaries[family] = _family_summary(report)

    total_closed = sum(x["closed_trades"] for x in summaries.values())
    total_wins = sum(x["wins"] for x in summaries.values())
    total_losses = sum(x["losses"] for x in summaries.values())
    total_draws = sum(x["draws"] for x in summaries.values())
    return {
        "schema_version": 1,
        "mode": "PAPER_ONLY_NO_ORDERS",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "start_utc": start_utc,
        "end_utc_exclusive": end_utc,
        "families_run": list(families),
        "family_summaries": summaries,
        "combined_closed_trade_count": total_closed,
        "combined_wins": total_wins,
        "combined_losses": total_losses,
        "combined_draws": total_draws,
        "combined_win_rate_pct": round(100.0 * total_wins / total_closed, 4) if total_closed else None,
        "reports": reports,
        "not_in_historical_batch": {
            "chart_pattern_candidates": {
                "status": "SEPARATE_FORWARD_ONLY_MONITOR",
                "reason": "Entries require the first real ticker quote after each signal; historical OHLC cannot reconstruct that quote."
            },
            "trading_room_ai": {
                "status": "SEPARATE_PUBLIC_DATA_FORWARD_MONITOR",
                "reason": "Current RSS and Fear & Greed feeds are not timestamped historical archives."
            },
            "derivatives_metric_filters": {
                "status": "BLOCKED_PENDING_VERIFIED_PUBLIC_METRIC_HISTORY",
                "reason": "All five source-required 4H metric series must be present, correctly timestamped, delayed by 4h and no older than 8h."
            },
            "ema_macd_short_4h_btc_eth": {
                "status": "SIGNAL_ADAPTER_ONLY",
                "reason": "The recovered signal adapter does not yet have its own source-faithful public-data account runner."
            }
        },
        "safety": {
            "real_orders": False,
            "private_exchange_credentials": False,
            "telegram_notifications": False,
            "production_bot_modified": False
        },
        "summary_ru": (
            f"Единый PAPER-прогон завершён: семейств стратегий — {len(reports)}, "
            f"закрытых сделок — {total_closed}, WIN — {total_wins}, "
            f"LOSS — {total_losses}, DRAW — {total_draws}. "
            "Счета и правила исполнения внутри семейств не объединялись."
        )
    }


def save_report(path: str, report: dict) -> None:
    if report.get("mode") != "PAPER_ONLY_NO_ORDERS":
        raise ValueError("Refusing to save a non-paper master report")
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    temporary = path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\\n")
    os.replace(temporary, path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Unified source-faithful PAPER master run")
    parser.add_argument("--start-utc", required=True)
    parser.add_argument("--end-utc", required=True)
    parser.add_argument("--families", default=",".join(DEFAULT_FAMILIES))
    parser.add_argument("--output", default="reports/unified_master_paper_report.json")
    args = parser.parse_args()
    selected = tuple(x.strip() for x in args.families.split(",") if x.strip())
    report = run_master_batch(args.start_utc, args.end_utc, families=selected)
    save_report(args.output, report)
    print(report["summary_ru"])
    print("MASTER_PAPER_COMPLETE; no orders generated; report: " + args.output)


if __name__ == "__main__":
    main()
