"""Allerta prezzo (D349, protocollo §72): which grades show the warning. It never changes a value.

On a grade when the weekly value (§72b: not a single sale) is more than 3 times (or under a third of) the value 8 weeks earlier,
and the move rests on few sales: at most 5 sales beyond the old level, or more than half of them at auction houses.
Off after 8 calm weeks (at least 5 sales, under 30% between the highest and lowest weekly value).
Below half of the peak it becomes "corsa rientrata" for another 8 weeks.
"""
from datetime import date, timedelta

JUMP = 3.0
WEEKS = 8
FEW = 5
CALM_SALES = 5
CALM_SPREAD = 0.30
AUCTION = "Casa d'aste"
MIN_USD = 100        # §72b: only grades worth at least 100 $ at the start or at the peak


def _d(s):
    return date.fromisoformat(s[:10])


def grade_alert(hist, sales, asof=None):
    """hist: [[date, value, ...], ...] weekly, oldest first; sales: [{date, price, venue}] of this card and grade.
    Returns None or dict(state "on"/"rientrata", since, ref, peak, sales, auctions)."""
    h = [(r[0], r[1]) for r in hist if r[1]]
    if len(h) <= WEEKS:
        return None
    asof = _d(asof or h[-1][0])
    start = asof - timedelta(weeks=WEEKS)                  # §72c: only runs that started in the last 8 weeks, off 8 weeks later
    trig = None
    for i in range(WEEKS, len(h)):
        d1 = _d(h[i][0])
        if d1 < start:
            continue
        ref, d0 = h[i - WEEKS][1], _d(h[i - WEEKS][0])
        hit = [v for v in [h[i][1]] if v / ref > JUMP or v / ref < 1 / JUMP]          # §72b: the value, not a sale
        if not hit:
            continue
        up = max(hit) / ref > JUMP
        beyond = [s for s in sales if d0 < _d(s["date"]) <= d1 and (s["price"] > ref if up else s["price"] < ref)]
        auc = sum(1 for s in beyond if s.get("venue") == AUCTION)
        if not any((s.get("pgen") is None or s["pgen"] >= 0.5) for s in beyond):
            continue                                       # §72c: at least one sale the model believes, beyond the old level
        if len(beyond) <= FEW or auc * 2 > len(beyond):
            trig = dict(i=i, since=h[i][0], ref=round(ref, 2), up=up, sales=len(beyond), auctions=auc)
    if not trig:
        return None
    if max(trig["ref"], max(v for _, v in h[trig["i"]:])) < MIN_USD:
        return None
    after = h[trig["i"]:]
    peak = max(v for _, v in after) if trig["up"] else min(v for _, v in after)
    # calm: the last 8 weeks, at least 5 sales and under 30% spread
    last = [v for d, v in h if _d(d) > asof - timedelta(weeks=WEEKS)]
    n_last = sum(1 for s in sales if _d(s["date"]) > asof - timedelta(weeks=WEEKS))
    if _d(trig["since"]) <= asof - timedelta(weeks=WEEKS) and n_last >= CALM_SALES and last and max(last) / min(last) - 1 < CALM_SPREAD:
        return None
    out = dict(state="on", since=trig["since"], ref=trig["ref"], peak=round(peak, 2), sales=trig["sales"], auctions=trig["auctions"])
    if trig["up"]:
        below = [d for d, v in after if v < peak / 2 and _d(d) > _d(next(dd for dd, vv in after if vv == peak))]
        if below:
            if _d(below[0]) <= asof - timedelta(weeks=WEEKS):
                return None
            out["state"] = "rientrata"
    return out


def card_alerts(c, asof=None):
    """{grade: alert} for one card in the real.json shape."""
    out = {}
    for g in c.get("grades") or []:
        a = grade_alert(g.get("history") or [], [s for s in c.get("sales") or [] if s.get("grade") == g["grade"]], asof)
        if a:
            out[g["grade"]] = a
    return out
