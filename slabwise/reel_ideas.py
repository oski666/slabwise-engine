"""The ideas for the creators' reels, prepared every day (spec docs/specs/2026-12-reel-storie.md, METHOD 8d).

Each idea is a ready reel: a format (a list of scenes the Reel Studio knows how to play), a subject, three alternative
hooks, the scenes with the numbers already written, a caption, a script and a score. The studio only shows and plays
them: no number is computed in the browser.

Every number comes from what the site already publishes:
- prices are the Slabprice of the card page in euros at the day's rate (stories.eur), only for grades with own sales,
  not off, not stale, not in Allerta prezzo, and never for a card in doubt (stories.doubtful, H7);
- the Gem Rate is the one of the card page (PSA 10 ÷ all PSA, D211, not with gem_conflict);
- the Market Cap of a Pokémon is pokemon_cap (D359); the PSA 10 share by era is psa10_share (D334);
- the hidden gems are rarity_price.gem (D209); the weekly stories are slabwise.stories (D347).

Pure functions: build_real_data.py calls daily_ideas() once per build; scripts/coherence_check.py C13 calls
price_mismatches() to check every price of every idea against the cards.
"""
import json
import math
import re
import statistics
from datetime import date

from slabwise import stories as S
from slabwise.stories import eur, num, p1

MIN_PSA_HARD = 300          # spec 2026-12-reel-storie: the "hardest to grade" ranking needs at least 300 PSA slabs a card
MAX_PER_FORMAT = 120
FORMATS = {
    # key: (name shown in the studio, tone, analysis-based)
    "era": ("Storia di un'era", "curiosità", False),
    "set": ("Storia di un set", "curiosità", False),
    "pokemon": ("Storia di un Pokémon", "curiosità", False),
    "top10": ("Top 10 a scalare", "classifica", False),
    "duel": ("Testa a testa", "confronto", False),
    "grade_jump": ("Il salto di voto", "curiosità", False),
    "worth": ("Quanto vale il tuo…", "curiosità", False),
    "gem": ("Quanto è difficile fare 10", "curiosità", True),
    "hardest": ("Le più difficili da gradare", "classifica", True),
    "psa_share": ("PSA dà più 10 di prima?", "notizia", True),
    "hidden_gem": ("Gemma nascosta", "curiosità", True),
    "supply": ("Più copie, che succede al prezzo?", "notizia", True),
    "concentration": ("Tre carte fanno il set", "curiosità", True),
    "news": ("La notizia della settimana", "notizia", False),
    "sapevi": ("Lo sapevi?", "curiosità", False),
    "giappone": ("In Giappone prima", "curiosità", False),
    "illustratore": ("L'illustratore", "curiosità", False),
}
FORMAT_WEIGHT = {"news": 1.2, "supply": 1.1, "psa_share": 1.1, "duel": 1.05, "gem": 1.0, "hardest": 1.0, "top10": 1.0,
                 "set": 0.95, "era": 1.0, "pokemon": 1.0, "concentration": 0.9, "hidden_gem": 0.95, "grade_jump": 0.9, "worth": 0.8,
                 "sapevi": 1.15, "giappone": 0.95, "illustratore": 1.05}
TAGS = "#pokemon #pokemoncards #psa #slabwise"


def set_of(card_id):
    """The site's rule (app.html setOf)."""
    return re.sub(r"-[^-]+$", "", re.sub(r"^(?:ja|zh):", "", card_id.split("/")[0]))


def NM(c):
    """The card in a reel (D362): its own name, plus the printing when it is not the normal one ("Charizard 1ª edizione")."""
    ed = S.edition(c)
    return S._label(c) + (f" {ed}" if ed else "")


def share10(c):
    """Gem Rate of the card page (app.html share10, D211)."""
    g = S._g(c, 10)
    return g["pop"] / c["psa_total"] if not c.get("gem_conflict") and g and g.get("pop") and c.get("psa_total") else None


def priced(c, grade, held):
    """The grade's Slabprice as the reels may show it, or None."""
    if c["id"] in held or not (c.get("img") or c.get("thumb")):    # a card with no picture never enters a reel
        return None
    g = S._g(c, grade)
    if not g or not g.get("value") or not g.get("sales_all") or g.get("off") or g.get("stale") or g.get("alert"):
        return None
    return g


def art(t):
    """Italian article before a number: l'1,1%, l'8%, l'11%, lo 0,4%, il 3,6%."""
    if t.startswith("0"):
        return "lo " + t
    if re.match(r"^(8|11|18)", t) or re.match(r"^1(?!\d)", t):
        return "l'" + t
    return "il " + t


def Art(t):
    a = art(t)
    return a[0].upper() + a[1:]


def _dur(scenes):
    return 15 if len(scenes) <= 3 else 30 if len(scenes) <= 6 else 45


def _year(d):
    return d[:4] if d else ""


def _idea(fmt, key, subject, title, hooks, scenes, cards, prices, score, tags, lang, script, close, check=False):
    name, tone, analysis = FORMATS[fmt]
    voice = " ".join(x for x in (hooks[0], script, close) if x)
    cap = f"{hooks[0]}\n\n{script}\n\n{close}\nSlabprice di oggi su Slabwise, non è un consiglio d'acquisto.\n{TAGS}"
    return dict(id=f"{fmt}:{key}", format=fmt, format_name=name, tone=tone, analysis=analysis, subject=subject, title=title,
                hooks=hooks[:3], scenes=scenes, cards=list(dict.fromkeys(cards)), prices=prices, raw=float(score),
                tags=sorted({t.lower() for t in tags if t}), lang=lang, dur=_dur(scenes), caption=cap, voice=voice,
                close=close, check=check)


def _card_tags(c):
    return [c["name"], c.get("pokemon"), c.get("set"), c.get("series"), "giapponese" if c.get("lang") == "ja" else "inglese"]


def _lang(cs):
    ls = {c.get("lang") for c in cs}
    return ls.pop() if len(ls) == 1 else "mix"


# ---------- formats ----------

def _top10(items, rate):
    return [dict(card=c["id"], rank=i + 1, label=NM(c), sub=f"{S._set(c)} · PSA 10", value=eur(g["value"], rate))
            for i, (c, g) in enumerate(items)]


