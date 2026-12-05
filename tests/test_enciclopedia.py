"""The reels' encyclopedia (spec docs/specs/2026-12-enciclopedia-reel.md): our curiosities are ours, short and sourced."""
import json
import os
import re

HERE = os.path.join(os.path.dirname(__file__), "..", "data", "enciclopedia")
KIND_FILE = {"set": "set", "carta": "carte", "pokemon": "pokemon", "illustratore": "illustratori"}


def _load(name):
    return json.load(open(os.path.join(HERE, f"{name}.json"), encoding="utf-8"))


def test_curiosities_have_a_source_page():
    for cu in _load("curiosita"):
        assert cu["kind"] in KIND_FILE, cu
        assert cu["key"] in _load(KIND_FILE[cu["kind"]]), cu["key"]           # its Bulbapedia page, for the link
        assert _load(KIND_FILE[cu["kind"]])[cu["key"]]["url"].startswith("https://bulbapedia.bulbagarden.net/wiki/")


def test_curiosities_are_short_and_ours():
    for cu in _load("curiosita"):
        assert 20 <= len(cu["gancio"]) <= 110, cu["gancio"]
        assert 60 <= len(cu["testo"]) <= 420, cu["testo"]
        t = (cu["gancio"] + " " + cu["testo"]).lower()
        assert "bulbapedia" not in t
        # written in Italian: a run of 8 English words would be a sentence copied from the source
        assert not re.search(r"\b(?:the|is|was|of|and|in|to|a|with|which|that)\b(?:\W+\w+){7}", " ".join(
            w for w in re.findall(r"[a-zà-ù']+", t) if w in {"the", "is", "was", "of", "and", "to", "with", "which", "that"})), t


def test_facts_files_have_no_prose():
    for name in ("set", "carte", "pokemon", "illustratori"):
        for k, v in _load(name).items():
            for f, x in v.items():
                assert not (isinstance(x, str) and len(x) > 160), (name, k, f)
