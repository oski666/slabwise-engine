"""Release dates of the catalogue's sets, for the timelines of the reels (spec docs/specs/2026-12-reel-storie.md).

Reads the sets of the published cards (real.json) and asks TCGdex (registered in DATA_SOURCES) for each set's
release date, in the card's language. Writes data/set_dates.json: {"en:base1": {"date": "1999-01-09", "name": "Base Set"}, ...}.
Sets TCGdex does not know stay out: a reel never shows a date we have not read.

Usage: python scripts/set_dates.py [real.json]
"""
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "set_dates.json")


def set_of(card_id):
    """The same rule as the site (app.html setOf): ja:/zh: prefix and card number removed."""
    return re.sub(r"-[^-]+$", "", re.sub(r"^(?:ja|zh):", "", card_id.split("/")[0]))


def fetch(lang, sid):
    url = f"https://api.tcgdex.net/v2/{lang}/sets/{sid}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "slabwise"}), timeout=20) as r:
            d = json.load(r)
    except Exception:
        return None
    date = d.get("releaseDate")
    return dict(date=date, name=d.get("name")) if date and re.match(r"^\d{4}-\d{2}-\d{2}$", date) else None


def main(path):
    cards = json.load(open(path))["cards"]
    want = sorted({(c.get("lang") or "en", set_of(c["id"])) for c in cards if (c.get("lang") or "en") in ("en", "ja")})
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    out = dict(old)
    for lang, sid in want:
        key = f"{lang}:{sid}"
        if key in out:
            continue
        got = fetch(lang, sid)
        if got:
            out[key] = got
        time.sleep(0.2)
    json.dump(dict(sorted(out.items())), open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"date di uscita: {len(out)} set su {len(want)} del catalogo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "prototype", "data", "real.json"))
