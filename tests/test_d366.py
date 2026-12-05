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
