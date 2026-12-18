# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-18T14:10:24.153888+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 10/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 10/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 8, "headlines": [{"title": "Bitcoin’s year in summary: More pain, less gain", "published": "Fri, 18 Dec 2026 12:22:40 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Live updates: Bitcoin slips to $44,000 as tech stocks hold most of Thursday’s gains", "published": "Fri, 18 Dec 2026 10:37:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin developers pitch 'Waystone' to guard against quantum computers", "published": "Fri, 18 Dec 2026 05:30:56 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Advisors: Payments, trust and AI: the year in digital asset
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 10/100"}
- **Графики:** {"direction": "SHORT", "price": 44047.6, "rsi": 36.83086560364468, "atr": 424.3928571428582}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 10/100"]}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1426.85, "atr": 14.557857142857106, "rsi": 44.49476650563605, "candle_ts": 1797598800000}

### SOL-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "SOL-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 54.86, "atr": 0.47928571428571537, "rsi": 31.988472622478312, "candle_ts": 1797598800000}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 10/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 10/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 3, "headlines": [{"title": "Crypto for Advisors: Payments, trust and AI: the year in digital assets", "published": "Thu, 17 Dec 2026 16:11:38 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "EU cuts off Kyrgyzstan’s entire crypto sector in latest Russia sanctions package", "published": "Thu, 17 Dec 2026 16:09:17 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what happened in crypto today", "published": "Fri, 18 Dec 2026 06:00:00 +0000", "source": "https://cointelegraph.com/rss"}, {"title": "Crypto firms make case for flexibility in Ethereum’s quantum upgrade", "published": "Fri, 18 Dec 2026
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 10/100"}
- **Графики:** {"direction": "SHORT", "price": 429.39, "rsi": 36.81592039800998, "atr": 3.4864285714285757}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 10/100", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 10/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 10/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 3, "headlines": [{"title": "Crypto for Advisors: Payments, trust and AI: the year in digital assets", "published": "Thu, 17 Dec 2026 16:11:38 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "EU cuts off Kyrgyzstan’s entire crypto sector in latest Russia sanctions package", "published": "Thu, 17 Dec 2026 16:09:17 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what happened in crypto today", "published": "Fri, 18 Dec 2026 06:00:00 +0000", "source": "https://cointelegraph.com/rss"}, {"title": "Crypto firms make case for flexibility in Ethereum’s quantum upgrade", "published": "Fri, 18 Dec 2026
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 10/100"}
- **Графики:** {"direction": "SHORT", "price": 0.7502, "rsi": 39.852398523985265, "atr": 0.006735714285714289}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 10/100", "Машина времени не показывает достаточного преимущества"]}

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
