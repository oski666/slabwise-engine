import json
from pathlib import Path

from scripts import card_requests as cr

ROOT = Path(__file__).resolve().parents[1]
CID = "30th-c-004"


def test_reimport_charizard(monkeypatch):
    wrong = dict(name="Genesect EX", hp=170, types=["Grass"], image="wrong", localId="004")
    monkeypatch.setattr(cr, "get", lambda url: wrong)
    c = cr.card_details("en", CID)
    assert (c["name"], c["illustrator"], c["hp"], c["types"]) == (
        "Charizard", "Mitsuhiro Arita", 120, ["Fire"])
    assert "image" not in c
    assert cr.tcgdex("en", CID)["name"] == "Charizard"
    assert cr.card_details("ja", CID) == wrong
    assert cr.card_details("en", "30th-c-005") == wrong


def test_catalogue_charizard():
    cards = json.loads((ROOT / "prototype/data/cards.json").read_text("utf8"))
    c, = [x for x in cards if x["id"] == CID]
    assert (c["n"], c["ill"], c["hp"], c["ty"]) == (
        "Charizard", "Mitsuhiro Arita", "120", ["Fire"])
    entry = json.loads((ROOT / "data/catalogue_extra.json").read_text("utf8"))[CID]
    assert (entry[0], entry[2]) == ("charizard", 4)
