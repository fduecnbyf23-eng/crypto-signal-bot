# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-28T14:08:11.718241+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 13/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 13/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 5, "headlines": [{"title": "Defunct exchange Mt. Gox moves $1.6 billion in bitcoin, ending six-months of inactivity", "published": "Mon, 28 Dec 2026 08:35:30 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. launches military strike on Cuba. Bitcoin and gold drop", "published": "Mon, 28 Dec 2026 07:54:30 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump names America's most dangerous enemy, and it's the same one early bitcoiners fought", "published": "Mon, 28 Dec 2026 07:07:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin mining difficulty heads fo
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 13/100"}
- **Графики:** {"direction": "SHORT", "price": 48586.8, "rsi": 36.988027725267834, "atr": 398.6714285714292}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 13/100"]}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1543.41, "atr": 13.415714285714282, "rsi": 29.599816007359692, "candle_ts": 1798462800000}

### SOL-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 13/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 13/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "It's almost 2027, and XRP bulls still haven't solved the 2017 problem", "published": "Mon, 28 Dec 2026 05:31:28 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "How to talk to journalists: State of Crypto", "published": "Sun, 27 Dec 2026 19:30:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Japan’s biggest power company sold its bitcoin miner business. An onsen may give it a second life.", "published": "Sat, 26 Dec 2026 02:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "The SEC is breaking down the barriers between Wall Street an
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 13/100"}
- **Графики:** {"direction": "SHORT", "price": 59.07, "rsi": 37.72241992882567, "atr": 0.49928571428571394}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 13/100"]}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 13/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 13/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "How to talk to journalists: State of Crypto", "published": "Sun, 27 Dec 2026 19:30:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "The SEC is breaking down the barriers between Wall Street and crypto", "published": "Fri, 25 Dec 2026 13:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Vietnam grants first crypto exchange license to SCEX", "published": "Mon, 28 Dec 2026 13:48:41 +0000", "source": "https://cointelegraph.com/rss"}, {"title": "Here’s what happened in crypto today", "published": "Mon, 28 Dec 2026 13:30:05 +0000", "source": "https://cointelegraph.com/r
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 13/100"}
- **Графики:** {"direction": "SHORT", "price": 458.36, "rsi": 34.55999999999989, "atr": 3.183571428571424}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 13/100"]}

### XRP-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "XRP-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 0.7666, "atr": 0.006292857142857171, "rsi": 18.23204419889511, "candle_ts": 1798462800000}

## Виртуальные счета

### Baseline costs
- Закрытые сделки: 3 | прибыльные: 0 | убыточные: 3
- Реализованный PnL: -4.2877 USDT
- Открытые позиции: 0
- ИТОГ: 995.71 USDT (девятьсот девяносто пять долларов и 71 центов)

### Stress costs
- Закрытые сделки: 3 | прибыльные: 0 | убыточные: 3
- Реализованный PnL: -4.7638 USDT
- Открытые позиции: 0
- ИТОГ: 995.24 USDT (девятьсот девяносто пять долларов и 24 центов)

## Важные ограничения
- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.
- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.
- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.
- Два сценария издержек — отдельные счета; их нельзя складывать.
- Результаты симуляции не являются финансовой рекомендацией.
