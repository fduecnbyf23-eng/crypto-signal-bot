# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-29T21:56:46.575159+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

В этом цикле нет новых торговых кандидатов. Ниже показаны последние сохранённые решения.
### BTC-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Latvia's central bank pushes back on bitcoin reserve plans, takes cautious line on tokenization", "published": "Sat, 28 Nov 2026 19:06:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin not delivering: The bear market has digital asset veteran questioning BTC's value", "published": "Sat, 28 Nov 2026 13:02:18 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title":
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 60433.0, "rsi": 61.93451098664359, "atr": 549.5714285714286}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether adds $10 million in Bitdeer stock after holding through an 87% drop", "published": "Sat, 28 Nov 2026 16:01:54 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Gettin
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 1667.51, "rsi": 57.2620173703671, "atr": 17.494285714285734}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### SOL-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Getting it back can take years.", "published": "Fri, 27 Nov 2026 10:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Advisors: Four questions to ask before t
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 72.21, "rsi": 63.16793893129765, "atr": 0.7728571428571424}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### BNB-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Getting it back can take years.", "published": "Fri, 27 Nov 2026 10:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Advisors: Four questions to ask before
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 558.16, "rsi": 58.437595361611194, "atr": 4.275714285714295}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Getting it back can take years.", "published": "Fri, 27 Nov 2026 10:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ripple's lending plan moves closer to tapping XRP L
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 0.9477, "rsi": 60.12965964343608, "atr": 0.008599999999999997}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### BTC-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Latvia's central bank pushes back on bitcoin reserve plans, takes cautious line on tokenization", "published": "Sat, 28 Nov 2026 19:06:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin not delivering: The bear market has digital asset veteran questioning BTC's value", "published": "Sat, 28 Nov 2026 13:02:18 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title":
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 59969.6, "rsi": 60.05378730515154, "atr": 563.7642857142855}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether adds $10 million in Bitdeer stock after holding through an 87% drop", "published": "Sat, 28 Nov 2026 16:01:54 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Gettin
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 1655.51, "rsi": 56.55682011211144, "atr": 17.846428571428582}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### SOL-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Getting it back can take years.", "published": "Fri, 27 Nov 2026 10:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Advisors: Four questions to ask before t
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 71.49, "rsi": 61.07011070110703, "atr": 0.7907142857142843}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### BNB-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Getting it back can take years.", "published": "Fri, 27 Nov 2026 10:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Crypto for Advisors: Four questions to ask before
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 554.13, "rsi": 58.20668693009116, "atr": 4.397857142857155}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Экстремальный страх: 11/100", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 11/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI plunges 50% to record lows", "published": "Sat, 28 Nov 2026 09:32:51 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether can freeze stolen crypto in minutes. Getting it back can take years.", "published": "Fri, 27 Nov 2026 10:00:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ripple's lending plan moves closer to tapping XRP L
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 11/100"}
- **Графики:** {"direction": "LONG", "price": 0.941, "rsi": 59.55056179775275, "atr": 0.008828571428571432}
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
