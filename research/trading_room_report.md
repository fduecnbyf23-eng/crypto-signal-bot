# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-31T03:00:35.921475+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BTC-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 51017.0, "atr": 589.9000000000004, "rsi": 75.71582868604929, "candle_ts": 1798682400000}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1649.43, "atr": 20.562142857142867, "rsi": 77.04880644670823, "candle_ts": 1798682400000}

### SOL-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -3, "headlines": [{"title": "Coinbase says Solana deposit bug behind $87.5 million hack of corporate funds", "published": "Wed, 30 Dec 2026 15:11:40 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto Long & Short: 10 crypto predictions for 2027 and a report card for 2026", "published": "Wed, 30 Dec 2026 15:00:53 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto exchanges warn European users of trading, withdrawal restrictions as tax deadline looms", "published": "Wed, 30 Dec 2026 11:55:26 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "South Korea blocks N
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 61.49, "rsi": 59.65811965811968, "atr": 0.7599999999999996}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG"]}

### BNB-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BNB-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 473.73, "atr": 4.094999999999991, "rsi": 73.4649122807019, "candle_ts": 1798682400000}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Crypto Long & Short: 10 crypto predictions for 2027 and a report card for 2026", "published": "Wed, 30 Dec 2026 15:00:53 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto exchanges warn European users of trading, withdrawal restrictions as tax deadline looms", "published": "Wed, 30 Dec 2026 11:55:26 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "South Korea blocks Naver’s $11.3 billion takeover of crypto exchange Upbit’s parent", "published": "Wed, 30 Dec 2026 10:15:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "GitHub user as
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 0.77, "rsi": 64.04715127701382, "atr": 0.007914285714285707}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG"]}

## Виртуальные счета

### Baseline costs
- Закрытые сделки: 3 | прибыльные: 0 | убыточные: 3
- Реализованный PnL: -4.2877 USDT
- Открытые позиции: 0
- ИТОГ: 995.71 USDT (девятьсот девяносто пять долларов и 71 центов)

### Stress costs
- Закрытые сделки: 3 | прибыльные: 0 | убыточные: 3
- Реализованный PnL: -4.7638 USDT
- Открытые позиции: 0
- ИТОГ: 995.24 USDT (девятьсот девяносто пять долларов и 24 центов)

## Важные ограничения
- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.
- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.
- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.
- Два сценария издержек — отдельные счета; их нельзя складывать.
- Результаты симуляции не являются финансовой рекомендацией.
