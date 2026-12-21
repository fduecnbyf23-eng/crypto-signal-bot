# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-21T01:20:18.505731+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 14/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 14/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 5, "headlines": [{"title": "Adam Back tweet about Satoshi moving his bitcoin sparks Sunday speculations", "published": "Mon, 21 Dec 2026 00:22:02 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. Senate confirms SEC, CFTC nominees who will have say over crypto rules", "published": "Sun, 20 Dec 2026 22:21:27 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether says it can put more money behind USDT after risky bitcoin, gold bets revive scrutiny", "published": "Sat, 19 Dec 2026 13:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin tops $47,000 after 6
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 14/100"}
- **Графики:** {"direction": "SHORT", "price": 45896.8, "rsi": 45.22302123898041, "atr": 490.32142857142964}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 14/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 14/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 14/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 3, "headlines": [{"title": "U.S. Senate confirms SEC, CFTC nominees who will have say over crypto rules", "published": "Sun, 20 Dec 2026 22:21:27 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether says it can put more money behind USDT after risky bitcoin, gold bets revive scrutiny", "published": "Sat, 19 Dec 2026 13:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin tops $47,000 after 6% jump as crypto rally wipes out $313 millon in BTC, ETH shorts", "published": "Sat, 19 Dec 2026 12:39:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what 
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 14/100"}
- **Графики:** {"direction": "SHORT", "price": 1516.3, "rsi": 42.1876027082101, "atr": 18.869999999999987}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 14/100", "Машина времени не показывает достаточного преимущества"]}

### SOL-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 14/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 14/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 3, "headlines": [{"title": "U.S. Senate confirms SEC, CFTC nominees who will have say over crypto rules", "published": "Sun, 20 Dec 2026 22:21:27 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin tops $47,000 after 6% jump as crypto rally wipes out $313 millon in BTC, ETH shorts", "published": "Sat, 19 Dec 2026 12:39:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what happened in crypto today", "published": "Sun, 20 Dec 2026 12:15:00 +0000", "source": "https://cointelegraph.com/rss"}, {"title": "Korean crypto investors feeling quantum anxiety as they near retirement: Report", "pub
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 14/100"}
- **Графики:** {"direction": "SHORT", "price": 58.75, "rsi": 43.73134328358207, "atr": 0.7671428571428578}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 14/100", "Машина времени не показывает достаточного преимущества"]}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 14/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 14/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 3, "headlines": [{"title": "U.S. Senate confirms SEC, CFTC nominees who will have say over crypto rules", "published": "Sun, 20 Dec 2026 22:21:27 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin tops $47,000 after 6% jump as crypto rally wipes out $313 millon in BTC, ETH shorts", "published": "Sat, 19 Dec 2026 12:39:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what happened in crypto today", "published": "Sun, 20 Dec 2026 12:15:00 +0000", "source": "https://cointelegraph.com/rss"}, {"title": "Korean crypto investors feeling quantum anxiety as they near retirement: Report", "pub
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 14/100"}
- **Графики:** {"direction": "SHORT", "price": 446.78, "rsi": 46.02638846271866, "atr": 3.9628571428571524}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 14/100", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 14/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 14/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 3, "headlines": [{"title": "U.S. Senate confirms SEC, CFTC nominees who will have say over crypto rules", "published": "Sun, 20 Dec 2026 22:21:27 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin tops $47,000 after 6% jump as crypto rally wipes out $313 millon in BTC, ETH shorts", "published": "Sat, 19 Dec 2026 12:39:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what happened in crypto today", "published": "Sun, 20 Dec 2026 12:15:00 +0000", "source": "https://cointelegraph.com/rss"}, {"title": "Korean crypto investors feeling quantum anxiety as they near retirement: Report", "pub
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 14/100"}
- **Графики:** {"direction": "SHORT", "price": 0.7679, "rsi": 41.97183098591552, "atr": 0.008514285714285688}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 14/100", "Машина времени не показывает достаточного преимущества"]}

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
