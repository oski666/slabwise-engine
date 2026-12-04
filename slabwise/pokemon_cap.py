"""Market Cap of a Pokémon (D359, docs/specs/2026-12-ricerca-pokemon.md, lavoro B).

One rule, computed once in Python and read by everyone (the RWND, the creator pack, the #pokemon page): for every card
with a `pokemon` (D324: English and Japanese cards of the Pokémon with more than 10 cards in the catalogue), for every
grade with `value` and `pop`, without `off` and without `stale`, sum `value * pop`. No other exclusion and no rounding
before the end. It never changes a value.

P16 asks every market cap to show its concentration, its coverage and how much of a change comes from prices and how
much from new slabs; so each Pokémon also gets the weight of its 3 heaviest card-grades and, when the PSA populations
of a past date (`since`, a weekly snapshot) are given, the change since that date split in the two parts:
  price part  = sum over grades of (value - value_then) * pop_then
  slabs part  = sum over grades of value * (pop - pop_then)
with value_then the grade's weekly value on that date (its `history`; today's value when the history does not reach
back, so no price change is invented) and pop_then from the snapshot (today's population when the snapshot lacks that
card or grade, so no slab change is invented). The two parts add up exactly to the whole change.
A population that was not read again after that date says nothing about new slabs: the split is published only when at
least half of the Pokémon's Market Cap comes from cards whose population was read on or after `since` (`pop_read`,
{card id: YYYY-MM-DD}); `slabs_seen` tells that share. (4 Dec 2026: the populations are read again for few cards, so
for now the split stays out of the page.)
"""
from collections import defaultdict


def _counted(g):
    return bool(g.get("value") and g.get("pop") and not g.get("off") and not g.get("stale"))


def pokemon_caps(cards, pop_then=None, since=None, pop_read=None):
    """{name: {"usd", "cards", "rank", "top3": [{"id", "grade", "usd"}], "top3_share", and with pop_then
    "ch", "ch_price", "ch_slabs"}}. `cards` are the cards of real.json; `pop_then` is {card id: {grade: pop}} on the
    date `since` (YYYY-MM-DD)."""
    cap = defaultdict(float)
    rows = defaultdict(list)
    n_cards = defaultdict(int)
    then = defaultdict(float)
    price = defaultdict(float)
    slabs = defaultdict(float)
    seen = defaultdict(float)
    for c in cards:
        p = c.get("pokemon")
        if not p:
            continue
        n_cards[p] += 1                                   # as the RWND counts them: every card of the Pokémon
        old = (pop_then or {}).get(c["id"]) or {}
        for g in c.get("grades") or []:
            if not _counted(g):
                continue
            v, n = g["value"], g["pop"]
            cap[p] += v * n
            rows[p].append((v * n, c["id"], g["grade"]))
            if pop_then is not None:
                n0 = old.get(str(g["grade"]), old.get(g["grade"]))
                n0 = n if n0 is None else n0
                h = [r for r in (g.get("history") or []) if r[1] and (since is None or r[0] <= since)]
                v0 = h[-1][1] if h and since is not None else v
                then[p] += v0 * n0
                price[p] += (v - v0) * n0
                slabs[p] += v * (n - n0)
                if since is not None and ((pop_read or {}).get(c["id"]) or "") >= since:
                    seen[p] += v * n
    out = {}
    for rank, p in enumerate(sorted(cap, key=lambda k: -cap[k]), 1):
        top = sorted(rows[p], reverse=True)[:3]
        d = dict(usd=round(cap[p]), cards=n_cards[p], rank=rank,
                 top3=[dict(id=i, grade=gr, usd=round(u)) for u, i, gr in top],
                 top3_share=round(sum(u for u, _, _ in top) / cap[p], 4))
        if pop_then is not None and then[p] > 0:
            d["slabs_seen"] = round(seen[p] / cap[p], 4)
        if pop_then is not None and then[p] > 0 and seen[p] >= 0.5 * cap[p]:
            d.update(ch=round(cap[p] / then[p] - 1, 4), ch_price=round(price[p] / then[p], 4),
                     ch_slabs=round(slabs[p] / then[p], 4))
        out[p] = d
    return out


def cap_of(cards, name):
    """The unrounded sum for one Pokémon, for the checks (scripts/coherence_check.py, C12)."""
    return sum(g["value"] * g["pop"] for c in cards if c.get("pokemon") == name
               for g in c.get("grades") or [] if _counted(g))