def set_ideas(groups, dates, rate):
    out = []
    for (lang, sid), cs in groups.items():
        rows = sorted(((c, g) for c, g in cs if g), key=lambda x: -x[1]["value"])
        if len(rows) < 3:
            continue
        c0 = rows[0][0]
        name = S._set(c0)
        if name == "set giapponese":
            continue
        d = (dates.get(f"{lang}:{sid}") or {}).get("date")
        lab = name
        top = rows[:3]
        when = f"uscito il {_it_date(d)}" if d else ""
        tot = c0.get("tot")
        hooks = [f"{lab}: le tre carte che valgono di più oggi in PSA 10.",
                 f"Avevi {lab}? Ecco quanto vale oggi la sua carta più cara.",
                 f"{NM(c0)} in PSA 10 vale {eur(top[0][1]['value'], rate)}. E le altre due?"]
        script = (f"{lab}{', ' + when if when else ''}{f', {tot} carte' if tot else ''}. In PSA 10: "
                  + ", ".join(f"{NM(c)} {eur(g['value'], rate)}" for c, g in top) + ".")
        close = "Quale avevi nel raccoglitore?"
        shares = [share10(c) for c, _ in rows if share10(c) is not None]
        scenes = [dict(t="statement", big=lab, small=" · ".join(x for x in (when, f"{tot} carte" if tot else "") if x)),
                  dict(t="trio", items=_top10(top, rate))]
        if len(shares) >= 3:
            m = statistics.median(shares)
            scenes.append(dict(t="gauge", big=f"1 su {max(1, round(1 / m))}" if m > 0 else "0", value=m,
                               small=f"prende PSA 10 in questo set (mediana delle carte che seguiamo)"))
        scenes.append(dict(t="question", text=close))
        score = math.log10(top[0][1]["value"]) + 0.3 * math.log10(1 + sum(g["sales90"] for _, g in rows)) + (0.3 if d else 0)
        out.append(_idea("set", f"{lang}:{sid}", dict(kind="set", name=lab), f"Storia di {lab}", hooks, scenes,
                         [c["id"] for c, _ in top], [[c["id"], 10, eur(g["value"], rate)] for c, g in top], score,
                         [name, "set"] + [t for c, _ in top for t in _card_tags(c)], lang, script, close))
    return out


def _it_date(d):
    m = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
    y, mo, dd = d.split("-")
    return f"{int(dd)} {m[int(mo) - 1]} {y}"


def era_ideas(groups, dates, rate):
    """The story of an era: its sets in time order, each with its most valuable PSA 10, then the top 3."""
    eras = {}
    for (lang, sid), cs in groups.items():
        rows = sorted(((c, g) for c, g in cs if g), key=lambda x: -x[1]["value"])
        d = (dates.get(f"{lang}:{sid}") or {}).get("date")
        if not rows or not d or S._set(rows[0][0]) == "set giapponese":
            continue
        eras.setdefault((lang, rows[0][0]["series"]), []).append((d, rows[0]))
    out = []
    for (lang, era), sets in eras.items():
        if len(sets) < 3:
            continue
        sets.sort(key=lambda x: x[0])
        line = sets[:8]
        best = sorted((r for _, r in sets), key=lambda x: -x[1]["value"])[:3]
        lab = f"l'era {era}" + (" in Giappone" if lang == "ja" else "")
        y0, y1 = _year(sets[0][0]), _year(sets[-1][0])
        hooks = [f"La storia dell{lab[1:]}, un set alla volta: {y0}–{y1}.",
                 f"{len(sets)} set, una carta per set. Quale vale di più oggi?",
                 f"Da {y0} a {y1}: la carta più cara di ogni set dell'era {era}."]
        script = " ".join(f"{_year(d)}, {S._set(c)}: {NM(c)} {eur(g['value'], rate)}." for d, (c, g) in line)
        close = "Quale set ti manca?"
        scenes = [dict(t="statement", big=f"Era {era}", small=f"{y0}–{y1} · {len(sets)} set" + (" · in Giappone" if lang == "ja" else "")),
                  dict(t="timeline", items=[dict(year=_year(d), date=d, set=S._set(c), card=c["id"], label=NM(c), value=eur(g["value"], rate))
                                            for d, (c, g) in line]),
                  dict(t="trio", items=_top10(best, rate)),
                  dict(t="question", text=close)]
        cs = [c for _, (c, _) in line] + [c for c, _ in best]
        prices = [[c["id"], 10, eur(g["value"], rate)] for _, (c, g) in line] + [[c["id"], 10, eur(g["value"], rate)] for c, g in best]
        out.append(_idea("era", f"{lang}:{era}", dict(kind="era", name=era), f"Storia dell'era {era}" + (" in Giappone" if lang == "ja" else ""),
                         hooks, scenes, [c["id"] for c in cs], prices, 3 + len(sets) / 10, [era, "era"] + [S._set(c) for c in cs], lang, script, close))
    return out


