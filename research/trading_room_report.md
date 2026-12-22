# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-22T04:13:45.918461+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Экстремальный страх: 12/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Экстремальный страх: 12/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "negative", "score": -3, "headlines": [{"title": "Bitcoin developers propose new ways to protect BTC without retiring existing security", "published": "Mon, 21 Dec 2026 13:59:30 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Coinbase CEO says crypto’s speculative token era is over. Industry leaders largely agree.", "published": "Mon, 21 Dec 2026 12:02:08 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Live updates: Bitcoin is heading for its first-ever back-to-back annual loss", "published": "Mon, 21 Dec 2026 10:02:30 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin is again st
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 12/100"}
- **Графики:** {"direction": "LONG", "price": 45850.0, "rsi": 66.36645088657465, "atr": 378.4500000000007}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Экстремальный страх: 12/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 12/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 12/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Tom Lee says Bitmine is done buying ether after amassing 5% of its supply", "published": "Mon, 21 Dec 2026 16:45:59 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ethereum plans to suspend security penalty over quantum attack concerns", "published": "Mon, 21 Dec 2026 12:49:28 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Coinbase CEO says crypto’s speculative token era is over. Industry leaders largely agree.", "published": "Mon, 21 Dec 2026 12:02:08 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "U.S. Senate confirms SEC, CFTC nominee
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 12/100"}
- **Графики:** {"direction": "LONG", "price": 1506.47, "rsi": 60.15847468119354, "atr": 13.812857142857101}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 12/100", "Машина времени не показывает достаточного преимущества"]}

### SOL-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "SOL-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 58.18, "atr": 0.5221428571428568, "rsi": 56.49122807017536, "candle_ts": 1797908400000}

### BNB-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BNB-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 446.63, "atr": 2.867857142857141, "rsi": 69.93689041881797, "candle_ts": 1797908400000}

### XRP-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "XRP-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 0.7568, "atr": 0.005764285714285698, "rsi": 54.103343465045675, "candle_ts": 1797908400000}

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
