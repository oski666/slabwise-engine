"""Slab-Meter, sales volume (D194, D409): the newest week whose collection is finished, against the 8 weeks before it.

The collection reads each card and grade again after 1 to 14 days (D297), so the sales of the last two weeks are still
arriving: comparing them with weeks already complete always looked like a fall. A week counts only once it ended
SETTLE_DAYS days before the last recorded sale. Collections no longer refreshed (Cardova, last read on 13 Nov 2026)
stay out, or the weeks they cover would look busier than the ones after."""

SETTLE_DAYS = 14
BASE_WEEKS = 8
STALE_PREFIX = ("cardova:",)


def settled_week(last_day, settle=SETTLE_DAYS):
    """Index of the newest week (days 7w to 7w + 6) that ended at least `settle` days before `last_day`."""
    return int((float(last_day) - settle + 1) // 7) - 1


def volume(counts, last_day, settle=SETTLE_DAYS, base_weeks=BASE_WEEKS):
    """(week, its sales, average of the weeks before, ratio) from {week: sales}; ratio 1 when there is no history."""
    w = settled_week(last_day, settle)
    before = [float(counts.get(k, 0)) for k in range(w - base_weeks, w)]
    now, base = float(counts.get(w, 0)), sum(before) / base_weeks
    return w, now, base, (now / base if base else 1.0)


def rescore(meter, now, base, ratio, week_from, week_to):
    """The Slab-Meter of the builder with this volume; score, degrees and state follow the rules of METHOD §8b."""
    parts = dict(meter["parts"], volume=round(50 + 50 * max(-1.0, min(1.0, (ratio - 1) / 0.5)), 1))
    score = sum(parts.values()) / len(parts)
    state = "esplode" if score >= 80 else "caldo" if score >= 60 else "tiepido" if score >= 40 else "freddo" if score >= 20 else "gelo"
    return dict(meter, parts=parts, score=round(score, 1), degrees=round(33 + score * 0.09, 1), state=state,
                sales_week=int(now), sales_avg8=round(base, 1), week_from=week_from, week_to=week_to)