def top10_ideas(cards, held, rate):
    groups = {}
    for c in cards:
        g = priced(c, 10, held)
        if not g:
            continue
        lang = "giapponesi" if c.get("lang") == "ja" else "inglesi" if c.get("lang") == "en" else None
        if not lang:
            continue
        groups.setdefault(("era", f"{c['series']}|{lang}"), []).append((c, g))
        groups.setdefault(("lingua", lang), []).append((c, g))
        if c.get("pokemon"):
            groups.setdefault(("pokemon", c["pokemon"]), []).append((c, g))
        if S._set(c) != "set giapponese":
            groups.setdefault(("set", f"{S._set(c)}|{lang}"), []).append((c, g))
    out = []
    for (kind, key), rows in groups.items():
        if len(rows) < 10:
            continue
        rows = sorted(rows, key=lambda x: -x[1]["value"])[:10]
        if kind == "era":
            era, lang = key.split("|")
            lab, tags = f"dell'era {era}" + (" in Giappone" if lang == "giapponesi" else ""), [era, lang]
        elif kind == "lingua":
            lab, tags = ("del Giappone" if key == "giapponesi" else "in inglese"), [key]
        elif kind == "pokemon":
            lab, tags = f"di {key}", [key, "pokemon"]
        else:
            st, lang = key.split("|")
            lab, tags = f"di {st}", [st, lang]
        c1, g1 = rows[0]
        hooks = [f"Le 10 carte più care {lab}, in PSA 10. La prima vale {eur(g1['value'], rate)}.",
                 f"Top 10 {lab}: indovina la numero 1.",
                 f"Dalla decima alla prima: le PSA 10 più care {lab}."]
        script = " ".join(f"{10 - i}: {NM(c)}, {eur(g['value'], rate)}." for i, (c, g) in enumerate(reversed(rows)))
        close = "Quante ne hai?"
        scenes = [dict(t="statement", big="Top 10", small=f"le PSA 10 più care {lab}"),
                  dict(t="countdown", items=list(reversed(_top10(rows, rate)))),
                  dict(t="question", text=close)]
        score = math.log10(g1["value"]) + {"pokemon": 0.6, "set": 0.3, "era": 0.5, "lingua": 0.8}[kind]
        out.append(_idea("top10", f"{kind}:{key}", dict(kind=kind, name=key.split("|")[0]), f"Top 10 {lab}", hooks, scenes,
                         [c["id"] for c, _ in rows], [[c["id"], 10, eur(g["value"], rate)] for c, g in rows], score,
                         tags + [t for c, _ in rows[:3] for t in _card_tags(c)], _lang([c for c, _ in rows]), script, close))
    return out


def pokemon_ideas(cards, caps, held, rate):
    by = {c["id"]: c for c in cards}
    out = []
    for name, p in (caps or {}).items():
        top = []
        for t in p.get("top3") or []:
            c = by.get(t["id"])
            g = priced(c, t["grade"], held) if c else None
            if g:
                top.append((c, g))
        if len(top) < 2:
            continue
        tot = eur(p["usd"], rate)
        hooks = [f"Tutte le slab PSA di {name} messe insieme valgono {tot}.",
                 f"{name} è al numero {p['rank']} tra i Pokémon per Market Cap. Quali slab pesano di più?",
                 f"{p['cards']} carte di {name}: le tre voci che pesano di più, prezzo per copie."]
        script = (f"{name}: {p['cards']} carte, Market Cap {tot}, posizione {p['rank']} su {p.get('of') or len(caps)}. "
                  f"Le prime tre voci fanno {art(p1(p['top3_share']))}: "
                  + ", ".join(f"{NM(c)} PSA {g['grade']} {eur(g['value'], rate)}" for c, g in top) + ".")
        close = "Quale Pokémon lo supera l'anno prossimo?"
        scenes = [dict(t="cap", big=tot, small=f"Market Cap di {name} · n.{p['rank']}", value=p["usd"] * rate),
                  dict(t="trio", items=[dict(card=c["id"], rank=i + 1, label=NM(c), sub=f"{S._set(c)} · PSA {g['grade']}",
                                             value=eur(g["value"], rate)) for i, (c, g) in enumerate(top)]),
                  dict(t="statement", big=p1(p["top3_share"]), small="del valore sta in queste tre voci"),
                  dict(t="question", text=close)]
        out.append(_idea("pokemon", name, dict(kind="pokemon", name=name), f"Storia di {name}", hooks, scenes, [c["id"] for c, _ in top],
                         [[c["id"], g["grade"], eur(g["value"], rate)] for c, g in top], 4 - math.log10(p["rank"]),
                         [name, "pokemon"], _lang([c for c, _ in top]), script, close))
        if p["top3_share"] >= 0.3:          # the concentration, told on its own
            out.append(_idea("concentration", f"pokemon:{name}", dict(kind="pokemon", name=name), f"Tre slab fanno {name}",
                             [f"{Art(p1(p['top3_share']))} del valore di {name} sta in tre slab.",
                              f"{p['cards']} carte di {name}, ma tre contano più di tutte le altre.",
                              f"Se sparissero tre slab, {name} perderebbe {art(p1(p['top3_share']))} del suo valore."],
                             [dict(t="statement", big=p1(p["top3_share"]), small=f"del Market Cap di {name} in tre voci"),
                              scenes[1], dict(t="question", text="Te l'aspettavi?")],
                             [c["id"] for c, _ in top], [[c["id"], g["grade"], eur(g["value"], rate)] for c, g in top],
                             p["top3_share"] * 4, [name, "pokemon"], _lang([c for c, _ in top]),
                             f"{name}: Market Cap {tot}, le prime tre voci sono {art(p1(p['top3_share']))}.", "Te l'aspettavi?"))
    return out


def set_concentration(groups, rate):
    out = []
    for (lang, sid), cs in groups.items():
        vals = []
        for c, _ in cs:
            for g in c["grades"]:
                if g.get("value") and g.get("pop") and not g.get("off") and not g.get("stale"):
                    vals.append((g["value"] * g["pop"], c, g))
        if len({c["id"] for _, c, _ in vals}) < 12:
            continue
        vals.sort(key=lambda x: -x[0])
        total = sum(v for v, _, _ in vals)
        top = [(c, g) for _, c, g in vals[:3]]
        if any(not (g.get("sales_all") and not g.get("alert")) for _, g in top):
            continue
        sh = sum(v for v, _, _ in vals[:3]) / total
        name = S._set(top[0][0])
        if sh < 0.3 or name == "set giapponese":
            continue
        n = len({c["id"] for _, c, _ in vals})
        lab = name
        close = "Quale delle tre hai?"
        out.append(_idea("concentration", f"set:{lang}:{sid}", dict(kind="set", name=lab), f"Tre slab fanno {lab}",
                         [f"{Art(p1(sh))} del valore di {lab} sta in tre slab.",
                          f"{n} carte di {lab}, ma il valore sta quasi tutto in tre slab.",
                          f"Togli tre slab e {lab} perde {art(p1(sh))} del suo valore."],
                         [dict(t="statement", big=p1(sh), small=f"del valore di {lab} in tre voci carta×voto"),
                          dict(t="trio", items=[dict(card=c["id"], rank=i + 1, label=NM(c), sub=f"PSA {g['grade']}",
                                                     value=eur(g["value"], rate)) for i, (c, g) in enumerate(top)]),
                          dict(t="question", text=close)],
                         [c["id"] for c, _ in top], [[c["id"], g["grade"], eur(g["value"], rate)] for c, g in top], sh * 4,
                         [name, "set"], lang, f"{lab}: {n} carte che seguiamo; le prime tre voci carta×voto fanno {art(p1(sh))} del valore "
                         "(Slabprice per copie in PSA).", close))
    return out


