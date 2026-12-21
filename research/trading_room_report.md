# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-21T17:10:17.326185+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 14/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 14/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Bitcoin developers propose new ways to protect BTC without retiring existing security", "published": "Mon, 21 Dec 2026 13:59:30 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Coinbase CEO says crypto’s speculative token era is over. Industry leaders largely agree.", "published": "Mon, 21 Dec 2026 12:02:08 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Live updates: Bitcoin is heading for its first-ever back-to-back annual loss", "published": "Mon, 21 Dec 2026 10:02:30 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin is again stru
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 14/100"}
- **Графики:** {"direction": "SHORT", "price": 45144.3, "rsi": 39.35345279262282, "atr": 372.92857142857144}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 14/100"]}

### ETH-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 14/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 14/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Tom Lee says Bitmine is done buying ether after amassing 5% of its supply", "published": "Mon, 21 Dec 2026 16:45:59 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ethereum plans to suspend security penalty over quantum attack concerns", "published": "Mon, 21 Dec 2026 12:49:28 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Coinbase CEO says crypto’s speculative token era is over. Industry leaders largely agree.", "published": "Mon, 21 Dec 2026 12:02:08 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. Senate confirms SEC, CFTC nomine
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 14/100"}
- **Графики:** {"direction": "SHORT", "price": 1482.97, "rsi": 43.56106129241012, "atr": 14.462142857142842}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 14/100"]}

### SOL-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 14/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 14/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Coinbase CEO says crypto’s speculative token era is over. Industry leaders largely agree.", "published": "Mon, 21 Dec 2026 12:02:08 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. Senate confirms SEC, CFTC nominees who will have say over crypto rules", "published": "Sun, 20 Dec 2026 22:21:27 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin tops $47,000 after 6% jump as crypto rally wipes out $313 millon in BTC, ETH shorts", "published": "Sat, 19 Dec 2026 12:39:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what hap
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 14/100"}
- **Графики:** {"direction": "SHORT", "price": 57.6, "rsi": 32.165605095541565, "atr": 0.4692857142857138}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 14/100"]}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 14/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 14/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Coinbase CEO says crypto’s speculative token era is over. Industry leaders largely agree.", "published": "Mon, 21 Dec 2026 12:02:08 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. Senate confirms SEC, CFTC nominees who will have say over crypto rules", "published": "Sun, 20 Dec 2026 22:21:27 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin tops $47,000 after 6% jump as crypto rally wipes out $313 millon in BTC, ETH shorts", "published": "Sat, 19 Dec 2026 12:39:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what hap
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 14/100"}
- **Графики:** {"direction": "SHORT", "price": 440.28, "rsi": 41.878669275929525, "atr": 2.981428571428568}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 14/100"]}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 14/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 14/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Coinbase CEO says crypto’s speculative token era is over. Industry leaders largely agree.", "published": "Mon, 21 Dec 2026 12:02:08 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. Senate confirms SEC, CFTC nominees who will have say over crypto rules", "published": "Sun, 20 Dec 2026 22:21:27 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin tops $47,000 after 6% jump as crypto rally wipes out $313 millon in BTC, ETH shorts", "published": "Sat, 19 Dec 2026 12:39:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what hap
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 14/100"}
- **Графики:** {"direction": "SHORT", "price": 0.753, "rsi": 35.67708333333319, "atr": 0.005342857142857141}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 14/100"]}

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
