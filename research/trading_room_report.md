# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-26T19:03:29.053342+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 15/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 15/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 3, "headlines": [{"title": "Bitcoin’s 'Santa rally' reputation is mostly a myth, an 11-year review finds", "published": "Sat, 26 Dec 2026 17:30:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "AI models built to catch bitcoin criminals look far better on paper than they are", "published": "Sat, 26 Dec 2026 12:30:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Japan’s biggest power company sold its bitcoin miner business. An onsen may give it a second life.", "published": "Sat, 26 Dec 2026 02:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Inside Venice, 
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 15/100"}
- **Графики:** {"direction": "LONG", "price": 49571.7, "rsi": 62.90076335877856, "atr": 277.52142857142775}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 15/100"]}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1583.06, "atr": 8.872857142857145, "rsi": 71.2614544745566, "candle_ts": 1798308000000}

### SOL-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "SOL-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 60.4, "atr": 0.3249999999999983, "rsi": 61.6822429906542, "candle_ts": 1798308000000}

### BNB-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BNB-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 467.99, "atr": 2.031428571428567, "rsi": 77.65505522514842, "candle_ts": 1798308000000}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 15/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 15/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "The SEC is breaking down the barriers between Wall Street and crypto", "published": "Fri, 25 Dec 2026 13:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ripple brings forward XRP’s quantum security upgrade with March 2027 vote target", "published": "Fri, 25 Dec 2026 11:30:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Experimental crypto projects are ditching decimals to let miners train AI", "published": "Thu, 24 Dec 2026 06:12:18 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "US crypto regulation: The year in review and what’
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 15/100"}
- **Графики:** {"direction": "LONG", "price": 0.8076, "rsi": 59.13312693498448, "atr": 0.004500000000000012}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 15/100"]}

## Виртуальные счета

### Baseline costs
- Закрытые сделки: 2 | прибыльные: 0 | убыточные: 2
- Реализованный PnL: -3.3362 USDT
- Открытые позиции: 0
- ИТОГ: 996.66 USDT (девятьсот девяносто шесть долларов и 66 центов)

### Stress costs
- Закрытые сделки: 2 | прибыльные: 0 | убыточные: 2
- Реализованный PnL: -3.6535 USDT
- Открытые позиции: 0
- ИТОГ: 996.35 USDT (девятьсот девяносто шесть долларов и 35 центов)

## Важные ограничения
- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.
- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.
- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.
- Два сценария издержек — отдельные счета; их нельзя складывать.
- Результаты симуляции не являются финансовой рекомендацией.
