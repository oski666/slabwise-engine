"""RWND: the year of the market in screens for the creators (D356, docs/specs/2026-12-rwnd.md).

compute(real, sales_csv) reads the values of a build (real.json) and, when given, every sale of the year
(data/raw/sales_all.csv); it returns the numbers of the screens. It never changes a value.
"""
import csv
import math
from collections import defaultdict
from datetime import date

from slabwise.pokemon_cap import pokemon_caps

MIN_VALUE = 500          # screens 4 and 6: grades worth at least 500 $ ...
ANCHOR_DAYS, ANCHOR_FACTOR = 45, 1.5    # D400: the start of a move is backed by sales of its grade
MIN_SALES = 10           # ... with at least 10 sales in the year
MIN_START = 100          # and a starting value of at least 100 $ (a 16 $ start is not a real "card of the year")
# Grades under a price alert (D349) have their own screen (5) and stay out of 4, 6, 7 and of the Pokémon rise: their runs
# rest on few auction sales still to be confirmed by Oscar (D355)


def _at(hist, day):
    """The weekly value on or just after a date (the first week of the year), else None."""
    for r in hist:
        if r[0] >= day and r[1]:
            return r
    return None


def _img(c):
    """The picture as the published site serves it (prototype/v7/build.py moves inline images to /img/)."""
    fid = c["id"].replace(":", "_").replace("/", "_")
    for k, suf in (("img", ""), ("thumb", "_t")):       # the full picture first: RWND shows it 640 px tall
        v = c.get(k) or ""
        if v.startswith("data:image/"):
            return f"/img/{fid}{suf}.{v[11:v.index(';')]}"
        if v.startswith("http") or v.startswith("img/"):
            return v if v.startswith("http") else "/" + v
    return None


def _card(c, g=None, **kw):
    out = dict(id=c["id"], name=c["name"], set=c.get("set"), no=c.get("no"), lang=c.get("lang"), img=_img(c))
    if g is not None:
        out["grade"] = g
    out.update(kw)
    return out


