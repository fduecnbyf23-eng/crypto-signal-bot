# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-29T15:38:02.644656+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

В этом цикле нет новых торговых кандидатов. Ниже показаны последние сохранённые решения.
### BTC-USDT — NO_TRADE
- Направление: —
- Причина: Сигнал устарел или время котировки некорректно

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1654.03, "atr": 14.656428571428608, "rsi": 53.25227362593906, "candle_ts": 1795957200000}

### SOL-USDT — NO_TRADE
- Направление: —
- Причина: Сигнал устарел или время котировки некорректно

### BNB-USDT — NO_TRADE
- Направление: —
- Причина: Сигнал устарел или время котировки некорректно

### XRP-USDT — NO_TRADE
- Направление: —
- Причина: Сигнал устарел или время котировки некорректно

### BTC-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Latvia's central bank pushes back on bitcoin reserve plans, takes cautious line on tokenization", "published": "Sat, 28 Nov 2026 19:06:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin not delivering: The bear market has digital asset veteran questioning BTC's value", "published": "Sat, 28 Nov 2026 13:02:18 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin 'death cross' is comi
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 59903.5, "rsi": 60.834255016590205, "atr": 451.91428571428645}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Tether adds $10 million in Bitdeer stock after holding through an 87% drop", "published": "Sat, 28 Nov 2026 16:01:54 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Getting it back can take years.", "published": "Fri, 27 Nov 2026 10:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ethereum's much-awaited Glamsterdam upgrade cleared for Decembe
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 1657.3, "rsi": 57.72772772772761, "atr": 15.130714285714314}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### SOL-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 11/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 11/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Getting it back can take years.", "published": "Fri, 27 Nov 2026 10:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Advisors: Four questions to ask before trusting a crypto exchange", "published": "Thu, 26 Nov 2026 15:42:43 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Spain gives anti-laundering unit power to freeze crypto account
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 71.91, "rsi": 67.14876033057837, "atr": 0.710714285714286}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 11/100"]}

### BNB-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Getting it back can take years.", "published": "Fri, 27 Nov 2026 10:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Advisors: Four questions to ask before trusting a crypto exchange", "published": "Thu, 26 Nov 2026 15:42:43 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Spain gives anti-laundering unit power to freeze crypto accou
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 553.01, "rsi": 53.72460496614, "atr": 3.5585714285714403}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Getting it back can take years.", "published": "Fri, 27 Nov 2026 10:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ripple's lending plan moves closer to tapping XRP Ledger's $800 million in stablecoins", "published": "Fri, 27 Nov 2026 05:06:32 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Advisors: Four questions to ask before tru
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 0.9442, "rsi": 55.95026642984016, "atr": 0.007614285714285717}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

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
