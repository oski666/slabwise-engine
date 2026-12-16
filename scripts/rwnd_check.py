"""RWND (D356, docs/specs/2026-12-rwnd.md, "Finito quando"): every number of the screens checked again against real.json,
computed a second way, and the card screens (4, 6, 7) checked for cards in doubt.

  PYTHONPATH=. python scripts/rwnd_check.py prototype/data/real.json [data/raw/sales_all.csv]

With the sales file, the card screens are checked on every sale of the year (the card keeps only its last ones).

Prints one line per check, "ok" or "DA GUARDARE", and exits 1 if any check fails.
"""
import json
import statistics
import sys

from slabwise.stories import doubtful

D = json.load(open(sys.argv[1]))
YEAR_SALES = None
if len(sys.argv) > 2:
    import csv
    from collections import defaultdict
    YEAR_SALES = defaultdict(list)
    with open(sys.argv[2], newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if not r.get("excluded") and r["date"][:4] == D["rwnd"]["asof"][:4] and float(r.get("price_usd") or 0) > 0:
                try:
                    YEAR_SALES[(r["card"], int(float(r["grade"])))].append((r["date"][:10], float(r["price_usd"])))
                except ValueError:
                    pass
rw = D["rwnd"]
start = f"{rw['year']}-01-01"
cards = {c["id"]: c for c in D["cards"]}
bad = []


def check(name, ok, detail):
    print(("ok          " if ok else "DA GUARDARE ") + name + ": " + detail)
    if not ok:
        bad.append(name)


def grade(cid, g):
    return next(x for x in cards[cid]["grades"] if x["grade"] == g)


def at(h, day):
    """Value on the first week on or after the day (the same reading the screens use, done by hand)."""
    for r in h:
        if r[0] >= day and r[1]:
            return r[1]
    return None


def card_screen(key, sign):
    s = rw[key]
    c, g = cards[s["id"]], grade(s["id"], s["grade"])
    h = [r for r in g.get("history") or [] if r[1]]
    a = at(h, start)
    check(f"{key} inizio", a is not None and round(a) == s["start"], f"{s['name']} PSA {s['grade']}: storia {a} contro {s['start']}")
    check(f"{key} oggi", round(g["value"]) == s["end"], f"valore {g['value']} contro {s['end']}")
    check(f"{key} variazione", abs(g["value"] / a - 1 - s["ch"]) < 1e-3, f"{g['value'] / a - 1:.4f} contro {s['ch']}")
    check(f"{key} senza dubbi", c["id"] not in {x for x in cards if doubtful(cards[x])} and not g.get("off") and not g.get("alert"),
          "carta non in dubbio, valore non in revisione, nessuna allerta")
    ys = sorted(YEAR_SALES[(c["id"], s["grade"])]) if YEAR_SALES is not None else \
        sorted((x["date"], x["price"]) for x in c.get("sales") or [] if x["grade"] == s["grade"] and x["date"] >= start and (x.get("pgen") or 0) >= 0.5)
    first = statistics.median([p for _, p in ys[:5]]) if ys else None
    last = statistics.median([p for _, p in ys[-5:]]) if ys else None
    same_way = first and last and (last / first - 1) * sign > 0
    close = first and last and 1 / 1.5 <= first / s["start"] <= 1.5 and 1 / 1.5 <= last / s["end"] <= 1.5
    check(f"{key} vendite", len(ys) >= 10 and bool(same_way) and bool(close),
          f"{len(ys)} vendite nell'anno; prime 5 mediana {first} (inizio {s['start']}), ultime 5 mediana {last} (oggi {s['end']})")


# 2. the market
m = rw["market"]
check("mercato mesi", sum(m["months"].values()) - m["usd"] in range(-12, 13), f"somma dei mesi {sum(m['months'].values())} contro {m['usd']}")
check("mercato quota aste", 0 < m["auction_share"] < 1, f"{m['auction_share']}")

# 3. the SlabDex
pts = D["index_all"]["points"]
a = at(pts, start)
check("SlabDex", abs(pts[-1][1] / a - 1 - rw["slabdex"]["ch"]) < 1e-3, f"{a} → {pts[-1][1]}: {pts[-1][1] / a - 1:.4f} contro {rw['slabdex']['ch']}")

# 4, 6
card_screen("card_of_year", +1)
card_screen("fall_of_year", -1)

# 7. the top sale: a credible sale of a card not in doubt, and none higher among those
t = rw["top_sale"]
held = {x for x in cards if doubtful(cards[x])}
alerted = {(c["id"], g["grade"]) for c in D["cards"] for g in c["grades"] if g.get("alert")}
sales = [(x["price"], c["id"], x["grade"], x["date"]) for c in D["cards"] if c["id"] not in held for x in c.get("sales") or []
         if x["date"] >= start and (x.get("pgen") or 0) >= 0.5 and (c["id"], x["grade"]) not in alerted]
best = max(sales)
check("vendita dell'anno", (round(best[0]), best[1], best[2]) == (t["price"], t["id"], t["grade"]), f"{best} contro {t['id']} PSA {t['grade']} {t['price']}")
check("vendita dell'anno senza dubbi", t["id"] not in held, "carta non in dubbio")

# 5. the wildest run
w = rw["wildest_run"]
al = grade(w["id"], w["grade"]).get("alert") or {}
check("corsa più folle", al.get("ref") and round(al["ref"]) == w["start"] and round(al["peak"]) == w["peak"], f"allerta {al.get('ref')} → {al.get('peak')}")

# 9, 10
for e in rw["eras"]:
    p = D["indexes"][e["era"]]["points"]
    a = at(p, start)
    check(f"era {e['era']}", abs(p[-1][1] / a - 1 - e["ch"]) < 1e-3, f"{p[-1][1] / a - 1:.4f} contro {e['ch']}")

print(f"\n{len(bad)} da guardare" + (": " + ", ".join(bad) if bad else ""))
sys.exit(1 if bad else 0)
