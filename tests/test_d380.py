"""D380: Shining Mew sold with the number printed on it (#151); the Random Basic Pack promo's own word."""
from slabwise.sources import auction_titles as at


def setup_module():
    at.JA_CATALOGUE["ja:unnumbered-promos-shining-mew"] = ("shining mew", 151, -1, r"promo|\bpromo|unnumbered|no\W*number")
    at.JA_CATALOGUE["ja:l-p-004"] = ("gyarados", 4, -1, r"\blegend\W*promos\b")


def test_shining_mew_number():
    ok, _ = at.accept_assigned("2001 Pokemon Japanese Promo CoroCoro Comics Holo #151 Shining Mew - PSA GEM MT 10",
                               "ja:unnumbered-promos-shining-mew")
    assert ok
    ok, why = at.accept_assigned("2001 Pokemon Japanese Promo Shining Mew #150 PSA 10", "ja:unnumbered-promos-shining-mew")
    assert not ok and why == "numero diverso"


def test_random_basic_pack_word():
    assert at.accept_assigned("2009 Pokemon Japanese Promo Random Basic Pack Holo Gyarados #4 PSA 10 GEM MINT", "ja:l-p-004")[0]
    assert not at.accept_assigned("2009 Pokemon Japanese Booster Pack sealed Gyarados #4", "ja:l-p-004")[0]
    # the word is the promo's only: another Japanese card with "pack" in the title stays excluded
    at.JA_CATALOGUE["ja:l-p-005"] = ("entei", 5, -1, r"\blegend\W*promos\b")
    assert not at.accept_assigned("2009 Pokemon Japanese Promo Random Basic Pack Holo Entei #5 PSA 10", "ja:l-p-005")[0]
