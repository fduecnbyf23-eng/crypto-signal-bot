# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-11-30T17:01:58.137118+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BTC-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 58943.4, "atr": 540.8000000000009, "rsi": 24.684243218993785, "candle_ts": 1796054400000}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1635.67, "atr": 17.90499999999999, "rsi": 30.893103082953843, "candle_ts": 1796054400000}

### SOL-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves 
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 70.92, "rsi": 38.82352941176484, "atr": 0.6928571428571431}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 19/100"]}

### BNB-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's crypto pivot shows sanctions work as evasion networks evolve, Latvia FIU says", "published": "Sun, 29 Nov 2026 22:37:00 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Prediction market court moves w
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 551.95, "rsi": 34.696691176470225, "atr": 4.0021428571428554}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 19/100"]}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Позитивный новостной фон против SHORT; Очень высокий страх: 19/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "positive", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Позитивный новостной фон против SHORT; Очень высокий страх: 19/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "positive", "score": 1, "headlines": [{"title": "Crypto powers daily payments across Latin America, frequently without users knowing", "published": "Mon, 30 Nov 2026 15:08:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. jobs, Strategy exits MSCI, Nasdaq extends hours: Crypto Week Ahead", "published": "Mon, 30 Nov 2026 09:59:46 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ripple's lending system wins enough votes to bring interest payments to XRP Ledger", "published": "Mon, 30 Nov 2026 05:13:26 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia's crypto pivot shows sancti
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 19/100"}
- **Графики:** {"direction": "SHORT", "price": 0.929, "rsi": 38.83333333333339, "atr": 0.009028571428571417}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Позитивный новостной фон против SHORT", "Очень высокий страх: 19/100"]}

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
