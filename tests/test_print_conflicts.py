import pytest
from slabwise.sources.print_conflicts import conflict, quarantine


@pytest.mark.parametrize("key,title,expected", [
    ("challenge-from-the-darkness-94", "Yamabuki City Gym Deck #094 Sabrina’s Gengar PSA 9", True),
    ("challenge-from-the-darkness-94", "Challenge from the Darkness #94 Sabrina's Gengar", False),
    ("awakening-legends-121", "Hanada City Gym Deck #121 Misty's Starmie", True),
    ("awakening-legends-124", "Yamabuki City Gym Deck #124 Sabrina's Jynx", True),
    ("garchomp-vs-charizard-sp-deck-kit-charizard-2/1st", "Charizard Half Deck #002 Charizard G LV.X", False),
    ("garchomp-vs-charizard-sp-deck-kit-charizard-2", "Charizard & Ho-Oh EX Deck #002 Charmeleon", True),
    ("advent-of-arceus-17", "Charizard & Ho-Oh EX Deck #017 Miltank", True),
    ("advent-of-arceus-17", "Charizard & Ho-Oh EX Deck #018 Miltank", False),
    ("sv4a-043", "M Mewtwo EX 043/171", True),
    ("sv4a-043", "M Mewtwo EX and Tyranitar Best of XY", False),
    ("sv4a-043", "M Tyranitar EX 043/081", False),
    ("s12-033", "Gengar EX 033/089 Phantom Gate", False),
    ("sv4a-043", None, False),
])
def test_conflict(key, title, expected):
    assert conflict("ja:" + key, title) is expected


def test_manual_and_idempotent():
    rows = [dict(item_id=str(i), card="ja:sv4a-043", title="M Mewtwo EX 043/171") for i in range(4)]
    rows[1]["confirmed"] = "1"
    rows[2]["excluded"] = "other"
    decisions = {"3": {"stato": "confermata"}}
    assert sum(quarantine(rows, decisions).values()) == 1
    assert not quarantine(rows, decisions)
    assert rows[0]["excluded"].startswith("D407")
    assert rows[2]["excluded"] == "other"
    assert all("excluded" not in rows[i] for i in (1, 3))