def gem_ideas(cards, held, rate):
    """How hard is a 10: the card's Gem Rate against its set (D211: same language, at least 3 cards of the set)."""
    peers = {}
    for c in cards:
        s = share10(c)
        if s is not None:
            peers.setdefault((c.get("lang"), set_of(c["id"])), []).append((c, s))
    out = []
    for c in cards:
        s = share10(c)
        if s is None or (c.get("psa_total") or 0) < MIN_PSA_HARD:
            continue
        others = [x for x, _ in [(o, v) for o, v in peers.get((c.get("lang"), set_of(c["id"])), []) if o is not c]]
        vals = [share10(o) for o in others]
        if len(vals) < 3:
            continue
        m = statistics.median(vals)
        g10, g9 = priced(c, 10, held), priced(c, 9, held)
        if not g10:
            continue
        one = max(1, round(1 / s)) if s > 0 else None
        if not one:
            continue
        ratio = g10["value"] / g9["value"] if g9 else None
        harder = s < m
        lab = NM(c)
        hooks = [f"Solo 1 {lab} su {one} prende PSA 10.",
                 f"Su {num(c['psa_total'])} {lab} gradati da PSA, quanti hanno preso 10?",
                 f"{lab}: {'più difficile' if harder else 'più facile'} da fare 10 delle altre carte del suo set."]
        script = (f"{lab} ({S._set(c)}): {num(c['psa_total'])} copie gradate da PSA, {num(S._g(c, 10)['pop'])} in PSA 10, "
                  f"{art(p1(s))}. Nel suo set la carta tipica sta al {p1(m)}.")
        if ratio and ratio >= 1.5:
            script += f" E il 10 vale {str(round(ratio, 1)).replace('.', ',')} volte il 9: {eur(g10['value'], rate)} contro {eur(g9['value'], rate)}."
        close = "Lo manderesti a gradare?"
        scenes = [dict(t="gauge", big=f"1 su {one}", value=s, small=f"{lab} · prende PSA 10"),
                  dict(t="bars", title="Quota di PSA 10", items=[dict(label=lab, value=round(s, 4), text=p1(s)),
                                                                  dict(label="Le altre del set", value=round(m, 4), text=p1(m))])]
        prices = [[c["id"], 10, eur(g10["value"], rate)]]
        if ratio and ratio >= 1.5:
            scenes.append(dict(t="vs", a=dict(card=c["id"], label="PSA 9", sub=lab, value=eur(g9["value"], rate)),
                               b=dict(card=c["id"], label="PSA 10", sub=lab, value=eur(g10["value"], rate)),
                               tag=f"{str(round(ratio, 1)).replace('.', ',')} volte"))
            prices.append([c["id"], 9, eur(g9["value"], rate)])
        scenes.append(dict(t="question", text=close))
        score = abs(math.log(s / m)) + 0.25 * math.log10(c["psa_total"]) + 0.2 * math.log10(g10["value"])
        out.append(_idea("gem", c["id"], dict(kind="carta", name=lab), f"Quanto è difficile fare 10: {lab}", hooks, scenes,
                         [c["id"]], prices, score, _card_tags(c) + ["gem rate", "psa 10"], c.get("lang"), script, close))
    return out


def hardest_ideas(cards, held, rate):
    groups = {}
    for c in cards:
        s = share10(c)
        if s is None or (c.get("psa_total") or 0) < MIN_PSA_HARD or c["id"] in held or not (c.get("img") or c.get("thumb")):
            continue
        lang = "giapponesi" if c.get("lang") == "ja" else "inglesi" if c.get("lang") == "en" else None
        if not lang:
            continue
        groups.setdefault(("era", f"{c['series']}|{lang}"), []).append((c, s))
        if c.get("pokemon"):
            groups.setdefault(("pokemon", c["pokemon"]), []).append((c, s))
        if S._set(c) != "set giapponese":
            groups.setdefault(("set", f"{S._set(c)}|{lang}"), []).append((c, s))
    out = []
    for (kind, key), rows in groups.items():
        if len(rows) < 5:
            continue
        rows = sorted(rows, key=lambda x: x[1])[:10 if len(rows) >= 10 else 5]
        if kind == "era":
            era, lang = key.split("|")
            lab, tags = f"dell'era {era}" + (" in Giappone" if lang == "giapponesi" else ""), [era, lang]
        elif kind == "pokemon":
            lab, tags = f"di {key}", [key, "pokemon"]
        else:
            st, lang = key.split("|")
            lab, tags = f"di {st}", [st, lang]
        c1, s1 = rows[0]
        n = len(rows)
        items = []
        prices = []
        for i, (c, s) in enumerate(rows):
            g = priced(c, 10, held)
            it = dict(card=c["id"], rank=i + 1, label=NM(c), sub=f"1 su {max(1, round(1 / s)) if s else '∞'} prende 10", value=p1(s))
            if g:
                it["price"] = eur(g["value"], rate)
                prices.append([c["id"], 10, it["price"]])
            items.append(it)
        hooks = [f"Le {n} carte {lab} più difficili da portare a PSA 10.",
                 f"{NM(c1)}: solo {art(p1(s1))} prende 10. È la più difficile {lab}.",
                 f"Vuoi un PSA 10 facile? Allora evita queste {n}."]
        script = " ".join(f"{n - i}: {NM(c)}, {p1(s)} di PSA 10." for i, (c, s) in enumerate(reversed(rows)))
        close = "Quale hai provato a gradare?"
        scenes = [dict(t="statement", big=f"Le {n} più difficili", small=f"da fare 10 {lab} · almeno {MIN_PSA_HARD} slab PSA"),
                  dict(t="countdown", items=list(reversed(items))),
                  dict(t="question", text=close)]
        out.append(_idea("hardest", f"{kind}:{key}", dict(kind=kind, name=key.split("|")[0]), f"Le più difficili da gradare {lab}",
                         hooks, scenes, [c["id"] for c, _ in rows], prices, -math.log(s1 + 1e-4) + (0.5 if kind == "pokemon" else 0),
                         tags + ["gem rate", "psa 10"] + [t for c, _ in rows[:3] for t in _card_tags(c)], _lang([c for c, _ in rows]), script, close))
    return out


