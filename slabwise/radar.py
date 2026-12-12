"""Radar delle carte (scheda 2026-12-radar-carte, D381, D382, D384): the PSA 7-10 sales whose title names no card of
the catalogue are kept, not thrown away, so the radar can later read them against the full list of cards.
They never enter the prices: this module only collects and writes them."""
import csv
import gzip
import os
from collections import Counter

_rows = []
_seen = set()


def note(title, grade, price, date, source, sale_id=None):
    """Called where match_title finds no card of the catalogue ("nessuna carta…"), not where it is ambiguous."""
    try:
        g = int(grade)
    except (TypeError, ValueError):
        return
    if g not in (7, 8, 9, 10) or not title or not price:
        return
    key = sale_id or (source, title, str(date)[:10], price)
    if key in _seen:
        return
    _seen.add(key)
    _rows.append((str(date)[:10], source, g, round(float(price), 2), " ".join(str(title).split()), sale_id or ""))


def unmatched(reason) -> bool:
    return bool(reason) and str(reason).startswith("nessuna carta")


def counts():
    return Counter(r[1] for r in _rows)


def write(path):
    """data/raw/radar/non_assegnate.csv.gz in the private repository."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path, "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "source", "grade", "price_usd", "title", "sale_id"])
        w.writerows(sorted(_rows))
    return len(_rows)
