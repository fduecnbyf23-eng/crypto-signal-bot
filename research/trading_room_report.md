# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-30T00:23:39.127308+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: LONG
- Причина: Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Latvia's central bank pushes b
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 59886.7, "rsi": 65.3996167286664, "atr": 629.4785714285717}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1656.13, "atr": 19.361428571428583, "rsi": 63.023238210582086, "candle_ts": 1795993200000}

### SOL-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "SOL-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 71.4, "atr": 0.8699999999999994, "rsi": 63.48484848484845, "candle_ts": 1795993200000}

### BNB-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLF
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 554.65, "rsi": 64.83372610631062, "atr": 5.011428571428577}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "XRP-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 0.9395, "atr": 0.009964285714285719, "rsi": 62.84953395472705, "candle_ts": 1795993200000}

## Виртуальные счета

### Baseline costs
- Закрытые сделки: 0 | прибыльные: 0 | убыточные: 0
- Реализованный PnL: +0.0000 USDT
- Открытые позиции: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

### Stress costs
- Закрытые сделки: 0 | прибыльные: 0 | убыточные: 0
- Реализованный PnL: +0.0000 USDT
- Открытые позиции: 0
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

## Важные ограничения
- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.
- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.
- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.
- Два сценария издержек — отдельные счета; их нельзя складывать.
- Результаты симуляции не являются финансовой рекомендацией.