def grade_jump_ideas(cards, held, rate):
    out = []
    for c in cards:
        g10, g9 = priced(c, 10, held), priced(c, 9, held)
        if not (g10 and g9) or g10["sales90"] < 3 or g9["sales90"] < 3:
            continue
        r = g10["value"] / g9["value"]
        if r < 2:
            continue
        lab = NM(c)
        rr = str(round(r, 1)).replace(".", ",")
        hooks = [f"Un punto di voto, {rr} volte il prezzo: {lab}.",
                 f"{lab} PSA 9: {eur(g9['value'], rate)}. Il PSA 10?",
                 f"Quanto costa un punto in più? Su {lab}, {eur(g10['value'] - g9['value'], rate)}."]
        close = "Prendi il 9 o aspetti il 10?"
        script = f"{lab} ({S._set(c)}): PSA 9 {eur(g9['value'], rate)}, PSA 10 {eur(g10['value'], rate)}, {rr} volte tanto."
        s = share10(c)
        scenes = [dict(t="statement", big=f"{rr} volte", small=f"{lab} · dal 9 al 10"),
                  dict(t="vs", a=dict(card=c["id"], label="PSA 9", sub=lab, value=eur(g9["value"], rate)),
                       b=dict(card=c["id"], label="PSA 10", sub=lab, value=eur(g10["value"], rate)), tag=f"{rr} volte")]
        if s is not None:
            scenes.append(dict(t="gauge", big=f"1 su {max(1, round(1 / s))}", value=s, small="prende PSA 10"))
        scenes.append(dict(t="question", text=close))
        out.append(_idea("grade_jump", c["id"], dict(kind="carta", name=lab), f"Il salto di voto: {lab}", hooks, scenes, [c["id"]],
                         [[c["id"], 10, eur(g10["value"], rate)], [c["id"], 9, eur(g9["value"], rate)]],
                         math.log(r) + 0.3 * math.log10(1 + g10["sales90"] + g9["sales90"]), _card_tags(c) + ["psa 9", "psa 10"],
                         c.get("lang"), script, close))
    return out


def worth_ideas(cards, held, rate):
    out = []
    for c in cards:
        gs = [(gr, priced(c, gr, held)) for gr in (10, 9, 8)]
        gs = [(gr, g) for gr, g in gs if g]
        if len(gs) < 3 or sum(g["sales90"] for _, g in gs) < 15:
            continue
        lab = NM(c)
        hooks = [f"Hai un {lab}? Ecco quanto vale oggi, voto per voto.",
                 f"{lab}: PSA 8, 9 o 10, quanto cambia?",
                 f"Il tuo {lab} in PSA 8 vale {eur(gs[2][1]['value'], rate)}. E in PSA 10?"]
        script = f"{lab} ({S._set(c)}): " + ", ".join(f"PSA {gr} {eur(g['value'], rate)}" for gr, g in gs) + "."
        close = "Che voto ha il tuo?"
        scenes = [dict(t="statement", big=lab, small=f"{S._set(c)} · quanto vale il tuo?"),
                  dict(t="ladder", card=c["id"], items=[dict(grade=gr, value=eur(g["value"], rate)) for gr, g in gs]),
                  dict(t="question", text=close)]
        out.append(_idea("worth", c["id"], dict(kind="carta", name=lab), f"Quanto vale il tuo {lab}", hooks, scenes, [c["id"]],
                         [[c["id"], gr, eur(g["value"], rate)] for gr, g in gs],
                         math.log10(1 + sum(g["sales90"] for _, g in gs)) + 0.3 * math.log10(gs[0][1]["value"]), _card_tags(c),
                         c.get("lang"), script, close))
    return out


def hidden_gem_ideas(cards, held, rate):
    out = []
    for c in cards:
        rp = c.get("rarity_price") or {}
        g = priced(c, 10, held)
        if not rp.get("gem") or not g:
            continue
        lab = NM(c)
        hooks = [f"{lab}: rara in PSA 10, ma costa meno di quanto dovrebbe.",
                 f"Solo {num(rp['pop10'])} PSA 10 di {lab}. Il prezzo? {eur(g['value'], rate)}.",
                 f"Una gemma nascosta del {c['series']}: {lab}."]
        script = (f"{lab} ({S._set(c)}): {num(rp['pop10'])} copie in PSA 10, meno della carta tipica della sua era "
                  f"({num(rp['pop10_med'])}), eppure il suo PSA 10 vale {eur(g['value'], rate)}, circa la metà di quanto "
                  "direbbe la sua rarità.")
        close = "La conoscevi?"
        scenes = [dict(t="statement", big="Gemma nascosta", small=f"{lab} · {S._set(c)}"),
                  dict(t="bars", title="Copie in PSA 10", items=[dict(label=lab, value=rp["pop10"], text=num(rp["pop10"])),
                                                                  dict(label="Carta tipica dell'era", value=rp["pop10_med"], text=num(rp["pop10_med"]))]),
                  dict(t="statement", big=eur(g["value"], rate), small="Slabprice PSA 10 di oggi"),
                  dict(t="question", text=close)]
        out.append(_idea("hidden_gem", c["id"], dict(kind="carta", name=lab), f"Gemma nascosta: {lab}", hooks, scenes, [c["id"]],
                         [[c["id"], 10, eur(g["value"], rate)]], -math.log(rp["x"]) + 0.2 * math.log10(1 + g["sales90"]),
                         _card_tags(c) + ["gemma"], c.get("lang"), script, close))
    return out


