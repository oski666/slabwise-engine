"""The reel ideas engine (spec docs/specs/2026-12-reel-storie.md, METHOD 8d)."""
import json

from slabwise import reel_ideas as R
from slabwise.stories import eur

RATE = 0.9


def _g(grade, value, pop, sales90=12, **kw):
    return dict(grade=grade, value=value, lo=value * 0.9, hi=value * 1.1, pop=pop, sales_all=40, sales90=sales90, off=False,
                stale=False, ch30=0.01, ch90=0.02, history=[], **kw)


def _card(i, set_id="base1", set_name="Base Set", value=1000.0, pop10=100, total=1000, lang="en", pokemon=None, series="Vintage"):
    pre = "ja:" if lang == "ja" else ""
    return dict(id=f"{pre}{set_id}-{i}", name=f"Carta {i}", img=f"img/{set_id}-{i}.webp", set=set_name, series=series, lang=lang, tot=102, pokemon=pokemon,
                psa_total=total, grades=[_g(10, value, pop10), _g(9, value / 4, pop10 * 5), _g(8, value / 8, pop10 * 6)])


def _cards():
    cs = [_card(i, value=1000.0 * (i + 1), pop10=40 * (i + 1), total=2000, pokemon="Pikachu" if i % 2 else "Eevee") for i in range(12)]
    cs += [_card(i, "neo1", "Neo Genesis", value=500.0 + i, pop10=10 + i, total=600, pokemon="Pikachu") for i in range(6)]
    cs += [_card(i, "base2", "Jungle", value=300.0 + i, pop10=20 + i, total=400) for i in range(3)]
    return cs


DATES = {"en:base1": dict(date="1999-01-09", name="Base Set"), "en:base2": dict(date="1999-06-16", name="Jungle"), "en:neo1": dict(date="2000-12-16", name="Neo Genesis")}


def test_priced_rules():
    c = _card(1)
    assert R.priced(c, 10, set())
    assert R.priced(c, 10, {c["id"]}) is None                    # a card in doubt (H7)
    for k, v in (("off", True), ("stale", True), ("alert", {"state": "x"}), ("sales_all", 0)):
        d = json.loads(json.dumps(c))
        d["grades"][0][k] = v
        assert R.priced(d, 10, set()) is None, k


def test_article():
    assert R.art("1,1%") == "l'1,1%" and R.art("8,0%") == "l'8,0%" and R.art("11%") == "l'11%"
    assert R.art("0,4%") == "lo 0,4%" and R.art("12,5%") == "il 12,5%" and R.art("3,6%") == "il 3,6%"


def test_catalogue_formats_and_prices():
    cs = _cards()
    cat = R.daily_ideas(cs, None, {}, None, DATES, RATE)
    fmts = {i["format"] for i in cat["ideas"]}
    assert {"set", "era", "top10", "gem", "hardest", "grade_jump", "worth"} <= fmts
    assert R.price_mismatches(cat, cs) == []
    ids = [i["id"] for i in cat["ideas"]]
    assert len(ids) == len(set(ids))
    for i in cat["ideas"]:
        assert 0 <= i["score"] <= 1.2 and len(i["hooks"]) == 3 and i["scenes"] and i["dur"] in (15, 30, 45)
        assert i["scenes"][-1]["t"] == "question" or i["format"] in ("news", "duel", "supply", "psa_share")


def test_prices_are_slabprice_in_euros():
    cs = _cards()
    cat = R.daily_ideas(cs, None, {}, None, DATES, RATE)
    s = next(i for i in cat["ideas"] if i["id"] == "set:en:base1")
    top = max(cs[:12], key=lambda c: c["grades"][0]["value"])
    assert s["prices"][0] == [top["id"], 10, eur(top["grades"][0]["value"], RATE)]
    cat["ideas"][0]["prices"] = [[top["id"], 10, "1 €"]] if cat["ideas"][0]["prices"] else []
    if cat["ideas"][0]["prices"]:
        assert R.price_mismatches(cat, cs)


