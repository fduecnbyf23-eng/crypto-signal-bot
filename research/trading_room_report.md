# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-30T04:07:04.026415+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — OPENED_VIRTUALLY
- Направление: LONG
- Причина: Все обязательные проверки пройдены
- **Шеф:** {"decision": "APPROVE_PAPER", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "OK", "Графики": "LONG", "Скептик": "NO_BLOCK"}, "reason": "Все обязательные проверки пройдены"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Latvia's central bank pushes b
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 60468.0, "rsi": 59.816006408765546, "atr": 595.5357142857143}
- **Скептик:** {"verdict": "NO_BLOCK", "objections": ["Критических возражений по заданным правилам не найдено"]}

### ETH-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether adds $10 million in Bi
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 1676.71, "rsi": 59.1487532244196, "atr": 18.37285714285716}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Машина времени не показывает достаточного преимущества"]}

### SOL-USDT — REJECT
- Направление: LONG
- Причина: Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI 
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 72.01, "rsi": 53.37186897880534, "atr": 0.8207142857142833}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Машина времени не показывает достаточного преимущества"]}

### BNB-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLF
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 558.84, "rsi": 57.51891074130111, "atr": 4.885714285714284}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG"]}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLFI 
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 0.9437, "rsi": 51.833333333333414, "atr": 0.009778571428571423}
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
