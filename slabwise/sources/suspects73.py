"""Protocol §73 (registered 30 Nov 2026, D350): sales whose title says another card or grade (A), and the same sale
repeated (D(2)). Works on the rows of the sales CSV (scripts/build_sales.py), marking them "excluded" with the reason.

A. A PSA sale of a catalogue card is excluded when its title holds: a PSA grade other than the assigned one; "japanese",
   "japan", "jpn" or "jp" on an English card; "celebrations" on a card that is not of Celebrations; "lot", "bundle",
   "x2"…"x9" or "N cards". (Another grading company with a grade is already §66, D306.)
D(2). Sales of the same card and grade with the same title and the same price within 7 days count as one.
"""
import collections
import datetime as dt
import re

from .auction_titles import grade_from_title

JP = re.compile(r"\b(?:japanese|japan|jpn|jp)\b", re.I)
CEL = re.compile(r"\bcelebrations?\b", re.I)
LOT = re.compile(r"\b(?:lot|bundle)\b|\bx\s?[2-9]\b|\b\d+\s*cards\b", re.I)


def reason_a(r):
    t = r.get("title") or ""
    if not t:
        return None
    card, g = str(r["card"]), int(float(r["grade"]))
    tg = grade_from_title(t)
    if tg is not None and tg != g:
        return f"§73 A: il titolo dice PSA {tg}"
    if not card.startswith(("ja:", "zh:")) and JP.search(t):
        return "§73 A: giapponese su una carta inglese"
    if CEL.search(t) and not card.startswith("cel25"):
        return "§73 A: Celebrations su un'altra carta"
    if LOT.search(t):
        return "§73 A: lotto"
    return None


def apply73(rows):
    why = collections.Counter()
    for r in rows:
        if r.get("excluded"):
            continue
        a = reason_a(r)
        if a:
            r["excluded"] = a
            why[a.split(":")[0] + ": " + a.split(": ", 1)[1].split(" PSA")[0]] += 1
    seen = collections.defaultdict(list)                  # D(2): same card, grade, title, price within 7 days
    for r in sorted((r for r in rows if not r.get("excluded") and r.get("title")), key=lambda r: r["date"]):
        k = (r["card"], str(int(float(r["grade"]))), re.sub(r"\s+", " ", r["title"].strip().lower()), round(float(r["price_usd"]), 2))
        d = dt.date.fromisoformat(str(r["date"])[:10])
        if any((d - p).days <= 7 for p in seen[k]):
            r["excluded"] = "§73 D(2): stessa vendita ripetuta"
            why["§73 D(2): ripetuta"] += 1
        else:
            seen[k].append(d)
    return why
