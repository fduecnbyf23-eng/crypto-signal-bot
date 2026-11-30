# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-30T21:11:32.871951+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BTC-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 58311.0, "atr": 580.1071428571439, "rsi": 25.260475016804875, "candle_ts": 1796068800000}

### ETH-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Anthropic's Claude discovers major cryptography breakthrough, but researchers say Bitcoin and Ethereum are safe", "published": "Mon, 30 Nov 2026 20:38:01 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outbo
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 1640.24, "rsi": 32.08668005354765, "atr": 17.950714285714266}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 19/100"]}

### SOL-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Anthropic's Claude discovers major cryptography breakthrough, but researchers say Bitcoin and Ethereum are safe", "published": "Mon, 30 Nov 2026 20:38:01 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outb
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 71.14, "rsi": 36.45621181262734, "atr": 0.7185714285714278}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 19/100", "Машина времени не показывает достаточного преимущества"]}

### BNB-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BNB-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 547.63, "atr": 3.9857142857142827, "rsi": 31.859099804305288, "candle_ts": 1796068800000}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Anthropic's Claude discovers major cryptography breakthrough, but researchers say Bitcoin and Ethereum are safe", "published": "Mon, 30 Nov 2026 20:38:01 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outb
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 0.9331, "rsi": 32.72727272727268, "atr": 0.008935714285714269}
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
