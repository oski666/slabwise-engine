"""The reels' encyclopedia (spec docs/specs/2026-12-enciclopedia-reel.md): the facts of Bulbapedia's infoboxes.

Reads the raw pages that scripts/bulbapedia.py keeps in the private data and writes, in data/enciclopedia/, only facts
(dates, names, numbers, the illustrator, the reprints): no sentence of Bulbapedia's text. The Italian curiosities are
written by us in data/enciclopedia/curiosita.json and checked by tests/test_enciclopedia.py.

Usage: python scripts/enciclopedia.py <slabwise-data folder>
"""
import gzip
import json
import os
import re
import sys
from datetime import datetime

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "data", "enciclopedia")
WIKI = "https://bulbapedia.bulbagarden.net/wiki/"


def field(text, name):
    m = re.search(rf"^\|\s*{name}\s*=([^\n]*)", text, re.M)
    return plain(m.group(1)) if m else None


def plain(v):
    """Wiki markup to plain text: [[a|b]] -> b, {{TCG|x}} -> x, no tags."""
    v = re.sub(r"<[^>]+>", " ", v or "")
    v = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", v)
    v = re.sub(r"\{\{(?:TCG|p|m|game|e|t|type)\|(?:[^|}]*\|)?([^|}]+)\}\}", r"\1", v)
    v = re.sub(r"\{\{[^}]*\}\}", "", v)
    v = re.sub(r"'''?", "", v)
    return " ".join(v.split()) or None


def iso(d):
    for fmt in ("%B %d, %Y", "%B %Y", "%Y"):
        try:
            x = datetime.strptime(re.sub(r"(\d)(st|nd|rd|th)", r"\1", d.strip()), fmt)
            return x.strftime("%Y-%m-%d" if fmt == "%B %d, %Y" else "%Y-%m" if fmt == "%B %Y" else "%Y")
        except (ValueError, AttributeError):
            pass
    return None


def num(v):
    m = re.match(r"\d+", v or "")
    return int(m.group()) if m else None


def sections(text):
    return [s.strip() for s in re.findall(r"^==+\s*([^=]+?)\s*==+", text, re.M)]


def trivia_n(text):
    i = text.find("==Trivia")
    if i < 0:
        return 0
    j = text.find("\n==", i + 9)
    return len(re.findall(r"^\*", text[i:j if j > 0 else None], re.M))


def load(folder, kind):
    p = os.path.join(folder, "data", "raw", "bulbapedia", f"{kind}.json.gz")
    return json.load(gzip.open(p, "rt", encoding="utf-8")) if os.path.exists(p) else {}


def main(folder):
    os.makedirs(OUT, exist_ok=True)
    sets = {}
    for k, p in load(folder, "sets").items():
        t = p["text"]
        decks = [plain(x) for x in re.findall(r"^\|deck\d+=([^\n]+)", t, re.M) if plain(x)]
        sets[k] = dict(title=p["title"], url=WIKI + p["title"].replace(" ", "_"), ja_name=field(t, "jasetname"),
                       ja_name_en=field(t, "transsetname"), en_release=iso(field(t, "enrelease") or ""),
                       ja_release=iso(field(t, "jarelease") or ""), en_cards=num(field(t, "encards")), ja_cards=num(field(t, "jacards")),
                       decks=decks, trivia=trivia_n(t), fetched=p["fetched"])
    cards = {}
    for k, p in load(folder, "carte").items():
        t = p["text"]
        cap = field(t, "caption") or ""
        ill = re.search(r"Illus\.\s*(.+)$", cap)
        reprints = [plain(x) for x in re.findall(r"^\|recaption\d+=([^\n<]+)", t, re.M)]
        cards[k] = dict(title=p["title"], url=WIKI + p["title"].replace(" ", "_"), illustrator=ill.group(1).strip() if ill else None,
                        ja_name=field(t, "jname"), species=field(t, "species"), reprints=[r for r in reprints if r],
                        trivia=trivia_n(t), fetched=p["fetched"])
    mons = {}
    for k, p in load(folder, "pokemon").items():
        t = p["text"]
        mons[k] = dict(title=p["title"], url=WIKI + p["title"].replace(" ", "_"), ndex=num(field(t, "ndex")),
                       ja_name=field(t, "jname"), ja_romaji=field(t, "tmname"), category=field(t, "category"),
                       type1=field(t, "type1"), type2=field(t, "type2"), generation=num(field(t, "generation")),
                       trivia=trivia_n(t), fetched=p["fetched"])
    ills = {}
    for k, p in load(folder, "illustratori").items():
        t = p["text"]
        born = re.search(r"born\s+(?:on\s+)?([A-Z][a-z]+ \d{1,2}, \d{4}|\d{4})", t)
        ills[k] = dict(title=p["title"], url=WIKI + p["title"].replace(" ", "_"), ja_name=field(t, "jname"),
                       born=iso(born.group(1)) if born else None, trivia=trivia_n(t), fetched=p["fetched"])
    for name, d in (("set", sets), ("carte", cards), ("pokemon", mons), ("illustratori", ills)):
        json.dump(dict(sorted(d.items())), open(os.path.join(OUT, f"{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{name}: {len(d)}")


if __name__ == "__main__":
    main(sys.argv[1])