def duel_ideas(cards, caps, held, rate):
    by = {c["id"]: c for c in cards}

    def face(p):                                  # the Pokémon's heaviest slab with a picture and a price
        for t in p.get("top3") or []:
            c = by.get(t["id"])
            if c and priced(c, t["grade"], held):
                return c
        return None
    out = []
    ranked = sorted((caps or {}).items(), key=lambda x: x[1]["rank"])[:20]
    for (a, pa), (b, pb) in zip(ranked, ranked[1:]):
        ca, cb = face(pa), face(pb)
        if not (ca and cb):
            continue
        ta, tb = eur(pa["usd"], rate), eur(pb["usd"], rate)
        gap = pa["usd"] / pb["usd"]
        close = f"Chi è il numero {pa['rank']} tra un anno?"
        out.append(_idea("duel", f"pokemon:{a}:{b}", dict(kind="pokemon", name=f"{a} contro {b}"), f"{a} contro {b}",
                         [f"{a} contro {b}: chi vale di più in slab PSA?",
                          f"N.{pa['rank']} e n.{pb['rank']} per Market Cap: {a} e {b}.",
                          f"Tra {a} e {b} ci sono {eur(pa['usd'] - pb['usd'], rate)} di differenza."],
                         [dict(t="vs", a=dict(card=ca["id"], label=a, sub=f"n.{pa['rank']}", value=ta),
                               b=dict(card=cb["id"], label=b, sub=f"n.{pb['rank']}", value=tb), tag="Market Cap delle slab PSA"),
                          dict(t="bars", title="Market Cap", items=[dict(label=a, value=round(pa["usd"] * rate), text=ta, card=ca["id"]),
                                                                   dict(label=b, value=round(pb["usd"] * rate), text=tb, card=cb["id"])]),
                          dict(t="statement", big=f"{pa['cards']} contro {pb['cards']}", small="carte nel catalogo", card=ca["id"]),
                          dict(t="question", text=close, card=cb["id"])],
                         [ca["id"], cb["id"]], [], 3 - math.log(gap) - math.log10(pa["rank"]), [a, b, "pokemon"], "mix",
                         f"{a}: {ta}, {pa['cards']} carte. {b}: {tb}, {pb['cards']} carte.", close))
    return out


def _from_story(st, fmt, key, tags):
    """A weekly story (D347) as an idea of the engine."""
    nums = [st["numbers"]]
    return dict(id=f"{fmt}:{key}", format=fmt, format_name=FORMATS[fmt][0], tone=FORMATS[fmt][1], analysis=FORMATS[fmt][2],
                subject=dict(kind="storia", name=st["title"]), title=st["title"],
                hooks=[st["hook"], st["numbers"].split(". ")[0].rstrip(".") + ".", st["why"].split(". ")[0].rstrip(".") + "."], scenes=st["scenes"],
                cards=st["cards"], prices=[], raw=float(st["score"]) + 2, tags=sorted({t.lower() for t in tags if t}),
                lang="mix", dur=_dur(st["scenes"]),
                caption=f"{st['hook']}\n\n{' '.join(nums)} {st['why']}\n\n{st['close']}\nSlabprice di oggi su Slabwise, non è un consiglio d'acquisto.\n{TAGS}",
                voice=st["voice"], close=st["close"], check=bool(st.get("check")))


def story_ideas(cards, psa10_share, pop_history, rate, asof):
    by = {c["id"]: c for c in cards}
    out = []
    tags = lambda st: [t for k in st["cards"] if k in by for t in _card_tags(by[k])]
    for st in S.twin_gap(cards, rate):
        out.append(_from_story(st, "duel", "twin:" + ":".join(st["cards"]), tags(st) + ["giapponese", "inglese"]))
    # the PSA 10 share by era is told era by era by psa_share_ideas, each with the era's card
    for st in S.supply_price(cards, pop_history or {}, rate, asof):
        out.append(_from_story(st, "supply", ":".join(st["cards"]), tags(st) + ["popolazione"]))
    for st in S.jumps(cards, rate, asof) + S.new_highs(cards, rate, asof):
        out.append(_from_story(st, "news", st["kind"] + ":" + ":".join(st["cards"]), tags(st)))
    for i in out:                                # the Slabprices of today the story shows, for the check C13
        text = json.dumps(i["scenes"], ensure_ascii=False) + i["voice"]
        i["prices"] = [[k, g["grade"], eur(g["value"], rate)] for k in i["cards"] if k in by
                       for g in by[k]["grades"] if g.get("value") and eur(g["value"], rate) in text]
    # a story showing a price in Allerta prezzo (D349) stays out, like every other idea
    return [i for i in out if not any(S._g(by[k], gr).get("alert") or S._g(by[k], gr).get("off") for k, gr, _ in i["prices"])
            and all(by.get(k, {}).get("img") or by.get(k, {}).get("thumb") for k in i["cards"])]


def psa_share_ideas(psa10_share, cards=(), held=()):
    """One idea per era (the weekly story keeps only the era that lost the most); the era's most valuable PSA 10 as its face."""
    eras = (psa10_share or {}).get("eras") or {}
    out = []
    for e, v in eras.items():
        if not v.get("now") or not v.get("y1"):
            continue
        tops = sorted(((g["value"], c) for c in cards if c.get("series") == e and c.get("lang") == "en"
                       for g in [priced(c, 10, held)] if g), key=lambda x: -x[0])
        if not tops:
            continue
        face = tops[0][1]["id"]
        ch = v["now"] / v["y1"] - 1
        more = ch > 0
        one = max(1, round(1 / v["now"]))
        close = "Mandi ancora a gradare?"
        items = [dict(label=l, value=round(x, 4), text=p1(x)) for l, x in (("Primo periodo", v.get("start")), ("Un anno fa", v["y1"]), ("Oggi", v["now"])) if x]
        out.append(_idea("psa_share", f"era:{e}", dict(kind="era", name=e), f"PSA dà più 10 di prima? Era {e}",
                         [f"Era {e}: oggi PSA dà 10 a 1 carta su {one}.",
                          f"Un anno fa {art(p1(v['y1']))}, oggi {art(p1(v['now']))}: PSA è {'più generoso' if more else 'più severo'} sull'era {e}.",
                          f"Quante carte dell'era {e} prendono 10 oggi?"],
                         [dict(t="gauge", big=f"1 su {one}", value=v["now"], small=f"prende PSA 10 oggi · era {e}", card=face),
                          dict(t="bars", title=f"Quota di PSA 10 · {e}", items=items, card=face), dict(t="question", text=close, card=face)],
                         [face], [], abs(math.log(v["now"] / v["y1"])) * 3 + 1, [e, "era", "psa 10", "gem rate"], "mix",
                         f"Era {e}: tra gli slab PSA nuovi degli ultimi sei mesi {art(p1(v['now']))} è PSA 10; un anno prima {art(p1(v['y1']))}"
                         + (f", all'inizio {art(p1(v['start']))}." if v.get("start") else "."), close))
    return out


