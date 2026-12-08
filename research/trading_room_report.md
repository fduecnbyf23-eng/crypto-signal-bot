# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-08T20:10:12.811801+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BTC-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 47682.5, "atr": 562.3285714285713, "rsi": 51.7074440395627, "candle_ts": 1796756400000}

### ETH-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 7/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 7/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Crypto’s Wild West lending era is ending as Wall Street-style risk managers take over in 2027", "published": "Tue, 08 Dec 2026 18:29:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. finalizes 401(k) rule allowing crypto in retirement plans, even as market slides", "published": "Tue, 08 Dec 2026 17:07:13 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. SEC pushes framework for broker-dealers handling tokenized assets, non-security crypto", "published": "Tue, 08 Dec 2026 15:52:56 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 7/100"}
- **Графики:** {"direction": "SHORT", "price": 1439.07, "rsi": 43.812350564762156, "atr": 16.530714285714307}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 7/100", "Машина времени не показывает достаточного преимущества"]}

### SOL-USDT — REJECT
- Направление: LONG
- Причина: Слабый технический балл; Негативный новостной фон против LONG; Экстремальный страх: 7/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Слабый технический балл; Негативный новостной фон против LONG; Экстремальный страх: 7/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 2}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Crypto’s Wild West lending era is ending as Wall Street-style risk managers take over in 2027", "published": "Tue, 08 Dec 2026 18:29:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. finalizes 401(k) rule allowing crypto in retirement plans, even as market slides", "published": "Tue, 08 Dec 2026 17:07:13 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. SEC pushes framework for broker-dealers handling tokenized assets, non-security crypto", "published": "Tue, 08 Dec 2026 15:52:56 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 7/100"}
- **Графики:** {"direction": "LONG", "price": 60.26, "rsi": 51.10294117647063, "atr": 0.7585714285714279}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Слабый технический балл", "Негативный новостной фон против LONG", "Экстремальный страх: 7/100"]}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 7/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 7/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Crypto’s Wild West lending era is ending as Wall Street-style risk managers take over in 2027", "published": "Tue, 08 Dec 2026 18:29:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. finalizes 401(k) rule allowing crypto in retirement plans, even as market slides", "published": "Tue, 08 Dec 2026 17:07:13 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. SEC pushes framework for broker-dealers handling tokenized assets, non-security crypto", "published": "Tue, 08 Dec 2026 15:52:56 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 7/100"}
- **Графики:** {"direction": "SHORT", "price": 448.1, "rsi": 40.01947419668933, "atr": 4.13285714285714}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 7/100", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "XRP-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 0.7953, "atr": 0.0082857142857143, "rsi": 50.18939393939392, "candle_ts": 1796756400000}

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
