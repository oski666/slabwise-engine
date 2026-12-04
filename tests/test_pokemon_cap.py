"""D359: the Market Cap of a Pokémon (slabwise/pokemon_cap.py) and the RWND that reads it."""
from collections import defaultdict

from slabwise import rwnd
from slabwise.pokemon_cap import cap_of, pokemon_caps


def _g(grade, value, pop, **kw):
    return dict(grade=grade, value=value, pop=pop, **kw)


CARDS = [
    dict(id="a", pokemon="Charizard", grades=[_g(10, 1000, 10, history=[["2026-11-09", 800], ["2026-11-16", 900]]),
                                              _g(9, 100, 50), _g(8, 50, 0), _g(7, 40, 5, off=True)]),
    dict(id="b", pokemon="Charizard", grades=[_g(10, 500, 4, stale=True), _g(9, 200, 3, history=[["2026-11-16", 250]])]),
    dict(id="c", pokemon="Charizard", grades=[]),
    dict(id="d", pokemon="Pikachu", grades=[_g(10, 300, 20)]),
    dict(id="e", grades=[_g(10, 9999, 99)]),
]


def test_rule_and_counts():
    caps = pokemon_caps(CARDS)
    # a: 1000*10 + 100*50 (grade 8 has no pop, grade 7 is off); b: only grade 9 (grade 10 is stale)
    assert caps["Charizard"]["usd"] == 1000 * 10 + 100 * 50 + 200 * 3
    assert caps["Charizard"]["cards"] == 3                     # every card of the Pokémon, as the RWND counts them
    assert caps["Pikachu"]["usd"] == 6000
    assert "e" not in caps and len(caps) == 2
    assert [caps[p]["rank"] for p in ("Charizard", "Pikachu")] == [1, 2]
    assert caps["Charizard"]["top3"][0] == dict(id="a", grade=10, usd=10000)
    assert caps["Charizard"]["top3_share"] == 1.0              # only 3 counted card-grades
    assert cap_of(CARDS, "Charizard") == caps["Charizard"]["usd"]


def test_split_adds_up_and_needs_fresh_populations():
    then = {"a": {"10": 8, "9": 50}, "b": {"9": 3}}
    caps = pokemon_caps(CARDS, then, "2026-11-16", {"a": "2026-11-20"})
    c = caps["Charizard"]
    v_then = 900 * 8 + 100 * 50 + 250 * 3
    assert c["ch"] == round(15600 / v_then - 1, 4)
    assert abs(c["ch_price"] + c["ch_slabs"] - c["ch"]) < 2e-4
    assert c["ch_slabs"] == round(1000 * 2 / v_then, 4)
    assert c["slabs_seen"] == round(15000 / 15600, 4)
    # populations not read again since the snapshot: no split, only how much was seen
    stale = pokemon_caps(CARDS, then, "2026-11-16", {})["Charizard"]
    assert "ch" not in stale and stale["slabs_seen"] == 0


def _old_pokemon_screens(cards, start):
    """The RWND point 8 as it was before D359, to check that its output does not change."""
    cap, cap0, capq = defaultdict(float), defaultdict(float), defaultdict(float)
    for c in cards:
        if not c.get("pokemon"):
            continue
        for g in c.get("grades") or []:
            if g.get("value") and g.get("pop") and not g.get("off") and not g.get("stale"):
                cap[c["pokemon"]] += g["value"] * g["pop"]
                if not g.get("alert"):
                    capq[c["pokemon"]] += g["value"] * g["pop"]
                a = rwnd._at([r for r in (g.get("history") or []) if r[1]], start)
                if a and not g.get("alert"):
                    cap0[c["pokemon"]] += a[1] * g["pop"]
    out = {}
    if cap:
        k = max(cap, key=cap.get)
        out["pokemon_top"] = dict(name=k, usd=round(cap[k]), cards=sum(1 for c in cards if c.get("pokemon") == k))
        rise = [(capq[p] / cap0[p] - 1, p) for p in cap if cap0.get(p) and capq[p] >= 1e6]
        if rise:
            ch, p = max(rise)
            out["pokemon_rise"] = dict(name=p, ch=round(ch, 4), usd=round(cap[p]))
    return out


def test_rwnd_unchanged():
    big = [dict(id=f"x{i}", name="X", set="S", no=str(i), lang="en", series="Vintage", pokemon=p,
                grades=[_g(10, v, 1000, history=[["2026-01-02", v / 2], ["2026-06-01", v]],
                           **({"alert": dict(ref=100, peak=200, since="2026-10-01", state="corsa")} if i == 3 else {}))])
           for i, (p, v) in enumerate([("Mew", 3000), ("Mew", 1500), ("Eevee", 4000), ("Eevee", 200), ("Lugia", 2500)])]
    real = dict(asof="2026-12-04", cards=big)
    new = rwnd.compute(real, None, 2026, set())
    old = _old_pokemon_screens(big, "2026-01-01")
    assert new.get("pokemon_top") == old["pokemon_top"]
    assert new.get("pokemon_rise") == old.get("pokemon_rise")
