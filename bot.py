import os
import urllib.request
import urllib.parse

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send_message(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": message}).encode()
    request = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(request, timeout=15) as response:
        return __import__("json").loads(response.read().decode())


def main():
    # Existing chart-pattern simulator remains independent.
    try:
        from chart_pattern_paper import run as run_chart_pattern_paper
        run_chart_pattern_paper(send_message)
    except Exception as error:
        print(f"Paper chart-pattern runner failed: {error}")

    # Independent Indicator Futures V2.0 PAPER simulator.
    # It reads public OKX candles and never submits exchange orders.
    try:
        from indicator_futures_paper import run as run_indicator_futures_paper
        run_indicator_futures_paper(send_message)
    except Exception as error:
        print(f"Indicator Futures V2.0 PAPER runner failed: {error}")

    # EMA 200 + UT Bot PAPER simulator.
    # Its own module handles Telegram notifications and separate history/state.
    try:
        from research.utbot_ema200_paper import main as run_utbot_ema200_paper
        run_utbot_ema200_paper()
    except Exception as error:
        print(f"EMA 200 + UT Bot PAPER runner failed: {error}")


if __name__ == "__main__":
    main()
