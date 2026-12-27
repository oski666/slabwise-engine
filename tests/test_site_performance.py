"""Regression checks for the site build fast paths."""
import json
import pandas as pd

from prototype.character import load as character
from slabwise.sources.csv_sales import load_sales_csv


def test_origin_preserves_utc_day_and_legacy_interface(tmp_path):
    path = tmp_path / "input.csv"
    path.write_text("item_id,date,card,grade,price_usd,venue\n"
                    "b,2026-03-03,base1-4,9,1800,ebay\n"
                    "a,2026-03-02T00:15:00+02:00,base1-4,8,1050,ebay\n")
    legacy, ids = load_sales_csv(path)
    sales, cards, origin = load_sales_csv(path, with_origin=True)
    pd.testing.assert_frame_equal(legacy, sales)
    assert ids == cards and origin == pd.Timestamp("2026-03-01", tz="UTC")


def test_character_cache_refreshes_and_recovers(tmp_path, monkeypatch):
    folder = tmp_path / "source"
    folder.mkdir()
    source = folder / "character.json"
    cache = tmp_path / "cache"
    monkeypatch.setenv("SLABWISE_ART_CACHE", str(cache))
    calls = []

    def render(folder):
        calls.append(folder)
        return dict(name="Slabby", svg=source.read_text(), font="", css="")

    monkeypatch.setattr(character, "_render", render)
    source.write_text("first")
    assert character.load(folder) == character.load(folder)
    assert len(calls) == 1
    next(cache.glob("*.json")).write_text("{")
    assert character.load(folder)["svg"] == "first"
    source.write_text("second")
    assert character.load(folder)["svg"] == "second"
    assert len(calls) == 3
