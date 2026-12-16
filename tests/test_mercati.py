"""Prezzo per mercato (D394): market groups, the 5-sale threshold, the interval and the D302 copy rule."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import mercati  # noqa: E402

COSTS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "costi_mercato.json")))


def _sales(rows):
    s = pd.DataFrame(rows, columns=["item_id", "date", "card", "grade", "price_usd", "venue", "cert"])
    s["mk"] = s["venue"].map(mercati.market_of)
    return s


def test_market_groups():
    assert mercati.market_of("snkrdunk_fixed") == "jp" and mercati.market_of("cardova") == "jp"
    assert mercati.market_of("fanatics") == "aste" and mercati.market_of("Goldin") == "aste"
    assert mercati.market_of("ebay") == "mkt" and mercati.market_of("alt") == "mkt"


def test_threshold_interval_and_outliers():
    D = {"cards": [{"id": "x", "grades": [{"grade": 10, "value": 100.0}]}]}
    rows = [(f"e{i}", "2026-12-01", "x", 10, 100 + i, "ebay", None) for i in range(6)]
    rows += [(f"j{i}", "2026-12-01", "x", 10, 80, "cardova", None) for i in range(4)]       # only 4: no row
    rows += [("big", "2026-12-01", "x", 10, 1000, "ebay", None)]                              # x10: left out
    st = mercati.build(D, _sales(rows), COSTS)
    mk = D["cards"][0]["grades"][0]["mk"]
    assert set(mk) == {"mkt"} and mk["mkt"][0] == 6
    n, med, lo, hi = mk["mkt"]
    assert lo <= med <= hi and 100 <= lo and hi <= 105
    assert st == {"cells": 1, "two_markets": 0} and D["mercati"]["paesi"]["IT"]["iva"] == 22


def test_d302_copy_rule(tmp_path):
    rows = [dict(item_id=f"tc:{i}", date="2026-12-01", card="x", grade=10, price_usd=100, venue="snkrdunk_fixed") for i in range(3)]
    rows += [dict(item_id=f"snk:{i}", date="2026-12-02", card="x", grade=10, price_usd=100, venue="snkrdunk_fixed") for i in range(2)]
    p = tmp_path / "s.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    s = mercati.load(str(p), {"x"}, "2026-11-01")
    assert len(s) == 3 and s["item_id"].str.startswith("tc:").all()


def _landed(p, mk, cc, C=COSTS):
    """The page's landedOf, mirrored to check the cost table gives sane numbers."""
    P = C["paesi"][cc]
    z, o, ins = P["zona"], C["origine"][mk], p * C["assicurazione_pct"] / 100
    if z == "US" and o == "US":
        return p + C["spedizione"]["US"]["US"] + ins
    ship = C["spedizione"][o][z] + ins
    Z = C["zone"][z]
    duty = Z["dazio_fisso"] if p <= Z["soglia"] else p * Z["dazio_pct"] / 100
    return p + ship + duty + (p + ship + duty) * P["iva"] / 100 + P["gestione"]


def test_landed_costs():
    assert np.isclose(_landed(1000, "mkt", "US"), 1000 + 10 + 10)                 # no border
    it = _landed(1000, "jp", "IT")
    assert np.isclose(it, (1000 + 40 + 27) * 1.22 + 8)                            # 30 + 1% shipping, 2.7% duty, 22% VAT
    assert _landed(100, "jp", "IT") < _landed(100, "mkt", "IT")                    # cheaper shipping from Japan
    assert all(_landed(500, "jp", cc) > 500 for cc in COSTS["paesi"])
