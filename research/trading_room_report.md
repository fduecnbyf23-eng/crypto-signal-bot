# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-30T23:29:40.757649+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Anthropic's Claude discovers major cryptography breakthrough, but researchers say Bitcoin and Ethereum are safe", "published": "Mon, 30 Nov 2026 20:38:01 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Quantum-resistant signatures for bitcoin wallets proposed by Localhost", "published": "Mon, 30 Nov 2026 17:02:15 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 59613.8, "rsi": 47.191784187509235, "atr": 605.3571428571433}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 19/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1660.69, "atr": 19.112857142857106, "rsi": 50.77355836849514, "candle_ts": 1796076000000}

### SOL-USDT — OPENED_VIRTUALLY
- Направление: LONG
- Причина: Все обязательные проверки пройдены
- **Шеф:** {"decision": "APPROVE_PAPER", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "OK", "Графики": "LONG", "Скептик": "NO_BLOCK"}, "reason": "Все обязательные проверки пройдены"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Anthropic's Claude discovers major cryptography breakthrough, but researchers say Bitcoin and Ethereum are safe", "published": "Mon, 30 Nov 2026 20:38:01 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outbo
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 72.44, "rsi": 52.9513888888889, "atr": 0.7649999999999986}
- **Скептик:** {"verdict": "NO_BLOCK", "objections": ["Критических возражений по заданным правилам не найдено"]}

### BNB-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BNB-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 554.2, "atr": 4.104999999999994, "rsi": 52.51695822920401, "candle_ts": 1796076000000}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Слабый технический балл; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Слабый технический балл; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 2}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Anthropic's Claude discovers major cryptography breakthrough, but researchers say Bitcoin and Ethereum are safe", "published": "Mon, 30 Nov 2026 20:38:01 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-backed World Liberty cut $112 million in debt while other crypto lenders struggled to withdraw cash", "published": "Mon, 30 Nov 2026 16:50:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outbo
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 0.9429, "rsi": 50.589970501474944, "atr": 0.009399999999999988}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Слабый технический балл", "Машина времени не показывает достаточного преимущества"]}

## Виртуальные счета

### Baseline costs
- Закрытые сделки: 1 | прибыльные: 0 | убыточные: 1
- Реализованный PnL: -1.6163 USDT
- Открытые позиции: 1
- ИТОГ: 998.38 USDT (девятьсот девяносто восемь долларов и 38 центов)

### Stress costs
- Закрытые сделки: 1 | прибыльные: 0 | убыточные: 1
- Реализованный PnL: -1.7751 USDT
- Открытые позиции: 1
- ИТОГ: 998.22 USDT (девятьсот девяносто восемь долларов и 22 центов)

## Важные ограничения
- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.
- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.
- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.
- Два сценария издержек — отдельные счета; их нельзя складывать.
- Результаты симуляции не являются финансовой рекомендацией.
