"""Bollettino di salute del sito (spec docs/specs/2026-12-beta-creator.md, controlli H1-H9).

Reads the values of a build (real.json) and says, check by check, what is red. It never changes a value: it reports.

Usage: python scripts/health.py <real.json> [perimetro.json] [out.json]
Writes a short Italian report on stdout (and to $GITHUB_STEP_SUMMARY when set) and the details to out.json.
"""
import json
import os
import sys
from collections import Counter
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from slabwise.stories import doubtful  # noqa: E402  H2 and H3, the same rule the stories use

RUN = 3.0          # H1: a value more than 3 times (or under a third of) the value 8 weeks earlier
RUN_FEW = 5        # ... resting on at most 5 sales above the old level
DUP_MIN = 3        # H4: 3 or more sales of a card and grade on the same day at the same price
DUP_PRICE = 500    # ... above 500 dollars
STALE_DAYS = 2     # H6: values older than 2 days


def runs(c):
    """H1, the price alert of D349 in short: grades that moved more than 3 times in 8 weeks on few sales."""
    out = []
    for g in c.get("grades") or []:
        h = [r for r in (g.get("history") or []) if r[1]]
        if len(h) < 9:
            continue
        old, now = h[-9][1], h[-1][1]
        if not old or not (now / old > RUN or now / old < 1 / RUN):
            continue
        since = h[-9][0]
        moved = [s for s in c.get("sales") or [] if s.get("grade") == g["grade"] and s["date"] >= since
                 and (s["price"] > old if now > old else s["price"] < old)]
        auc = sum(1 for s in moved if s.get("venue") != "eBay")
        if len(moved) <= RUN_FEW or auc * 2 > len(moved):
            out.append(dict(grade=g["grade"], old=round(old), now=round(now), sales=len(moved), auctions=auc))
    return out


def dups(c):
    """H4: the same sale counted several times (same day, same price, same grade)."""
    n = Counter((s["date"], s["grade"], s["price"]) for s in c.get("sales") or [] if s["price"] > DUP_PRICE)
    return [dict(date=d, grade=g, price=p, n=k) for (d, g, p), k in n.items() if k >= DUP_MIN]


def main():
    D = json.load(open(sys.argv[1]))
    per = json.load(open(sys.argv[2])) if len(sys.argv) > 2 and os.path.exists(sys.argv[2]) else None
    cards = D["cards"]
    name = {c["id"]: f"{c['name']} ({c['set']} {c.get('no') or ''})".strip() for c in cards}
    h1 = {c["id"]: r for c in cards if (r := runs(c))}
    h23 = {c["id"]: sorted(b) for c in cards if (b := doubtful(c))}
    h4 = {c["id"]: d for c in cards if (d := dups(c))}
    age = (date.today() - date.fromisoformat(D["asof"][:10])).days
    held = set(h23)
    stories = (D.get("pulse") or {}).get("stories") or []
    reels = (D.get("pulse") or {}).get("reels") or []
    h7 = [s.get("card") for s in stories if s.get("card") in held] + \
         [c for s in reels for c in s.get("cards") or [] if c in held]
    rep = dict(asof=D["asof"], cards=len(cards),
               H1=dict(red=len(h1), cards=h1), H23=dict(red=len(h23), cards=h23), H4=dict(red=len(h4), cards=h4),
               H5=dict(copertura=(per or {}).get("copertura"), data=(per or {}).get("data")),
               H6=dict(age_days=age, red=age > STALE_DAYS), H7=dict(red=len(h7), cards=h7))
    lines = [f"## Salute del sito · valori del {D['asof'][:10]}", "",
             "| Controllo | Esito |", "|---|---|",
             f"| H1 Corse su poche vendite (allerta prezzo) | {len(h1)} carte |",
             f"| H2–H3 Voti fuori ordine o salti di oltre 3 volte in una settimana | {len(h23)} carte, fuori dalle storie |",
             f"| H4 Stessa vendita contata più volte (≥ {DUP_MIN}, oltre {DUP_PRICE} $) | {len(h4)} carte |",
             f"| H5 Copertura del perimetro | {rep['H5']['copertura'] * 100:.1f}% (misura del {rep['H5']['data']}) |" if rep['H5']['copertura'] else "| H5 Copertura del perimetro | non misurata |",
             f"| H6 Età dei valori | {age} giorni{' — ROSSO' if age > STALE_DAYS else ''} |",
             f"| H7 Storie con una carta in dubbio | {len(h7)}{' — ROSSO' if h7 else ''} |", ""]
    top = sorted(h1.items(), key=lambda kv: -max(abs(r["now"] / max(r["old"], 1)) for r in kv[1]))[:10]
    if top:
        lines += ["**Corse più forti (H1)**", ""]
        lines += [f"- {name[k]}: " + "; ".join(f"PSA {r['grade']} da {r['old']} a {r['now']} ({r['sales']} vendite, {r['auctions']} d'asta)"
                                            for r in v) for k, v in top]
    text = "\n".join(lines)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(text + "\n")
    if len(sys.argv) > 3:
        json.dump(rep, open(sys.argv[3], "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
