"""Telegram signal bot: runs the approved PAPER strategy engines."""
import os
import urllib.request
import urllib.error
import urllib.parse
import json
from concurrent.futures import ThreadPoolExecutor


TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send_message(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": message}).encode()
    request = urllib.request.Request(url, data=data)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            result = json.loads(response.read().decode())
            if not result.get("ok"):
                print("Telegram sendMessage rejected:", json.dumps(result, ensure_ascii=False))
                raise RuntimeError("Telegram API returned ok=false")
            print(
                "Telegram sendMessage OK:",
                "chat_id=", result.get("result", {}).get("chat", {}).get("id"),
                "message_id=", result.get("result", {}).get("message_id"),
            )
            return result
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        print(f"Telegram sendMessage HTTP {error.code}: {body}")
        raise
    except Exception as error:
        print(f"Telegram sendMessage failed: {type(error).__name__}: {error}")
        raise


def run_chart_patterns():
    from chart_pattern_paper import run
    run(send_message)


def run_indicator_futures():
    from indicator_futures_paper import run
    run(send_message)


def run_ema_utbot():
    from research.utbot_ema200_paper import main
    main()


def run_ema50_macd_rsi():
    from ema50_macd_rsi_paper import run
    run(send_message)


def main():
    if os.environ.get("TELEGRAM_DIAGNOSTIC_TEST", "").lower() == "true":
        result = send_message(
            "🔧 Проверка связи CryptoSignalAI: Telegram успешно принимает сообщения от рабочего бота."
        )
        print("Telegram diagnostic test delivered:", bool(result.get("ok")))

    # Run the independent market scans concurrently so a slow strategy
    # cannot consume the strict 60-second entry window of another strategy.
    strategies = (
        ("Chart Pattern V2", run_chart_patterns),
        ("Indicator Futures V2.0", run_indicator_futures),
        ("EMA 200 + UT Bot", run_ema_utbot),
        ("EMA 50 + MACD + RSI", run_ema50_macd_rsi),
    )
    with ThreadPoolExecutor(max_workers=4) as executor:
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
