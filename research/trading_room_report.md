# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-27T20:08:19.159791+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BTC-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 50200.9, "atr": 352.80714285714413, "rsi": 72.92774929877196, "candle_ts": 1798398000000}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1607.61, "atr": 12.966428571428569, "rsi": 68.19383259911879, "candle_ts": 1798398000000}

### SOL-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "SOL-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 61.11, "atr": 0.4607142857142854, "rsi": 71.42857142857147, "candle_ts": 1798398000000}

### BNB-USDT — OPENED_VIRTUALLY
- Направление: LONG
- Причина: Все обязательные проверки пройдены
- **Шеф:** {"decision": "APPROVE_PAPER", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "OK", "Графики": "LONG", "Скептик": "NO_BLOCK"}, "reason": "Все обязательные проверки пройдены"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "How to talk to journalists: State of Crypto", "published": "Sun, 27 Dec 2026 19:30:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "The SEC is breaking down the barriers between Wall Street and crypto", "published": "Fri, 25 Dec 2026 13:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "The $10B question: Where is crypto safe after 2026?", "published": "Sun, 27 Dec 2026 18:00:00 +0000", "source": "https://cointelegraph.com/rss"}, {"title": "US crypto regulation: The year in review and what’s at stake in 2027", "published": "Sat, 26 Dec 2026 18:00:00 +0000", "source"
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 16/100"}
- **Графики:** {"direction": "LONG", "price": 470.82, "rsi": 65.74074074074079, "atr": 2.5600000000000103}
- **Скептик:** {"verdict": "NO_BLOCK", "objections": ["Критических возражений по заданным правилам не найдено"]}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "How to talk to journalists: State of Crypto", "published": "Sun, 27 Dec 2026 19:30:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "The SEC is breaking down the barriers between Wall Street and crypto", "published": "Fri, 25 Dec 2026 13:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ripple brings forward XRP’s quantum security upgrade with March 2027 vote target", "published": "Fri, 25 Dec 2026 11:30:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "The $10B question: Where is crypto safe after 2026?", "published": "Sun, 27 Dec 
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 16/100"}
- **Графики:** {"direction": "LONG", "price": 0.8054, "rsi": 55.90062111801235, "atr": 0.005650000000000004}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Машина времени не показывает достаточного преимущества"]}

## Виртуальные счета

### Baseline costs
- Закрытые сделки: 2 | прибыльные: 0 | убыточные: 2
- Реализованный PnL: -3.3362 USDT
- Открытые позиции: 1
- ИТОГ: 996.66 USDT (девятьсот девяносто шесть долларов и 66 центов)

### Stress costs
- Закрытые сделки: 2 | прибыльные: 0 | убыточные: 2
- Реализованный PnL: -3.6535 USDT
- Открытые позиции: 1
- ИТОГ: 996.35 USDT (девятьсот девяносто шесть долларов и 35 центов)

## Важные ограничения
- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.
- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.
- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.
- Два сценария издержек — отдельные счета; их нельзя складывать.
- Результаты симуляции не являются финансовой рекомендацией.
