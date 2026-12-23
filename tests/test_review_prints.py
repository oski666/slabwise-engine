from io import StringIO
import pytest
from scripts.review_prints import inspect, review, scenario, vocabulary

CARDS = {k: dict(id=k, n=n, no="14", set="Example", tot=size) for k, n, size in [
    ("ja:p-promos-14", "Examplemon", None), ("test", "Othermon", "108")]}


@pytest.mark.parametrize("key,title,reason", [
    ("ja:p-promos-14", "Examplemon 014/172", "number_suffix"),
    ("ja:p-promos-14", "Examplemon 014/P", "no_signal"),
    ("ja:p-promos-14", "Examplemon 14", "no_signal"),
    ("test", "Othermon 014/108", "no_signal"),
    ("test", "Othermon 014/171", "number_suffix"),
    ("test", "Othermon Deck #014 Examplemon", "deck_species"),
    ("test", "Examplemon 014", "other_species"),
    ("test", "Othermon World Championships 14", "no_signal"),
    ("test", "", "insufficient"),
    ("test", "PSA 10 Mint", "insufficient"),
])
def test_identity(key, title, reason):
    assert inspect(CARDS[key], title, CARDS, vocabulary(CARDS)) == reason


@pytest.mark.parametrize("title,expected", [
    ("Charizard 30th 4/102", "no_signal"),
    ("Charizard 30C 004/102", "no_signal"),
    ("Charizard Classic Collection 4/102 2026", "no_signal"),
    ("Charizard Classic Collection 4/102", "insufficient"),
    ("Charizard 4/102 2026", "insufficient"),
    ("Charizard 30th 4/102 4/159", "number_suffix"),
    ("Charizard 30th 4/159", "number_suffix"),
    ("Zapdos 30th 4/102", "other_species"),
])
def test_printed_reprint_number(title, expected):
    card = dict(id="30th-c-004", n="Charizard", no="004", tot="30")
    assert inspect(card, title, {}, {"zapdos"}) == expected
    assert inspect(dict(card, id="other"), "Charizard 30th 4/102", {}, set()) == "number_suffix"


@pytest.mark.parametrize("target,expected", [
    ("Charizard G LV.X", "no_signal"), ("Charmeleon", "deck_species"),
    ("Zapdos", "deck_species")])
def test_deck_subject_after_number(target, expected):
    card = dict(id="test", n="Charizard G LV.X", no="2")
    title = "Charizard Half Deck #002 " + target
    assert inspect(card, title, {}, {"charizard", "charmeleon", "zapdos"}) == expected


def test_decisions_and_price_independence():
    row = dict(card="test/1st", title="Examplemon 014", item_id="x")
    out = StringIO()
    result = review([row, dict(row, price_usd=1), dict(row, excluded="manual"),
                     dict(row, confirmed="1")], CARDS, out)
    assert result == {"rows": 4, "decided": 2, "other_species": 2}
    assert out.getvalue().splitlines()[0] == out.getvalue().splitlines()[1]


def test_individual_scenario():
    assert scenario(dict(value=90, pull=-.1, in_use=True)) == 100
    assert scenario(dict(value=110, pull=.1, in_use=True)) == 100
    assert scenario(dict(value=110, pull=.1, in_use=False)) is None


def test_leading_zero_and_incomplete_denominator():
    card = dict(CARDS["test"], tot="86", n="Othermon ex")
    assert inspect(card, "Othermon 014/086", CARDS, set()) == "no_signal"
    assert inspect(card, "Othermon 014/08", CARDS, set()) == "insufficient"
    assert inspect(card, "Othermon 014/123", CARDS, set()) == "number_suffix"