def _anchored(c, grade, a, days=ANCHOR_DAYS, factor=ANCHOR_FACTOR, before_only=False, book=None):
    """D400: the value a move starts from is backed by sales of that grade: at least one credible sale within `days`
    of the starting week, with the median of those sales within `factor` of the value. Without it the start is an
    estimate before the card had sales of its own (16 Dec: a Magby PSA 10 "from 727 $" whose first sale was 12,500 $).
    The end of a move is checked the same way on the last 90 days (a Porygon2 "falling" to 581 $ while it sold at 1,000 $)."""
    from datetime import date, timedelta
    d0 = date.fromisoformat(a[0][:10])
    lo, hi = str(d0 - timedelta(days=days)), str(d0 if before_only else d0 + timedelta(days=days))
    if book is not None:                                  # every sale of the year from the sales file (the card keeps only its last ones)
        p = sorted(pr for d, pr in book.get((c["id"], grade), ()) if lo <= d <= hi)
    else:
        p = sorted(x["price"] for x in c.get("sales") or [] if x.get("grade") == grade and lo <= (x.get("date") or "")[:10] <= hi
                   and (x.get("pgen") or 0) >= 0.5)
    if not p:
        return False
    m = p[len(p) // 2] if len(p) % 2 else (p[len(p) // 2 - 1] + p[len(p) // 2]) / 2
    return 1 / factor <= m / a[1] <= factor


def compute(real, sales_csv=None, year=None, held=frozenset()):
    """held: card ids in doubt (H2-H4, slabwise.stories.doubtful); they stay out of the card screens."""
    asof = real["asof"][:10]
    year = year or int(asof[:4])
    start = f"{year}-01-01"
    cards = real["cards"]
    alerted = {(c["id"], g["grade"]) for c in cards for g in c.get("grades") or [] if g.get("alert")}
    out = dict(year=year, asof=asof, eur=real.get("eur_rate"))
    book = defaultdict(list) if sales_csv else None       # D400: (card, grade) -> sales of the year, to anchor the moves
    top = None

    # 2. the market of the year: every sale of the year in the catalogue
    if sales_csv:
        ids = {c["id"] for c in cards}
        tot, n, by_venue, by_month = 0.0, 0, defaultdict(float), defaultdict(float)
        name = {c["id"]: c for c in cards}
        with open(sales_csv, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("excluded") or r["card"] not in ids:
                    continue
                if not r["date"].startswith(str(year)):
                    if r["date"][:7] in (f"{year - 1}-11", f"{year - 1}-12") and float(r.get("price_usd") or 0) > 0:
                        try:                              # D400: the weeks before the year anchor its first value
                            book[(r["card"], int(float(r["grade"])))].append((r["date"][:10], float(r["price_usd"])))
                        except (KeyError, ValueError, TypeError):
                            pass
                    continue
                p = float(r["price_usd"] or 0)
                if p <= 0:
                    continue
                tot += p
                n += 1
                try:
                    book[(r["card"], int(float(r["grade"])))].append((r["date"][:10], p))
                except (KeyError, ValueError, TypeError):
                    pass
                by_venue[r.get("venue") or ""] += p
                by_month[r["date"][:7]] += p
                # 15 Dec 2026: the top sale is no longer picked here: a $1.5M lot of a Typhlosion PSA 10 that the engine
                # reads as not credible (pgen 0) was "the sale of the year"; it is picked below from the credible sales
        out["market"] = dict(usd=round(tot), sales=n, months={k: round(v) for k, v in sorted(by_month.items())},
                             auction_share=round(sum(v for k, v in by_venue.items() if "ast" in k.lower() or k.lower() in ("auction", "goldin", "fanatics", "alt", "pwcc")) / tot, 3) if tot else None)
    # 7. the top sale of the year: only sales the engine reads as credible (pgen >= 0.5, as the page shows them), of
    # cards not in doubt and grades without a price alert
    for c in cards:
        if c["id"] in held:
            continue
        for x in c.get("sales") or []:
            if (x.get("date") or "") >= start and (x.get("pgen") or 0) >= 0.5 and (c["id"], x["grade"]) not in alerted \
                    and (top is None or x["price"] > top[0]):
                top = (x["price"], dict(card=c["id"], grade=x["grade"], date=x["date"], venue=x.get("venue")))
    if top:
        c = {c_["id"]: c_ for c_ in cards}[top[1]["card"]]
        out["top_sale"] = _card(c, int(top[1]["grade"]), price=round(top[0]), date=top[1]["date"][:10], venue=top[1].get("venue"))

    # 3. the SlabDex of the year, with the best and worst month
    pts = (real.get("index_all") or {}).get("points") or []
    if pts:
        a, b = _at(pts, start), pts[-1]
        months = {}
        for d, v in pts:
            if d >= start:
                months.setdefault(d[:7], [v, v])[1] = v
        mm = sorted(((v[1] / v[0] - 1, k) for k, v in months.items() if v[0]), reverse=True)
        out["slabdex"] = dict(start=round(a[1], 1), end=round(b[1], 1), ch=round(b[1] / a[1] - 1, 4) if a else None,
                              best=dict(month=mm[0][1], ch=round(mm[0][0], 4)) if mm else None,
                              worst=dict(month=mm[-1][1], ch=round(mm[-1][0], 4)) if mm else None)

    # 4 and 6. the card of the year and the fall of the year
    moves = []
    for c in cards:
        if c["id"] in held or not _img(c):     # a screen with a card shows its picture (9 Dec: a Lugia just added had none)
            continue
        for g in c.get("grades") or []:
            h = [r for r in (g.get("history") or []) if r[1]]
            a = _at(h, start)
            if not a or not g.get("value") or g.get("off") or g.get("stale") or g.get("alert"):
                continue
            n_y = sum(1 for d, _ in book.get((c["id"], g["grade"]), ()) if d >= start) if book is not None else \
                sum(1 for s in c.get("sales") or [] if s.get("grade") == g["grade"] and s["date"] >= start)
            if max(a[1], g["value"]) < MIN_VALUE or a[1] < MIN_START or n_y < MIN_SALES:
                continue
            if a[0] > f"{year}-01-15":                    # D400: the grade has a value since the start of the year
                continue
            if not _anchored(c, g["grade"], a, book=book) or not _anchored(c, g["grade"], (asof, g["value"]), days=90, before_only=True, book=book):
                continue                                 # D400: both ends of the move are prices the market paid
            moves.append((g["value"] / a[1] - 1, c, g, a[1]))
    if moves:
        up = max(moves, key=lambda m: m[0])
        down = min(moves, key=lambda m: m[0])
        if up[0] > 0:
            out["card_of_year"] = _card(up[1], up[2]["grade"], start=round(up[3]), end=round(up[2]["value"]), ch=round(up[0], 4))
        if down[0] < 0:                                   # D400: no "fall of the year" that is a rise
            out["fall_of_year"] = _card(down[1], down[2]["grade"], start=round(down[3]), end=round(down[2]["value"]), ch=round(down[0], 4))
    out["moves_checked"] = len(moves)

    # 5. the wildest run: the price alert with the largest jump (D349)
    runs = []
    for c in cards:
        for g in c.get("grades") or []:
            a = g.get("alert")
            if a and a.get("ref"):
                runs.append((max(a["peak"] / a["ref"], a["ref"] / a["peak"]), c, g, a))
    if runs:
        r = max(runs, key=lambda x: x[0])
        out["wildest_run"] = _card(r[1], r[2]["grade"], start=round(r[3]["ref"]), peak=round(r[3]["peak"]),
                                   now=round(r[2]["value"]), since=r[3]["since"], times=round(r[0], 1), state=r[3]["state"])

    # 8. the Pokémon worth the most (Slabprice x PSA population, as in the card pack) and the one that rose the most
    # D359: the Market Cap itself comes from the one function the site and the creator pack read (slabwise/pokemon_cap.py)
    caps = pokemon_caps(cards)
    cap0, capq = defaultdict(float), defaultdict(float)
    for c in cards:
        if not c.get("pokemon"):
            continue
        for g in c.get("grades") or []:
            if g.get("value") and g.get("pop") and not g.get("off") and not g.get("stale"):
                if not g.get("alert"):
                    capq[c["pokemon"]] += g["value"] * g["pop"]
                a = _at([r for r in (g.get("history") or []) if r[1]], start)
                if a and not g.get("alert"):
                    cap0[c["pokemon"]] += a[1] * g["pop"]
    if caps:
        k = next(p for p, v in caps.items() if v["rank"] == 1)
        out["pokemon_top"] = dict(name=k, usd=caps[k]["usd"], cards=caps[k]["cards"])
        rise = [(capq[p] / cap0[p] - 1, p) for p in caps if cap0.get(p) and capq[p] >= 1e6]
        if rise:
            ch, p = max(rise)
            out["pokemon_rise"] = dict(name=p, ch=round(ch, 4), usd=caps[p]["usd"])

    # 9 and 10. the era of the year; Japanese against the SlabDex
    eras = []
    for k, ix in (real.get("indexes") or {}).items():
        p = ix.get("points") or []
        a = _at(p, start)
        if a and p:
            eras.append((p[-1][1] / a[1] - 1, k))
    if eras:
        eras.sort(reverse=True)
        out["eras"] = [dict(era=k, ch=round(ch, 4)) for ch, k in eras]
        best = next(((ch, k) for ch, k in eras if k != "Giappone"), None)
        if best:
            out["era_of_year"] = dict(era=best[1], ch=round(best[0], 4))
        ja = next((ch for ch, k in eras if k == "Giappone"), None)
        if ja is not None and out.get("slabdex"):
            out["ja_vs_en"] = dict(ja=round(ja, 4), slabdex=out["slabdex"]["ch"])
    return out


if __name__ == "__main__":
    import json
    import sys
    sys.path.insert(0, ".")
    from slabwise.stories import doubtful
    real = json.load(open(sys.argv[1]))
    held = {c["id"] for c in real["cards"] if doubtful(c)}
    res = compute(real, sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "-" else None, held=held)
    json.dump(res, open(sys.argv[3], "w") if len(sys.argv) > 3 else sys.stdout, ensure_ascii=False, indent=1)
    print(file=sys.stderr)


def idea(rw):
    """RWND as a reel of the studio (D356, spec 2026-12-rwnd.md): the same numbers as /studio/rwnd, in the studio's own
    scenes, so it plays in the five styles and downloads as a video like every idea. Italian, euros at the build's rate.
    None when the year has too few numbers."""
    from slabwise.stories import eur, num
    rate, y = rw.get("eur") or 1, rw.get("year")
    pct = lambda x: ("+" if x >= 0 else "−") + f"{abs(x) * 100:,.0f}".replace(",", ".") + "%"   # noqa: E731
    mon = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
           "novembre", "dicembre"]
    sc, cards, said = [dict(t="statement", big=f"RWND {y}", small="Il mercato PSA dell'anno, in 30 secondi")], [], []
    m = rw.get("market")
    if m:
        v = m["usd"] * rate
        big = (f"{v / 1e6:,.1f}".replace(",", "§").replace(".", ",").replace("§", ".") + " mln €") if v >= 1e6 else eur(m["usd"], rate)
        sc.append(dict(t="statement", big=big, small=f"in {num(m['sales'])} vendite PSA seguite nel {y}"))
        said.append(f"Nel {y} abbiamo seguito {num(m['sales'])} vendite PSA, per {big}.")
    sd = rw.get("slabdex")
    if sd and sd.get("ch") is not None:
        small = "lo SlabDex da gennaio" + (f" · mese migliore {mon[int(sd['best']['month'][5:7]) - 1]}" if sd.get("best") else "")
        sc.append(dict(t="statement", big=pct(sd["ch"]), small=small))
        said.append(f"Lo SlabDex, il mercato delle carte gradate, ha fatto {pct(sd['ch'])}.")
    for key, label in (("card_of_year", "La carta dell'anno"), ("fall_of_year", "Il crollo dell'anno")):
        c = rw.get(key)
        if c and c.get("img"):
            sc.append(dict(t="beforeafter", items=[dict(card=c["id"], label=f"{c['name']} · PSA {c['grade']}",
                                                         a=dict(label="A gennaio", val=eur(c["start"], rate)),
                                                         b=dict(label="Oggi", val=eur(c["end"], rate)))]))
            sc.append(dict(t="statement", big=pct(c["ch"]), small=f"{label}: {c['name']} ({c['set']})"))
            cards.append(c["id"])
            said.append(f"{label}: {c['name']} di {c['set']} in PSA {c['grade']}, {pct(c['ch'])}.")
    t = rw.get("top_sale")
    if t and t.get("img"):
        sc.append(dict(t="statement", card=t["id"], big=eur(t["price"], rate), small=f"la vendita più cara: {t['name']} PSA {t['grade']}"))
        cards.append(t["id"])
        said.append(f"La vendita più cara: {t['name']} di {t['set']} in PSA {t['grade']}, {eur(t['price'], rate)}.")
    p = rw.get("pokemon_top")
    if p:
        sc.append(dict(t="statement", big=p["name"], small="il Pokémon che vale di più in PSA"))
    e = rw.get("era_of_year")
    if e:
        sc.append(dict(t="statement", big=e["era"], small=f"l'era dell'anno, {pct(e['ch'])}"))
    if len(sc) < 4:
        return None
    sc.append(dict(t="question", text=f"E la tua carta del {y} qual è?"))
    hooks = [f"Il {y} del mercato Pokémon PSA in 30 secondi.", f"RWND {y}: com'è andato l'anno delle carte gradate.",
             f"Riavvolgiamo il {y}: i numeri delle carte PSA."]
    script = " ".join(said)
    close = f"E la tua carta del {y} qual è? Scrivilo nei commenti."
    return dict(id=f"rwnd:{y}", format="rwnd", format_name=f"RWND {y}", tone="notizia", analysis=True,
                subject=dict(kind="anno", name=f"RWND {y}"), title=f"RWND {y}", hooks=hooks, scenes=sc,
                cards=list(dict.fromkeys(cards)), prices=[], raw=1e9, tags=["rwnd", str(y), "anno", "recap"], lang="it",
                dur=30 if len(sc) <= 8 else 45, caption=f"{hooks[0]}\n\n{script}\n\n{close}\nNumeri di Slabwise, non è un consiglio "
                f"d'acquisto.\n#pokemon #pokemoncards #psa #slabwise #rwnd{y}", voice=" ".join((hooks[0], script, close)),
                close=close, check=False)
