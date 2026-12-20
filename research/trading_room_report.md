# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-20T22:12:57.211114+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 5, "headlines": [{"title": "Tether says it can put more money behind USDT after risky bitcoin, gold bets revive scrutiny", "published": "Sat, 19 Dec 2026 13:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin tops $47,000 after 6% jump as crypto rally wipes out $313 millon in BTC, ETH shorts", "published": "Sat, 19 Dec 2026 12:39:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin’s year in summary: More pain, less gain", "published": "Fri, 18 Dec 2026 12:22:40 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Live updates: Bitcoin pulls off worst le
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 13/100"}
- **Графики:** {"direction": "SHORT", "price": 46456.1, "rsi": 47.45493450914279, "atr": 408.2000000000007}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 13/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1536.98, "atr": 16.06428571428569, "rsi": 43.75998579797625, "candle_ts": 1797800400000}

### SOL-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "SOL-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 59.49, "atr": 0.63, "rsi": 47.58771929824563, "candle_ts": 1797800400000}

### BNB-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BNB-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 451.28, "atr": 3.382857142857148, "rsi": 49.89587671803413, "candle_ts": 1797800400000}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 3, "headlines": [{"title": "Bitcoin tops $47,000 after 6% jump as crypto rally wipes out $313 millon in BTC, ETH shorts", "published": "Sat, 19 Dec 2026 12:39:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Advisors: Payments, trust and AI: the year in digital assets", "published": "Thu, 17 Dec 2026 16:11:38 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "EU cuts off Kyrgyzstan’s entire crypto sector in latest Russia sanctions package", "published": "Thu, 17 Dec 2026 16:09:17 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Here’s what happened in cryp
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 13/100"}
- **Графики:** {"direction": "SHORT", "price": 0.7798, "rsi": 45.224171539961, "atr": 0.007257142857142835}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 13/100", "Машина времени не показывает достаточного преимущества"]}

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
