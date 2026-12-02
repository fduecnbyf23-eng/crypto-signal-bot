# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-02T04:22:54.391466+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 12/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 12/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Las Vegas fraudster gets 12 years in prison for $24 million fake AI crypto mining scheme", "published": "Tue, 01 Dec 2026 14:05:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Ethereum researcher says Anthropic's AI finding vindicates Bitcoin's bet on hashes", "published": "Tue, 01 Dec 2026 12:55:42 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Live updates: Bitcoin rises to $60,000 in tepid bounce after November tumble", "published": "Tue, 01 Dec 2026 12:51:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin investor’s Caribb
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 12/100"}
- **Графики:** {"direction": "SHORT", "price": 60140.8, "rsi": 36.06817141448642, "atr": 503.7785714285705}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 12/100", "Машина времени не показывает достаточного преимущества"]}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1665.05, "atr": 15.522857142857138, "rsi": 24.86472558618911, "candle_ts": 1796180400000}

### SOL-USDT — NO_TRADE_ALREADY_OPEN
- Направление: —
- Причина: Уже есть открытая виртуальная позиция в одном из сценариев

### BNB-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "BNB-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 565.54, "atr": 4.959285714285694, "rsi": 55.75856443719411, "candle_ts": 1796180400000}

### XRP-USDT — REJECT
- Направление: SHORT
- Причина: Очень высокий страх: 12/100; Машина времени не показывает достаточного преимущества
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "SHORT", "Скептик": "BLOCK"}, "reason": "Очень высокий страх: 12/100; Машина времени не показывает достаточного преимущества"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена ниже EMA50, MACD ниже сигнальной линии, RSI в рабочем диапазоне", "score": 3}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Las Vegas fraudster gets 12 years in prison for $24 million fake AI crypto mining scheme", "published": "Tue, 01 Dec 2026 14:05:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin investor’s Caribbean enclave would allow only crypto-focused banks", "published": "Tue, 01 Dec 2026 12:29:12 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia blocks crypto purchases by investors from 'unfriendly' countries for six months", "published": "Tue, 01 Dec 2026 10:46:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "WisdomTree wins UK re
- **Настроение:** {"status": "CAUTION", "note": "Очень высокий страх: 12/100"}
- **Графики:** {"direction": "SHORT", "price": 0.95, "rsi": 43.58974358974363, "atr": 0.007942857142857132}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Очень высокий страх: 12/100", "Машина времени не показывает достаточного преимущества"]}

## Виртуальные счета

### Baseline costs
- Закрытые сделки: 1 | прибыльные: 0 | убыточные: 1
- Реализованный PnL: -1.6163 USDT
- Открытые позиции: 1
- ИТОГ: 998.38 USDT (девятьсот девяносто восемь долларов и 38 центов)

### Stress costs
- Закрытые сделки: 1 | прибыльные: 0 | убыточные: 1
- Реализованный PnL: -1.7751 USDT
- Открытые позиции: 1
- ИТОГ: 998.22 USDT (девятьсот девяносто восемь долларов и 22 центов)

## Важные ограничения
- Если данные недоступны, система не выдумывает сигнал и не открывает сделку.
- Машина времени использует только последние 60 часовых доходностей и не знает будущих событий.
- Стоп может быть исполнен хуже расчётной цены; 1% — плановый лимит, не гарантия фактического максимального убытка.
- Два сценария издержек — отдельные счета; их нельзя складывать.
- Результаты симуляции не являются финансовой рекомендацией.
