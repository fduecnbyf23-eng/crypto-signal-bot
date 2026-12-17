"""Shared freshness and continuity checks for public OKX candle data."""
import json
import os
import time

BAR_MS = {
    "1m": 60_000, "3m": 180_000, "5m": 300_000,
    "15m": 900_000, "30m": 1_800_000,
    "1H": 3_600_000, "2H": 7_200_000,
    "4H": 14_400_000, "6H": 21_600_000,
    "12H": 43_200_000, "1D": 86_400_000,
}
ALERT_COOLDOWN_SECONDS = 3600


def validate_okx_candles(rows, symbol, bar, now_ms=None):
    """Reject empty, stale, malformed, or recently discontinuous OKX candle data."""
    interval = BAR_MS.get(bar)
    if interval is None:
        raise ValueError(f"unsupported candle interval {bar}")
    if not rows:
        raise ValueError("OKX returned no candles")
    try:
        closed = sorted(
            (int(row[0]), str(row[8]) == "1")
            for row in rows if len(row) > 8
        )
    except (TypeError, ValueError, IndexError) as exc:
        raise ValueError(f"malformed OKX candle data: {exc}") from exc
    closed_ts = [ts for ts, confirmed in closed if confirmed]
    if not closed_ts:
        raise ValueError("OKX returned no confirmed/closed candles")
    latest = closed_ts[-1]
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    age_ms = now_ms - (latest + interval)
    if age_ms > 2 * interval:
        age_minutes = max(0, age_ms // 60_000)
        raise ValueError(
            f"stale {bar} candles: last closed candle is about {age_minutes} min old"
        )
    recent = closed_ts[-3:]
    for previous, current in zip(recent, recent[1:]):
        if current - previous != interval:
            raise ValueError(f"gap in latest closed {bar} candles")
    return latest


def notify_market_data_issues(send_message, strategy, issues, state_path):
    """Send one aggregated Telegram warning per strategy, throttled to once/hour."""
    if not issues:
        return
    now = int(time.time())
    state = {}
    if os.path.exists(state_path):
        try:
            with open(state_path, "r", encoding="utf-8") as handle:
                state = json.load(handle)
        except (OSError, ValueError):
            state = {}
    fresh = []
    for issue in issues:
        parts = issue.split("|", 2)
        key = "|".join(parts[:2]) if len(parts) >= 2 else issue[:160]
        last_sent = int(state.get(key, 0) or 0)
        if now - last_sent >= ALERT_COOLDOWN_SECONDS:
            fresh.append((key, parts[-1]))
    if not fresh:
        return
    lines = [
        f"⚠️ ПРОВЕРКА КОТИРОВОК — {strategy}",
        "OKX: по этим данным стратегия не будет искать новые входы:",
    ]
    for key, detail in fresh[:12]:
        lines.append(f"• {key.replace('|', ' ')} — {detail}")
        state[key] = now
    if len(fresh) > 12:
        lines.append(f"…и ещё {len(fresh) - 12} проблем.")
    result = send_message("\n".join(lines))
    delivered = result is True or (isinstance(result, dict) and result.get("ok"))
    if delivered:
        os.makedirs(os.path.dirname(state_path) or ".", exist_ok=True)
        with open(state_path, "w", encoding="utf-8") as handle:
            json.dump(state, handle, ensure_ascii=False, indent=2)
