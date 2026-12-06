"""Eras of the market (D154, aligned with the public era indices of the hobby): the same groups for the site's tiles,
lists and indices. The set is still written on every card. Promo sets stay in the catalogue but out of the era and
general indices (is_promo)."""
import re

ERAS = ["Vintage", "Classica", "Di mezzo", "Moderna", "Spada e Scudo", "Scarlatto e Violetto"]   # D255: Contemporanea split
SERIES = [("basep", "Vintage"), ("base", "Vintage"), ("gym", "Vintage"), ("neo", "Vintage"), ("si", "Vintage"), ("bog", "Vintage"), ("lc", "Vintage"),
          ("ecard", "Classica"), ("ex", "Classica"), ("pop", "Classica"), ("np", "Classica"),
          ("dp", "Di mezzo"), ("pl", "Di mezzo"), ("hgss", "Di mezzo"), ("col", "Di mezzo"), ("bw", "Di mezzo"), ("ru1", "Di mezzo"), ("dv1", "Di mezzo"),
          ("xy", "Moderna"), ("g1", "Moderna"), ("dc", "Moderna"), ("sm", "Moderna"),
          ("swsh", "Spada e Scudo"), ("cel", "Spada e Scudo"), ("sv", "Scarlatto e Violetto"), ("me", "Scarlatto e Violetto"),
          ("30th", "Scarlatto e Violetto"),
          ("miscp", "Vintage"), ("fut", "Spada e Scudo")]   # D366: Ancient Mew, Pokémon Futsal; D361: Legendary Collection, Dragon Vault, 30th Celebration
# D211: Japanese printings follow the era of their English counterparts. Modern Japanese set codes are short codes
# (sv2a, m2a, s6a, sm11b, xy8, bw7); the vintage sets have names in our ids (expansion-pack, jungle, mystery-of-the-fossils,
# gold-silver-to-a-new-world, challenge-from-the-darkness...): Vintage. Until D211 every Japanese printing that was not
# "ja:sm" was labelled "Contemporanea", vintage ones included.
JA_SERIES = ((r"^ja:sv(?:\d|-p-)", "Scarlatto e Violetto"), (r"^ja:m(?:\d|-p-)", "Scarlatto e Violetto"), (r"^ja:s(?:\d|-p-)", "Spada e Scudo"),   # D255
             (r"^ja:sm(?:\d|-p-)", "Moderna"), (r"^ja:xy(?:\d|-p-)", "Moderna"), (r"^ja:bw(?:\d|-p-)", "Di mezzo"),
             (r"^ja:dp(?:\d|-p-)", "Di mezzo"), (r"^ja:l-p-", "Di mezzo"))   # D361: LEGEND Promos   # D231: the promo series (sv-p, m-p, s-p, sm-p, xy-p, bw-p, dp-p) too


# D269: Japanese cards of modern expansions with no English twin have the set's tcgcharts name in their id
# ("ja:expansion-pack-20th-anniversary-11"); their era comes from the set's tcgcharts series, written by
# scripts/candidates.py in ja_set_eras.json next to this file.
import json as _json
import os as _os
try:
    JA_SET_ERAS = _json.load(open(_os.path.join(_os.path.dirname(__file__), "ja_set_eras.json")))
except (OSError, ValueError):
    JA_SET_ERAS = {}
TC_SERIES_ERA = {"Scarlet & Violet": "Scarlatto e Violetto", "Mega Evolution": "Scarlatto e Violetto", "Sword & Shield": "Spada e Scudo",
                 "Sun & Moon": "Moderna", "XY": "Moderna", "Black & White": "Di mezzo", "HeartGold & SoulSilver": "Di mezzo",
                 "Platinum": "Di mezzo", "Diamond & Pearl": "Di mezzo",
                 "LEGEND": "Di mezzo", "ADV": "Classica"}      # D367: the HeartGold & SoulSilver years; the ex years


# D336/D338: Chinese (simplified) printings, "zh:<tcgcharts set slug>-<number>". Their sets are all modern; the era of
# each set by hand from its English counterpart (Gem Pack and Collection 151 are Chinese-only Scarlet & Violet sets).
ZH_SET_ERAS = {"gem-pack": "Scarlatto e Violetto", "collection-151": "Scarlatto e Violetto", "sv-p": "Scarlatto e Violetto",
               "bonus-round": "Scarlatto e Violetto", "fearless-terastal": "Scarlatto e Violetto",
               "polychromatic-gathering": "Spada e Scudo", "marine-shadow": "Spada e Scudo", "dynamax-clash": "Spada e Scudo",
               "shining-synergy": "Moderna", "lillies-support": "Moderna"}
is_asian = lambda cid: str(cid).startswith(("ja:", "zh:"))  # noqa: E731  D338: a Japanese or Chinese printing
lang_of = lambda cid: "ja" if str(cid).startswith("ja:") else "zh" if str(cid).startswith("zh:") else "en"  # noqa: E731


def series_of(cid):
    if cid.startswith("zh:"):
        slug = cid.split("/")[0][3:]
        return next((lab for pre, lab in ZH_SET_ERAS.items() if slug.startswith(pre)), "Scarlatto e Violetto")
    if cid.startswith("ja:"):
        slug = cid.split("/")[0].rsplit("-", 1)[0][3:]
        if slug in JA_SET_ERAS:
            return JA_SET_ERAS[slug]
        return next((lab for pat, lab in JA_SERIES if re.match(pat, cid)), "Vintage")
    return next((lab for pre, lab in SERIES if cid.startswith(pre)), "Altro")


is_promo = lambda cid: bool(re.match(r"^[a-z]+p-|^(?:ja|zh):[a-z]+-p-", cid.split("/")[0])) or cid.startswith("svp-")  # noqa: E731  Black Star Promos
