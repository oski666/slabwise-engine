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
    ("test", "Othermon World Championships 14", "edition_marker"),
    ("test", "", "insufficient"),
    ("test", "PSA 10 Mint", "insufficient"),
])
def test_identity(key, title, reason):
    assert inspect(CARDS[key], title, CARDS, vocabulary(CARDS)) == reason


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


@pytest.mark.parametrize("word", ["McDonald's", "McDonald’s", "McDonalds"])
def test_print_spelling(word):
    card = dict(CARDS["test"], set="McDonald's Pokémon-e Minimum Pack")
    title = f"Othermon {word} 014/108"
    assert inspect(card, title, {}, set()) == "no_signal"
    assert inspect(CARDS["test"], title, {}, set()) == "edition_marker"
    assert inspect(card, title.replace("108", "172"), {}, set()) == "number_suffix"


def test_csv_false_flags():
    row = dict(card="test", title="Examplemon 014", excluded="0", confirmed="false")
    assert review([row], CARDS, StringIO())["other_species"] == 1


@pytest.mark.parametrize("label,no,title,reason", [
    ("Sabrina's Gengar", "94", "Yamabuki City Gym Deck #94 Sabrina’s Gengar PSA 9", "edition_marker"),
    ("Sabrina's Jynx", "124", "Yamabuki City Gym Deck #124 Sabrina's Jynx", "edition_marker"),
    ("Starmie", "121", "Hanada City Gym Deck #121 Misty's Starmie", "edition_marker"),
    ("Sabrina's Gengar", "94", "Yamabuki City Gym Deck #94 Sabrina's Jynx", "deck_species"),
    ("Charizard G LV.X", "2", "Half Deck #002 Charizard G LV.X-Holo", "insufficient"),
    ("Charizard", "17", "Charizard Classic Deck #017 Miltank", "deck_species"),
])
def test_deck_label(label, no, title, reason):
    card = dict(n=label, no=no, set_en="Expansion")
    species = {"sabrina", "misty", "charizard", "miltank", "jynx"}
    assert inspect(card, title, {}, species) == reason
