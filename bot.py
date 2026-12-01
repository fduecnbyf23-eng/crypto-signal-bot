"""Telegram signal bot: runs only the three approved strategy engines."""
import os
import urllib.request
import urllib.parse
import json

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send_message(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": message}).encode()
    request = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode())


def main():
    # Strategy 1: bearish chart patterns V2 (SHORT only).
    try:
        from chart_pattern_paper import run as run_chart_patterns
        run_chart_patterns(send_message)
    except Exception as error:
        print(f"Chart Pattern V2 failed: {error}")

    # Strategy 2: Indicator Futures V2.0 (OKX perpetual swaps).
    try:
        from indicator_futures_paper import run as run_indicator_futures
        run_indicator_futures(send_message)
    except Exception as error:
        print(f"Indicator Futures V2.0 failed: {error}")

    # Strategy 3: EMA 200 + UT Bot (5-minute signals, 10-minute expiry).
    try:
        from research.utbot_ema200_paper import main as run_ema_utbot
        run_ema_utbot()
    except Exception as error:
        print(f"EMA 200 + UT Bot failed: {error}")


if __name__ == "__main__":
    main()
