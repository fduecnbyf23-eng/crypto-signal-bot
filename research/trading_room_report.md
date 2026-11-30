# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-30T18:08:37.897177+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BTC-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 58913.4, "atr": 557.4357142857152, "rsi": 23.775235995314503, "candle_ts": 1796058000000}

### ETH-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's cry
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 1638.57, "rsi": 34.86769845232163, "atr": 17.889999999999986}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 19/100"]}

### SOL-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's cr
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 70.74, "rsi": 38.242280285035676, "atr": 0.7028571428571431}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 19/100", "Машина времени не показывает достаточного преимущества"]}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's cry
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 550.59, "rsi": 36.3921217547002, "atr": 4.01571428571428}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 19/100", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ripple's le
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 0.9261, "rsi": 37.69100169779283, "atr": 0.00898571428571428}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 19/100"]}

## Виртуальные счета

### Baseline costs
- Закрытые сделки: 1 | прибыльные: 0 | убыточные: 1
- Реализованный PnL: -1.6163 USDT
- Открытые позиции: 0
- ИТОГ: 998.38 USDT (девятьсот девяносто восемь долларов и 38 центов)

### Stress costs
- Закрытые сделки: 1 | прибыльные: 0 | убыточные: 1
- Реализованный PnL: -1.7751 USDT
- Открытые позиции: 0
- ИТОГ: 998.22 USDT (девятьсот девяносто восемь долларов и 22 центов)

## Важные ограничения
- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.
- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.
- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.
- Два сценария издержек — отдельные счета; их нельзя складывать.
- Результаты симуляции не являются финансовой рекомендацией.
