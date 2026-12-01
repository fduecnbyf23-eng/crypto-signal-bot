"""Telegram signal bot: runs only the three approved strategy engines."""
import os
import urllib.request
import urllib.parse
import json
from concurrent.futures import ThreadPoolExecutor


TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send_message(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": message}).encode()
    request = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode())


def run_chart_patterns():
    from chart_pattern_paper import run
    run(send_message)


def run_indicator_futures():
    from indicator_futures_paper import run
    run(send_message)


def run_ema_utbot():
    from research.utbot_ema200_paper import main
    main()


def main():
    # Run the independent market scans concurrently so a slow strategy
    # cannot consume the strict 60-second entry window of another strategy.
    strategies = (
        ("Chart Pattern V2", run_chart_patterns),
        ("Indicator Futures V2.0", run_indicator_futures),
        ("EMA 200 + UT Bot", run_ema_utbot),
    )
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            executor.submit(runner): label
            for label, runner in strategies
        }
        for future, label in ((future, label) for future, label in futures.items()):
            try:
                future.result()
            except Exception as error:
                print(f"{label} failed: {error}")


if __name__ == "__main__":
    main()
