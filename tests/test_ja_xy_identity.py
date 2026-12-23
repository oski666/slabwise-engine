import json
from pathlib import Path

import pytest

from slabwise.sources.auction_titles import match_japanese

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "prototype/data"
CARDS = {c["id"]: c for c in json.loads((DATA / "cards_ja.json").read_bytes())}
EXTRA = json.loads((ROOT / "data/catalogue_ja_extra.json").read_bytes())


@pytest.mark.parametrize("key,name,number,group,wrong", [
    ("ja:s12-033", "Gengar EX", "033/088", "Phantom Gate", "Regieleki V 033/098"),
    ("ja:s12-105", "M Rayquaza EX", "105/171", "The Best of XY", "Skuntank V 105/098"),
    ("ja:sv4a-043", "M Tyranitar EX", "043/081", "Bandit Ring", "Quaquaval ex 043/190"),
    ("ja:the-best-of-xy-43", "M Mewtwo EX", "043/171", "The Best of XY", "M Tyranitar EX 043/081"),
])
def test_japanese_xy_identity(key, name, number, group, wrong):
    card = CARDS[key]
    assert card["set"] == group
    assert [int(card["no"]), card["tot"]] == list(map(int, number.split("/")))
    assert EXTRA[key][1:3] == [int(card["no"]), card["tot"]]
    if key != "ja:the-best-of-xy-43":
        assert card["n"] == name + " (giapponese)"
        assert not (card.get("img") or "").endswith(key.replace(":", "_") + ".webp")
    for title in (name, name.replace(" EX", "-EX")):
        assert match_japanese(f"Japanese {title} {number} PSA 10")[0] == key
    assert match_japanese(f"Japanese {wrong} PSA 10")[0] != key


def test_legacy_keys_do_not_trigger_tcgdex_lookup(monkeypatch):
    from scripts import ja_audit

    def unexpected(*args):
        pytest.fail("A legacy key must not be used to fetch a different print")

    monkeypatch.setattr(ja_audit, "tcgdex_card", unexpected)
    for key in ("ja:s12-033", "ja:s12-105", "ja:sv4a-043"):
        assert ja_audit.check(CARDS[key], None, {})[0] is None