# ---------- the encyclopedia (spec docs/specs/2026-12-enciclopedia-reel.md) ----------

def _it_date_any(d):
    return _it_date(d) if d and len(d) == 10 else d[:4] if d else ""


def _faces(cards, held):
    """set key ("en:Base Set") -> its PSA 10s with a price, most valuable first."""
    out = {}
    for c in cards:
        g = priced(c, 10, held)
        if g:
            out.setdefault(f"{c.get('lang') or 'en'}:{c['set']}", []).append((g["value"], c, g))
    for k in out:
        out[k].sort(key=lambda x: -x[0])
    return out


def sapevi_ideas(enc, cards, held, rate):
    """One idea per curiosity we wrote: the hook, the card, the fact in our words, a question."""
    faces = _faces(cards, held)
    by = {c["id"]: c for c in cards}
    out = []
    for n, cu in enumerate(enc.get("curiosita") or []):
        if cu["kind"] == "set":
            fs = faces.get(cu["key"]) or []
            if not fs:
                continue
            v, c, g = fs[0]
            subj, tags = cu["key"].split(":", 1)[1], [cu["key"].split(":", 1)[1], "set"]
        elif cu["kind"] == "carta":
            c = by.get(cu["key"])
            g = priced(c, 10, held) if c else None
            if not g:
                continue
            subj, tags = NM(c), _card_tags(c)
        elif cu["kind"] in ("pokemon", "illustratore"):
            pool = [(gg["value"], cc, gg) for cc in cards for gg in [priced(cc, 10, held)] if gg and
                    (cc.get("pokemon") == cu["key"] if cu["kind"] == "pokemon" else
                     ((enc.get("carte") or {}).get(cc["id"].split("/")[0]) or {}).get("illustrator") == cu["key"])]
            if not pool:
                continue
            v, c, g = max(pool, key=lambda x: x[0])
            subj, tags = cu["key"], [cu["key"], cu["kind"]]
        else:
            continue
        close = "Lo sapevi?"
        scenes = [dict(t="text", text=cu["testo"], card=c["id"]),
                  dict(t="statement", big=eur(g["value"], rate), small=f"{NM(c)} · PSA 10 oggi", card=c["id"]),
                  dict(t="question", text=close, card=c["id"])]
        out.append(_idea("sapevi", f"{cu['kind']}:{cu['key']}:{n}", dict(kind=cu["kind"], name=subj), f"Lo sapevi? {subj}",
                         [cu["gancio"], f"Una cosa che pochi sanno su {subj}.", f"{subj}: la storia dietro la carta."], scenes,
                         [c["id"]], [[c["id"], 10, eur(g["value"], rate)]], 3 + math.log10(g["value"]),
                         tags + _card_tags(c), c.get("lang"), cu["testo"], close))
    return out


def giappone_ideas(enc, cards, held, rate):
    """Sets that came out in Japan long before the English release (Bulbapedia's dates)."""
    faces = _faces(cards, held)
    out = []
    for key, st in (enc.get("set") or {}).items():
        en, ja = st.get("en_release"), st.get("ja_release")
        if not (key.startswith("en:") and en and ja and len(en) == 10 and len(ja) == 10):
            continue
        days = (date.fromisoformat(en) - date.fromisoformat(ja)).days
        fs = faces.get(key) or []
        if days < 120 or not fs:
            continue
        v, c, g = fs[0]
        name = key[3:]
        gap = f"{days // 365} anni e {round(days % 365 / 30.4)} mesi" if days >= 730 else f"{round(days / 30.4)} mesi"
        jn = st.get("ja_name_en")
        if jn and (name.lower() in jn.lower() or jn.lower() in name.lower()):
            jn = None
        close = "Tu li compravi in inglese o in giapponese?"
        scenes = [dict(t="beforeafter", items=[dict(card=c["id"], label=name, a=dict(label="Giappone", val=_it_date(ja)),
                                                    b=dict(label="Inglese", val=_it_date(en)))]),
                  dict(t="statement", big=gap, small="di attesa per i collezionisti fuori dal Giappone", card=c["id"]),
                  dict(t="statement", big=eur(g["value"], rate), small=f"{NM(c)} · PSA 10 oggi", card=c["id"]),
                  dict(t="question", text=close, card=c["id"])]
        out.append(_idea("giappone", key, dict(kind="set", name=name), f"In Giappone prima: {name}",
                         [f"{name} è uscito in Giappone {gap} prima che da noi.",
                          f"In Giappone {name} si chiamava {jn}." if jn and jn != name else f"{name}: in Giappone c'era già dal {ja[:4]}.",
                          f"Quando {name} arrivò in inglese, in Giappone era già vecchio."],
                         scenes, [c["id"]], [[c["id"], 10, eur(g["value"], rate)]], days / 365 + math.log10(v) / 2,
                         [name, "set", "giappone"] + _card_tags(c), "en",
                         f"{name}: in Giappone il {_it_date(ja)}" + (f" come {jn}" if jn and jn != name else "") +
                         f", in inglese il {_it_date(en)}. Oggi il suo {NM(c)} in PSA 10 vale {eur(g['value'], rate)}.", close))
    return out


