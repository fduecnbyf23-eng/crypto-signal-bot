# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-30T05:23:48.961945+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — NO_TRADE_ALREADY_OPEN
- Направление: —
- Причина: Уже есть открытая виртуальная позиция в одном из сценариев

### ETH-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether adds $10 million in Bi
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 1679.47, "rsi": 59.27830633410478, "atr": 18.02214285714287}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG"]}

### SOL-USDT — REJECT
- Направление: LONG
- Причина: Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI 
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 71.94, "rsi": 50.10101010101016, "atr": 0.7907142857142843}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Машина времени не показывает достаточного преимущества"]}

### BNB-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLF
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 557.02, "rsi": 54.79965407898536, "atr": 4.929999999999991}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG"]}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Ripple's lending system wins enough votes to bring interest payments to XRP Ledger", "published": "Mon, 30 Nov 2026 05:13:26 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group 
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 0.9437, "rsi": 49.30555555555553, "atr": 0.009407142857142852}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Машина времени не показывает достаточного преимущества"]}

## Виртуальные счета

### Baseline costs
- Закрытые сделки: 0 | прибыльные: 0 | убыточные: 0
- Реализованный PnL: +0.0000 USDT
- Открытые позиции: 1
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

### Stress costs
- Закрытые сделки: 0 | прибыльные: 0 | убыточные: 0
- Реализованный PnL: +0.0000 USDT
- Открытые позиции: 1
- ИТОГ: 1,000.00 USDT (одна тысяча долларов)

## Важные ограничения
- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.
- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.
- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.
- Два сценария издержек — отдельные счета; их нельзя складывать.
- Результаты симуляции не являются финансовой рекомендацией.