def test_alert_keeps_card_out():
    cs = _cards()
    top = max(cs[:12], key=lambda c: c["grades"][0]["value"])
    top["grades"][0]["alert"] = {"state": "in verifica"}
    cat = R.daily_ideas(cs, None, {}, None, DATES, RATE)
    assert all(not (k == top["id"] and g == 10) for i in cat["ideas"] for k, g, _ in i["prices"])


def test_hardest_needs_300_slabs():
    cs = _cards()
    for c in cs[12:]:
        c["psa_total"] = 299                      # Neo Genesis under the threshold: no ranking, no gem idea
    cat = R.daily_ideas(cs, None, {}, None, DATES, RATE)
    assert not [i for i in cat["ideas"] if i["format"] == "hardest" and "neo genesis" in i["tags"] and i["subject"]["kind"] == "set"]
    assert not [i for i in cat["ideas"] if i["format"] == "gem" and i["cards"][0].startswith("neo1")]


def test_gem_compares_with_its_set():
    cs = _cards()
    cat = R.daily_ideas(cs, None, {}, None, DATES, RATE)
    g = next(i for i in cat["ideas"] if i["format"] == "gem" and i["cards"] == ["base1-0"])
    c = cs[0]
    one = round(1 / (c["grades"][0]["pop"] / c["psa_total"]))
    assert g["scenes"][0]["big"] == f"1 su {one}"


def test_no_source_names():
    cs = _cards()
    text = json.dumps(R.daily_ideas(cs, None, {}, None, DATES, RATE), ensure_ascii=False).lower()
    for w in ("tcgcharts", "gemrate", "goldin", "fanatics", "tcgdex", "pricecharting", "130point", "elite fourum"):
        assert w not in text


def test_era_timeline_in_date_order():
    cs = _cards()
    cat = R.daily_ideas(cs, None, {}, None, {**DATES, "en:neo2": dict(date="2001-06-01", name="x")}, RATE)
    eras = [i for i in cat["ideas"] if i["format"] == "era"]
    for e in eras:
        tl = next(s for s in e["scenes"] if s["t"] == "timeline")["items"]
        assert [x["date"] for x in tl] == sorted(x["date"] for x in tl)


def test_every_reel_shows_cards_with_pictures():
    cs = _cards()
    cs[3].pop("img")                                   # a card with no picture never enters a reel
    cat = R.daily_ideas(cs, None, {}, None, DATES, RATE)
    pics = {c["id"] for c in cs if c.get("img")}
    for i in cat["ideas"]:
        shown = R.scene_cards(i)
        assert shown, i["id"]
        assert shown <= pics, (i["id"], shown - pics)


def test_encyclopedia_formats():
    cs = _cards()
    enc = dict(set={"en:Base Set": dict(en_release="1999-01-09", ja_release="1996-10-20", ja_name_en="Expansion Pack", url="u")},
               carte={c["id"]: dict(illustrator="Mitsuhiro Arita") for c in cs[:6]}, illustratori={"Mitsuhiro Arita": dict(born="1970-01-12")},
               curiosita=[dict(kind="set", key="en:Base Set", gancio="Un gancio di prova abbastanza lungo.", testo="Un testo di prova " * 5)])
    cat = R.daily_ideas(cs, None, {}, None, DATES, RATE, enc=enc)
    fm = {i["format"] for i in cat["ideas"]}
    assert {"sapevi", "giappone", "illustratore"} <= fm
    assert R.price_mismatches(cat, cs) == []
    g = next(i for i in cat["ideas"] if i["format"] == "giappone")
    assert "2 anni e 3 mesi" in g["hooks"][0]
    ill = next(i for i in cat["ideas"] if i["format"] == "illustratore")
    assert len({k.split("/")[0] for k in ill["cards"]}) == 3