def illustratore_ideas(enc, cards, held, rate):
    """An illustrator's most valuable cards in PSA 10 (the illustrator from Bulbapedia's card pages)."""
    carte, ills = enc.get("carte") or {}, enc.get("illustratori") or {}
    who = {}
    for c in cards:
        a = (carte.get(c["id"].split("/")[0]) or {}).get("illustrator")
        g = priced(c, 10, held)
        if a and g:
            who.setdefault(a, []).append((g["value"], c, g))
    out = []
    for a, rows in who.items():
        if len(rows) < 3:
            continue
        rows.sort(key=lambda x: -x[0])
        seen, top = set(), []                     # one printing per card: Charizard 1st edition, not also its Shadowless
        for r in rows:
            b = r[1]["id"].split("/")[0]
            if b not in seen:
                seen.add(b)
                top.append(r)
        if len(top) < 3:
            continue
        top = top[:3]
        born = (ills.get(a) or {}).get("born")
        close = "Qual è la tua carta preferita di questo illustratore?"
        scenes = [dict(t="statement", big=a, small=(f"nato nel {born[:4]} · " if born else "") + f"{len(rows)} carte nel nostro catalogo", card=top[0][1]["id"]),
                  dict(t="trio", items=[dict(card=c["id"], rank=i + 1, label=NM(c), sub=f"{S._set(c)} · PSA 10", value=eur(g["value"], rate))
                                        for i, (v, c, g) in enumerate(top)]),
                  dict(t="question", text=close, card=top[1][1]["id"])]
        out.append(_idea("illustratore", a, dict(kind="illustratore", name=a), f"L'illustratore: {a}",
                         [f"Le carte più care disegnate da {a}.", f"Conosci {a}? Hai quasi sicuramente una sua carta.",
                          f"{NM(top[0][1])} l'ha disegnata {a}. E non è l'unica che vale tanto."],
                         scenes, [c["id"] for _, c, _ in top], [[c["id"], 10, eur(g["value"], rate)] for _, c, g in top],
                         math.log10(top[0][0]) + len(rows) / 40, [a, "illustratore"] + [t for _, c, _ in top for t in _card_tags(c)],
                         _lang([c for _, c, _ in top]),
                         f"{a}" + (f", nato nel {born[:4]}," if born else "") + " ha disegnato " +
                         ", ".join(f"{NM(c)} ({eur(g['value'], rate)} in PSA 10)" for _, c, g in top) + ".", close))
    return out


# ---------- the daily catalogue ----------

def daily_ideas(cards, psa10_share=None, pop_history=None, pokemon_cap=None, set_dates=None, rate=0.92, asof=None, enc=None):
    asof = asof or date.today()
    bad = {c["id"] for c in cards if S.doubtful(c)}
    groups = {}
    for c in cards:
        if c.get("lang") not in ("en", "ja"):
            continue
        groups.setdefault((c["lang"], set_of(c["id"])), []).append((c, priced(c, 10, bad)))
    ideas = (set_ideas(groups, set_dates or {}, rate) + era_ideas(groups, set_dates or {}, rate) + top10_ideas(cards, bad, rate)
             + pokemon_ideas(cards, pokemon_cap, bad, rate) + set_concentration(groups, rate) + gem_ideas(cards, bad, rate)
             + hardest_ideas(cards, bad, rate) + grade_jump_ideas(cards, bad, rate) + worth_ideas(cards, bad, rate)
             + hidden_gem_ideas(cards, bad, rate) + duel_ideas(cards, pokemon_cap, bad, rate) + psa_share_ideas(psa10_share, cards, bad))
    if enc:
        ideas += sapevi_ideas(enc, cards, bad, rate) + giappone_ideas(enc, cards, bad, rate) + illustratore_ideas(enc, cards, bad, rate)
    try:
        ideas += story_ideas([c for c in cards if c["id"] not in bad], psa10_share, pop_history, rate, asof)
    except Exception as e:                       # a story that fails does not stop the catalogue
        print(f"idee dalle storie non calcolate: {e}", flush=True)
    seen, kept = set(), []
    for i in ideas:
        if i["id"] not in seen:
            seen.add(i["id"])
            kept.append(i)
    out = []
    for f in FORMATS:                            # score: rank within the format (0–1) × the format's weight
        xs = sorted((i for i in kept if i["format"] == f), key=lambda i: -i["raw"])[:MAX_PER_FORMAT]
        for k, i in enumerate(xs):
            i["score"] = round(FORMAT_WEIGHT[f] * (1 - k / max(len(xs), 1)), 4)
            del i["raw"]
            out.append(i)
    rank = {}                                    # order: the best of every format first, then the second of every format...
    for i in sorted(out, key=lambda i: -i["score"]):
        rank[i["id"]] = sum(1 for j in out if j["format"] == i["format"] and j["score"] > i["score"])
    out.sort(key=lambda i: (rank[i["id"]], -FORMAT_WEIGHT[i["format"]]))
    return dict(asof=str(asof), rate=rate, n=len(out), formats={k: dict(name=v[0], tone=v[1], analysis=v[2]) for k, v in FORMATS.items()},
                ideas=out)


def scene_cards(idea):
    """Every card an idea shows, in its list and in its scenes."""
    out = set(idea["cards"])
    for sc in idea["scenes"]:
        for x in [sc] + list(sc.get("items") or []) + [sc.get("a") or {}, sc.get("b") or {}]:
            if isinstance(x, dict) and x.get("card"):
                out.add(x["card"])
    return out


def price_mismatches(catalogue, cards):
    """Every price of every idea against the card's Slabprice in euros (C13). Returns the mismatches."""
    by = {c["id"]: c for c in cards}
    rate = catalogue["rate"]
    bad = []
    for i in catalogue["ideas"]:
        for cid, grade, shown in i.get("prices") or []:
            g = S._g(by.get(cid) or {}, grade)
            if not g or eur(g["value"], rate) != shown or g.get("alert") or g.get("off"):
                bad.append((i["id"], cid, grade, shown))
    return bad


def load_encyclopedia(folder):
    """data/enciclopedia/*.json -> {"set": ..., "carte": ..., "pokemon": ..., "illustratori": ..., "curiosita": [...]}."""
    import os
    out = {}
    for k in ("set", "carte", "pokemon", "illustratori", "curiosita"):
        p = os.path.join(folder, f"{k}.json")
        if os.path.exists(p):
            out[k] = json.load(open(p, encoding="utf-8"))
    return out
