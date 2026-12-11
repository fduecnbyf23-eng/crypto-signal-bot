# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-11T01:22:14.100122+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 5/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 5/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Wave of U.S. rules coming for crypto, prediction markets in 2027, despite legislative gap", "published": "Thu, 10 Dec 2026 20:05:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto has more blockchains than it can pay for. 2027 might close more of them", "published": "Thu, 10 Dec 2026 19:55:57 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "How the Trump family's crypto venture became lender, borrower and depositor all at once", "published": "Thu, 10 Dec 2026 18:01:59 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin’s 2026 
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 5/100"}
- **Графики:** {"direction": "SHORT", "price": 47347.8, "rsi": 40.43825377951423, "atr": 537.5857142857141}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 5/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 5/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 5/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Wave of U.S. rules coming for crypto, prediction markets in 2027, despite legislative gap", "published": "Thu, 10 Dec 2026 20:05:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto has more blockchains than it can pay for. 2027 might close more of them", "published": "Thu, 10 Dec 2026 19:55:57 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "How the Trump family's crypto venture became lender, borrower and depositor all at once", "published": "Thu, 10 Dec 2026 18:01:59 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Adviso
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 5/100"}
- **Графики:** {"direction": "SHORT", "price": 1461.35, "rsi": 47.68613850655685, "atr": 16.810000000000027}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 5/100", "Машина времени не показывает достаточного преимущества"]}

### SOL-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 5/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 5/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Wave of U.S. rules coming for crypto, prediction markets in 2027, despite legislative gap", "published": "Thu, 10 Dec 2026 20:05:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto has more blockchains than it can pay for. 2027 might close more of them", "published": "Thu, 10 Dec 2026 19:55:57 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "How the Trump family's crypto venture became lender, borrower and depositor all at once", "published": "Thu, 10 Dec 2026 18:01:59 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Adviso
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 5/100"}
- **Графики:** {"direction": "SHORT", "price": 58.59, "rsi": 37.08920187793429, "atr": 0.7078571428571416}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 5/100"]}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 5/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 5/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Wave of U.S. rules coming for crypto, prediction markets in 2027, despite legislative gap", "published": "Thu, 10 Dec 2026 20:05:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto has more blockchains than it can pay for. 2027 might close more of them", "published": "Thu, 10 Dec 2026 19:55:57 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "How the Trump family's crypto venture became lender, borrower and depositor all at once", "published": "Thu, 10 Dec 2026 18:01:59 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Adviso
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 5/100"}
- **Графики:** {"direction": "SHORT", "price": 444.93, "rsi": 48.34550923936389, "atr": 4.157142857142857}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 5/100", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 5/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 5/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Wave of U.S. rules coming for crypto, prediction markets in 2027, despite legislative gap", "published": "Thu, 10 Dec 2026 20:05:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto has more blockchains than it can pay for. 2027 might close more of them", "published": "Thu, 10 Dec 2026 19:55:57 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "How the Trump family's crypto venture became lender, borrower and depositor all at once", "published": "Thu, 10 Dec 2026 18:01:59 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Adviso
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 5/100"}
- **Графики:** {"direction": "SHORT", "price": 0.7844, "rsi": 35.55093555093541, "atr": 0.008178571428571424}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 5/100"]}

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
