"""Shared strict 60-second paper-entry window for all strategies."""

ENTRY_WINDOW_MS = 60_000


def classify_entry_window(candle_open_ts, now_ts):
    """Return (WAITING|OPEN|MISSED, delay_seconds) relative to candle open."""
    delay_ms = int(now_ts) - int(candle_open_ts)
    delay_sec = delay_ms / 1000.0
    if delay_ms < 0:
        return "WAITING", delay_sec
    if delay_ms <= ENTRY_WINDOW_MS:
        return "OPEN", delay_sec
    return "MISSED", delay_sec
