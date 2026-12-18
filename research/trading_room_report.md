# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-18T07:19:37.484181+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 10/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 10/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 7, "headlines": [{"title": "Bitcoin developers pitch 'Waystone' to guard against quantum computers", "published": "Fri, 18 Dec 2026 05:30:56 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Advisors: Payments, trust and AI: the year in digital assets", "published": "Thu, 17 Dec 2026 16:11:38 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "EU cuts off Kyrgyzstan’s entire crypto sector in latest Russia sanctions package", "published": "Thu, 17 Dec 2026 16:09:17 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin's scariest signal is here and it has a bu
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 10/100"}
- **Графики:** {"direction": "SHORT", "price": 44866.0, "rsi": 38.61464183663412, "atr": 529.9642857142857}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 10/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1429.86, "atr": 17.92571428571429, "rsi": 31.364368320890023, "candle_ts": 1797573600000}

### SOL-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 10/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 10/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 4, "headlines": [{"title": "Crypto for Advisors: Payments, trust and AI: the year in digital assets", "published": "Thu, 17 Dec 2026 16:11:38 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "EU cuts off Kyrgyzstan’s entire crypto sector in latest Russia sanctions package", "published": "Thu, 17 Dec 2026 16:09:17 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ukraine raises $7.7 million for war effort with first-ever sale of seized crypto", "published": "Wed, 16 Dec 2026 17:53:34 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what happened in crypto today", 
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 10/100"}
- **Графики:** {"direction": "SHORT", "price": 55.72, "rsi": 33.39253996447597, "atr": 0.6742857142857152}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 10/100", "Машина времени не показывает достаточного преимущества"]}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 10/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 10/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 4, "headlines": [{"title": "Crypto for Advisors: Payments, trust and AI: the year in digital assets", "published": "Thu, 17 Dec 2026 16:11:38 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "EU cuts off Kyrgyzstan’s entire crypto sector in latest Russia sanctions package", "published": "Thu, 17 Dec 2026 16:09:17 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ukraine raises $7.7 million for war effort with first-ever sale of seized crypto", "published": "Wed, 16 Dec 2026 17:53:34 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what happened in crypto today", 
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 10/100"}
- **Графики:** {"direction": "SHORT", "price": 433.18, "rsi": 34.29310902620516, "atr": 4.092142857142859}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 10/100"]}

### XRP-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "XRP-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 0.7629, "atr": 0.009371428571428595, "rsi": 44.931163954943685, "candle_ts": 1797573600000}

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
