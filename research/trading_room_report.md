# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-30T11:08:21.041849+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin drops to $59,000 as AI rebound lifts Asian stocks", "published": "Mon, 30 Nov 2026 04:15:23 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 59737.9, "rsi": 43.16359262229356, "atr": 579.307142857143}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 19/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1665.65, "atr": 18.84500000000001, "rsi": 50.06982156710631, "candle_ts": 1796032800000}

### SOL-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "SOL-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 71.76, "atr": 0.7957142857142857, "rsi": 48.096192384769566, "candle_ts": 1796032800000}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 19/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves will take some time: State of Crypto", "published": "Sun, 29 Nov 2026 22:22:44 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Top cryptographers form review group as rumors
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 553.15, "rsi": 44.061757719714976, "atr": 4.731428571428556}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 19/100", "Машина времени не показывает достаточного преимущества"]}

### XRP-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "XRP-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 0.9438, "atr": 0.010150000000000001, "rsi": 49.21985815602837, "candle_ts": 1796032800000}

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
