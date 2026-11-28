"""Conservative quality gates for the four paper-traded chart patterns.

Scores are transparent rule-based diagnostics, not probabilities.  The
thresholds are initial research defaults and must be evaluated on holdout data.
"""
from __future__ import annotations

from research.chart_pattern_detectors import Candle, Pivot, confirmed_pivots

MIN_QUALITY_SCORE = 70
SELECTED = {"ascending_wedge", "rounding_top", "double_top", "triple_top"}


def _atr(bars: list[Candle], end: int, period: int = 14) -> float:
    start = max(1, end - period + 1)
    values = []
    for i in range(start, end + 1):
        prev, cur = bars[i - 1].close, bars[i]
        values.append(max(cur.high-cur.low, abs(cur.high-prev), abs(cur.low-prev)))
    return sum(values) / len(values) if values else 0.0


def _slope(p1: Pivot, p2: Pivot) -> float:
    return (p2.price - p1.price) / max(1, p2.index - p1.index)


def _select_pivots(bars: list[Candle], pivot_indices: tuple[int, ...]) -> list[Pivot]:
    """Restore the exact ordered pivots, preserving H/L pivots on the same candle."""
    available = confirmed_pivots(bars)
    used: set[int] = set()
    selected: list[Pivot] = []
    for index in pivot_indices:
        match = next((j for j, pivot in enumerate(available)
                      if j not in used and pivot.index == index), None)
        if match is None:
            continue
        used.add(match)
        selected.append(available[match])
    return selected


def _pivot_spacing_ok(pattern: str, pivots: list[Pivot]) -> bool:
    """Apply spacing only to pivot-defined formations, not the arc-based rounding top."""
    if pattern == "rounding_top":
        return True
    if pattern not in {"double_top", "triple_top", "ascending_wedge"} or len(pivots) < 3:
        return False
    gaps = [pivots[i+1].index-pivots[i].index for i in range(len(pivots)-1)]
    if not gaps or min(gaps) < 2 or max(gaps) > 120:
        return False
    same_swing_gaps = [pivots[i+2].index-pivots[i].index
                       for i in range(len(pivots)-2)]
    return bool(same_swing_gaps) and min(same_swing_gaps) >= 5


