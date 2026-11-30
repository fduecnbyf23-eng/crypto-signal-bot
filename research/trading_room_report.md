# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-30T19:19:36.634829+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BTC-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 58281.9, "atr": 580.2571428571438, "rsi": 20.116014691307612, "candle_ts": 1796061600000}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1628.75, "atr": 18.376428571428555, "rsi": 27.399091152098464, "candle_ts": 1796061600000}

### SOL-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's cr
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 70.39, "rsi": 34.03805496828748, "atr": 0.7171428571428565}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 19/100"]}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's cry
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 546.42, "rsi": 32.481022772672816, "atr": 4.0821428571428555}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 19/100"]}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ripple's le
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 0.9243, "rsi": 35.015772870662445, "atr": 0.009071428571428564}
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
