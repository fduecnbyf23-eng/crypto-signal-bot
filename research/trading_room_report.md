# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-03T04:07:54.606593+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Crypto prime broker FalconX weighs capital raise ahead of potential U.S. listing", "published": "Wed, 02 Dec 2026 19:48:01 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto Long & Short: Stablecoin supply is flat, but payments are up 45%", "published": "Wed, 02 Dec 2026 16:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "SBI-backed B2C2 wins New York crypto license as it expands on Wall Street", "published": "Wed, 02 Dec 2026 15:36:49 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Why crypto companies are rushing to get nationa
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 13/100"}
- **Графики:** {"direction": "SHORT", "price": 59409.6, "rsi": 42.195391150205765, "atr": 434.8428571428579}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 13/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Crypto prime broker FalconX weighs capital raise ahead of potential U.S. listing", "published": "Wed, 02 Dec 2026 19:48:01 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto Long & Short: Stablecoin supply is flat, but payments are up 45%", "published": "Wed, 02 Dec 2026 16:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "SBI-backed B2C2 wins New York crypto license as it expands on Wall Street", "published": "Wed, 02 Dec 2026 15:36:49 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Why crypto companies are rushing to get natio
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 13/100"}
- **Графики:** {"direction": "SHORT", "price": 1664.86, "rsi": 42.1902874132804, "atr": 14.425714285714305}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 13/100", "Машина времени не показывает достаточного преимущества"]}

### SOL-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Crypto prime broker FalconX weighs capital raise ahead of potential U.S. listing", "published": "Wed, 02 Dec 2026 19:48:01 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto Long & Short: Stablecoin supply is flat, but payments are up 45%", "published": "Wed, 02 Dec 2026 16:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "SBI-backed B2C2 wins New York crypto license as it expands on Wall Street", "published": "Wed, 02 Dec 2026 15:36:49 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Why crypto companies are rushing to get nationa
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 13/100"}
- **Графики:** {"direction": "SHORT", "price": 71.38, "rsi": 38.6233269598471, "atr": 0.6757142857142853}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 13/100", "Машина времени не показывает достаточного преимущества"]}

### BNB-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BNB-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 562.93, "atr": 3.537142857142872, "rsi": 47.460674157303366, "candle_ts": 1796266800000}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 13/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Crypto prime broker FalconX weighs capital raise ahead of potential U.S. listing", "published": "Wed, 02 Dec 2026 19:48:01 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto Long & Short: Stablecoin supply is flat, but payments are up 45%", "published": "Wed, 02 Dec 2026 16:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "SBI-backed B2C2 wins New York crypto license as it expands on Wall Street", "published": "Wed, 02 Dec 2026 15:36:49 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Why crypto companies are rushing to get nationa
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 13/100"}
- **Графики:** {"direction": "SHORT", "price": 0.9319, "rsi": 39.59276018099537, "atr": 0.007357142857142872}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 13/100", "Машина времени не показывает достаточного преимущества"]}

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
