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
    # Chart-pattern paper simulator remains separate and keeps its existing 15m cadence.
    try:
        from chart_pattern_paper import run as run_chart_pattern_paper
        run_chart_pattern_paper(send_message)
    except Exception as error:
        print(f"Paper chart-pattern runner failed: {error}")


if __name__ == "__main__":
    main()
