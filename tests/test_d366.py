"""D366: cards of the ranking the search by name missed (Classic Collection, Ancient Mew, Futsal)."""
from slabwise.series import series_of
from slabwise.sources import auction_titles as at
from slabwise.sources.csv_sales import era_of


def test_eras_of_new_sets():
    assert series_of("miscp-001") == "Vintage" and era_of("miscp-001", {}) == "wotc"
    assert series_of("fut2020-1") == "Spada e Scudo" and era_of("fut2020-1", {}) == "sm_swsh"


def test_own_words_are_not_excluded():
    at.CATALOGUE["miscp-001"] = (r"ancient mew", r"promo|movie|miscellaneous", 1, (1999, 2000))
    assert at.accept_assigned("2000 Pokemon Movie Promo Ancient Mew PSA 10", "miscp-001")[0]
    assert not at.accept_assigned("2000 Pokemon Movie Promo Ancient Mew PSA 10", "basep-8")[0]
    at.CATALOGUE["30th-c-001"] = (r"charizard", r"30th|classic collection", 1, (2026, 2027))
    assert at.accept_assigned("2026 Pokemon 30th Celebration Classic Collection Charizard #1 PSA 10", "30th-c-001")[0]


def test_d367_named_keys():
    import json, os, re, sys
    sys.path.insert(0, "scripts")
    import card_requests as cr
    src = open("scripts/candidates.py").read()
    g = dict(re=re, os=os, json=json, cr=cr, ROOT="/nonexistent", cr_load=lambda p, d: d)
    exec(src[src.index("JA_PROMO_CODE = "):src.index("def ranking(")], g)
    c = lambda n, sn, se, sl, no, cs: dict(name=n, set=dict(name=sn, series=se, slug=sl), cardNumber=no, slug=cs)
    assert g["ja_only_key"](c("Shining Mew", "Unnumbered Promos", "Other", "unnumbered-promos-japanese", None, "shining-mew")) == "ja:unnumbered-promos-shining-mew"
    assert g["ja_only_key"](c("Pikachu (Art Academy, Y. Fujishima)", "XY Promos", "XY", "xy-promos-japanese", None, "pikachu-aa")) == "ja:xy-p-pikachu-aa"
    assert g["ja_only_key"](c("Eevee", "Unnumbered Promos", "Other", "unnumbered-promos-japanese", None, "eevee")) is None
    assert g["ja_only_key"](c("Gengar", "Lost Link", "LEGEND", "lost-link-japanese", "15", "gengar-15")) == "ja:lost-link-15"
    assert g["ja_named_entry"](c("Pikachu (Art Academy, Y. Fujishima)", "XY Promos", "XY", "x", None, "p"))[3] == r"\bart\W*academy\b"


def test_d369_reverse_word_belongs_to_the_reverse_printing():
    at.CATALOGUE["lc-74"] = (r"eevee", r"legendary\W*coll", 74, (2002, 2003))
    t = "2002 Pokemon Legendary Collection Reverse Holo Eevee #74 PSA 9 MINT"
    assert at.accept_assigned(t, "lc-74/reverse")[0]
    assert not at.accept_assigned(t, "lc-74")[0]


def test_d370_japanese_variant_number():
    t = "Pokemon Dragonite 1st Edition Expedition JP Holo Card 126/128 PSA 9"
    assert at.accept_assigned(t.lower(), "ja:base-expansion-pack-126/1st")[1] != "numero diverso"


def test_d377_own_word_of_the_only_printing():
    from scripts import card_requests as cr
    from slabwise.sources import auction_titles as at
    cr.temp_entry(dict(name="Entei", set="Wizards Black Star Promos", no="34", year=2001), "en", "basep-34")
    cr.temp_entry(dict(name="Charizard", set="SM Black Star Promos", no="SM158", year=2018), "en", "smp-SM158")
    assert at.accept_assigned("Pokemon Black Star Promo 3 Movie Reverse Holo Entei #34 PSA 10 GEM MINT", "basep-34")[0]
    assert at.accept_assigned("Pokemon Team Up Prerelease Promo Charizard Holo #SM158 PSA 10 GEM MINT", "smp-SM158")[0]
    assert not at.accept_assigned("Pokemon Sun and Moon Black Star Promo Team Up Prerelease Staff Holo Charizard #SM158 PSA 10", "smp-SM158")[0]