def evaluate_quality(pattern: str, direction: str, bars: list[Candle],
                     signal_index: int, pivot_indices: tuple[int, ...],
                     boundary: float) -> dict:
    """Return score, accept/reject decision, and human-readable evidence."""
    if pattern not in SELECTED or signal_index >= len(bars) or signal_index < 25:
        return {"score": 0, "accepted": False, "reasons": ["Недостаточно данных или модель не выбрана"]}

    window = bars[:signal_index + 1]
    atr = _atr(window, signal_index)
    if atr <= 0:
        return {"score": 0, "accepted": False, "reasons": ["Не удалось оценить ATR"]}

    pivots = _select_pivots(window, pivot_indices)
    score = 0
    reasons: list[str] = []
    hard_fail: list[str] = []

    # 40 points: pattern-specific geometry and pivot structure.
    geometry = False
    if pattern == "double_top" and len(pivots) == 3:
        a, b, c = pivots
        spread = abs(a.price-c.price) / atr
        depth = (min(a.price,c.price)-b.price) / atr
        geometry = [p.kind for p in pivots] == ["H","L","H"] and spread <= 0.75 and depth >= 0.8
        if geometry:
            score += 40
            reasons.append(f"Два пика близки по высоте ({spread:.2f} ATR), впадина выражена")
        else:
            hard_fail.append("Геометрия двойной вершины не подтверждена")

    elif pattern == "triple_top" and len(pivots) == 5:
        peaks, troughs = [p.price for p in pivots[::2]], [p.price for p in pivots[1::2]]
        spread = (max(peaks)-min(peaks)) / atr
        depth = (sum(peaks)/3 - sum(troughs)/2) / atr
        geometry = [p.kind for p in pivots] == ["H","L","H","L","H"] and spread <= 0.85 and depth >= 0.8
        if geometry:
            score += 40
            reasons.append(f"Три сопоставимых пика (разброс {spread:.2f} ATR)")
        else:
            hard_fail.append("Геометрия тройной вершины не подтверждена")

    elif pattern == "ascending_wedge" and len(pivots) == 4:
        lo1, hi1, lo2, hi2 = pivots
        low_s, high_s = _slope(lo1, lo2), _slope(hi1, hi2)
        convergence = (low_s > high_s > 0 and
                       (hi1.price-lo1.price) > (hi2.price-lo2.price))
        geometry = [p.kind for p in pivots] == ["L","H","L","H"] and convergence
        if geometry:
            score += 40
            reasons.append("Обе границы растут, нижняя граница догоняет верхнюю")
        else:
            hard_fail.append("Границы клина не сходятся или точки не чередуются")

    elif pattern == "rounding_top":
        sample = window[-48:]
        closes = [x.close for x in sample]
        peak_i = max(range(len(closes)), key=closes.__getitem__)
        q = max(5, len(closes)//4)
        left = sum(closes[:q])/q
        middle = sum(closes[q:len(closes)-q]) / max(1, len(closes)-2*q)
        right = sum(closes[-q:])/q
        rise = (middle-left)/atr
        fall = (middle-right)/atr
        central = 0.25 <= peak_i/len(closes) <= 0.75
        geometry = central and rise >= 0.5 and fall >= 0.5 and middle > max(left,right)
        if geometry:
            score += 40
            reasons.append("Есть подъём к центральной вершине и ослабление правой части")
        else:
            hard_fail.append("Нет достаточно выраженной округлой вершины")

    if pattern in {"double_top", "triple_top", "ascending_wedge"} and not geometry and not hard_fail:
        hard_fail.append("Не удалось восстановить опорные точки фигуры")

    # 25 points: breakout quality; reject wick-only or marginal breaks.
    bar = window[signal_index]
    body = abs(bar.close-bar.open)
    span = max(bar.high-bar.low, 1e-12)
    body_ratio = body/span
    distance = ((boundary-bar.close) if direction == "SHORT" else (bar.close-boundary)) / atr
    if distance >= 0.10 and body_ratio >= 0.35:
        score += 25
        reasons.append(f"Пробой закрытием: {distance:.2f} ATR, тело свечи {body_ratio:.0%}")
    else:
        hard_fail.append("Пробой слабый: недостаточное закрытие за границей или маленькое тело")

    # 15 points: relative volume; low-volume breaks are rejected.
    vols = [x.volume for x in window[max(0, signal_index-20):signal_index] if x.volume > 0]
    vol_ratio = bar.volume / (sum(vols)/len(vols)) if vols and bar.volume > 0 else None
    if vol_ratio is None:
        reasons.append("Объём недоступен: баллы за объём не начислены")
    elif vol_ratio >= 1.20:
        score += 15
        reasons.append(f"Объём пробоя {vol_ratio:.2f} от среднего")
    elif vol_ratio >= 0.70:
        score += 8
        reasons.append(f"Объём пробоя {vol_ratio:.2f} от среднего")
    elif vol_ratio >= 0.25:
        score += 2 if vol_ratio < 0.40 else 4
        reasons.append(f"Объём ниже среднего ({vol_ratio:.2f}); качество снижено, но не отказ автоматически")
    else:
        hard_fail.append(f"Критически низкий объём пробоя ({vol_ratio:.2f} от среднего)")

    # 10 points: reversal context; top patterns should follow a prior rise.
    prior = window[max(0, signal_index-20):signal_index-1]
    prior_change = None
    if len(prior) >= 10:
        prior_change = (prior[-1].close-prior[0].close)/atr
        if prior_change >= 0.5:
            score += 10
            reasons.append(f"Перед вершиной был восходящий участок ({prior_change:.2f} ATR)")
        elif prior_change >= 0:
            score += 5
            reasons.append("Перед вершиной был слабый восходящий участок")
        else:
            reasons.append("Предшествующего восходящего тренда нет")
    else:
        reasons.append("Недостаточно данных для оценки предшествующего тренда")

    # A top is a reversal formation: without a measurable prior rise, the
    # pattern name is not supported, even if breakout/volume inflate the score.
    if pattern in {"double_top", "triple_top", "rounding_top"}:
        if prior_change is None or prior_change < 0.5:
            hard_fail.append(
                "Для разворотной вершины не подтверждён предшествующий восходящий тренд"
            )

    # 10 points: spacing for pivot-defined patterns. Rounding tops are arc-based.
    if pattern != "rounding_top":
        if _pivot_spacing_ok(pattern, pivots):
            score += 10
            reasons.append("Расстояния между опорными точками соответствуют типу фигуры")
        else:
            hard_fail.append("Опорные точки расположены слишком близко или далеко")

    accepted = not hard_fail and score >= MIN_QUALITY_SCORE
    reasons.append(f"Оценка качества: {score}/100 (порог {MIN_QUALITY_SCORE})")
    if hard_fail:
        reasons.extend("Отклонено: " + x for x in hard_fail)
    elif not accepted:
        reasons.append("Отклонено: оценка ниже порога")
    return {"score": score, "accepted": accepted, "reasons": reasons,
            "volume_ratio": vol_ratio}
