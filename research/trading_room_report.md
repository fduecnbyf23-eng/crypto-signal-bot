# Crypto Trading Room AI — виртуальный отчёт

Обновлено UTC: 2026-12-01T14:02:51.627837+00:00

**Режим:** только виртуальная торговля. Реальные ордера отключены.
**Источники:** публичные рыночные данные OKX; новостные RSS; Alternative.me Fear & Greed.
**Баланс:** 1000.00 USDT на каждый сценарий издержек.
**Риск:** не более 1% баланса по плановому стопу с учётом стрессовых издержек.
**Машина времени:** 10 000 bootstrap-сценариев, а не предсказание будущего.

## Решения шести агентов

### BTC-USDT — REJECT
- Направление: LONG
- Причина: Экстремальный страх: 12/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "neutral", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Экстремальный страх: 12/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "neutral", "score": 0, "headlines": [{"title": "Ethereum researcher says Anthropic's AI finding vindicates Bitcoin's bet on hashes", "published": "Tue, 01 Dec 2026 12:55:42 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Live updates: Bitcoin bounces after disastrous November", "published": "Tue, 01 Dec 2026 12:51:11 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin investor’s Caribbean enclave would allow only crypto-focused banks", "published": "Tue, 01 Dec 2026 12:29:12 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Bitcoin rebound on thin ice as corporate accumulation stalls
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 12/100"}
- **Графики:** {"direction": "LONG", "price": 60618.1, "rsi": 67.3048110537706, "atr": 438.221428571429}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Экстремальный страх: 12/100"]}

### ETH-USDT — NO_TRADE
- Направление: —
- Причина: Условия тренда и импульса не совпали
- **Разведчик:** {"symbol": "ETH-USDT", "direction": "NONE", "score": 0, "reason": "Условия тренда и импульса не совпали", "price": 1704.07, "atr": 15.874285714285715, "rsi": 68.97096583053518, "candle_ts": 1796130000000}

### SOL-USDT — NO_TRADE_ALREADY_OPEN
- Направление: —
- Причина: Уже есть открытая виртуальная позиция в одном из сценариев

### BNB-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Экстремальный страх: 12/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Экстремальный страх: 12/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Bitcoin investor’s Caribbean enclave would allow only crypto-focused banks", "published": "Tue, 01 Dec 2026 12:29:12 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia blocks crypto purchases by investors from 'unfriendly' countries for six months", "published": "Tue, 01 Dec 2026 10:46:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "WisdomTree wins UK regulatory approval to operate as a registered crypto provider", "published": "Tue, 01 Dec 2026 09:56:03 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Anthropic's Claude discovers
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 12/100"}
- **Графики:** {"direction": "LONG", "price": 562.02, "rsi": 63.893188854489175, "atr": 3.587142857142843}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Экстремальный страх: 12/100"]}

### XRP-USDT — REJECT
- Направление: LONG
- Причина: Негативный новостной фон против LONG; Экстремальный страх: 12/100
- **Шеф:** {"decision": "REJECT", "votes": {"Разведчик": "FOUND", "Новости": "negative", "Настроение": "CAUTION", "Графики": "LONG", "Скептик": "BLOCK"}, "reason": "Негативный новостной фон против LONG; Экстремальный страх: 12/100"}
- **Разведчик:** {"verdict": "FOUND", "reason": "Цена выше EMA50, MACD выше сигнальной линии, RSI в рабочем диапазоне", "score": 4}
- **Новости:** {"mood": "negative", "score": -1, "headlines": [{"title": "Bitcoin investor’s Caribbean enclave would allow only crypto-focused banks", "published": "Tue, 01 Dec 2026 12:29:12 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Russia blocks crypto purchases by investors from 'unfriendly' countries for six months", "published": "Tue, 01 Dec 2026 10:46:47 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "WisdomTree wins UK regulatory approval to operate as a registered crypto provider", "published": "Tue, 01 Dec 2026 09:56:03 +0000", "source": "https://www.coindesk.com/arc/outboundfeeds/rss/"}, {"title": "Anthropic's Claude discovers
- **Настроение:** {"status": "CAUTION", "note": "Экстремальный страх: 12/100"}
- **Графики:** {"direction": "LONG", "price": 0.9508, "rsi": 58.546168958742534, "atr": 0.007321428571428566}
- **Скептик:** {"verdict": "BLOCK", "objections": ["Негативный новостной фон против LONG", "Экстремальный страх: 12/100"]}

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
