# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-30T08:27:46.629270+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Bitcoin climbs back above $60,000 as AI rebound lifts Asian stocks", "published": "Mon, 30 Nov 2026 04:15:23 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 59510.0, "rsi": 45.529008579831334, "atr": 612.7928571428565}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 19/100"]}

### ETH-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Tether adds $10 million in Bi
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 1659.62, "rsi": 52.6512576478586, "atr": 18.86500000000001}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Машина времени не показывает достаточного преимущества"]}

### SOL-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "SOL-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 71.76, "atr": 0.8221428571428575, "rsi": 47.378640776699065, "candle_ts": 1796022000000}

### BNB-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors swirl over AI breakthroughs in encryption", "published": "Sun, 29 Nov 2026 18:27:05 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Trump-linked crypto token WLF
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 553.11, "rsi": 51.264431006047225, "atr": 5.159285714285708}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "OK", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Ripple's lending system wins enough votes to bring interest payments to XRP Ledger", "published": "Mon, 30 Nov 2026 05:13:26 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group 
- **Настроение:** {"status": "OK", "note": "Extreme Fear: 19/100"}
- **Графики:** {"direction": "LONG", "price": 0.9412, "rsi": 49.18300653594771, "atr": 0.010099999999999998}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Машина времени не показывает достаточного преимущества"]}

## Виртуальные счета

### Baseline costs
- Закрытые сделки: 1 | прибыльные: 0 | убыточные: 1
- Реализованный PnL: -1.6163 USDT
- Открытые позиции: 0
- ИТОГ: 998.38 USDT (девятьсот девяносто восемь долларов и 38 центов)

### Stress costs
- Закрытые сделки: 1 | прибыльные: 0 | убыточные: 1
- Реализованный PnL: -1.7751 USDT
- Открытые позиции: 0
- ИТОГ: 998.22 USDT (девятьсот девяносто восемь долларов и 22 центов)

## Важные ограничения
- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.
- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.
- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.
- Два сценария издержек — отдельные счета; их нельзя складывать.
- Результаты симуляции не являются финансовой рекомендацией.
