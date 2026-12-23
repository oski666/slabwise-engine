"""Slab-Meter volume (D409). After the site build: puts the newest fully collected week in place of the last one, which
is still being filled, and works the score out again. The other three parts stay as the builder wrote them (D194).
Presentation only: no value changes (P12). Runs after the builder, so the D228 calibration and the D244 chain do not see it.

  PYTHONPATH=. python scripts/slabmeter.py prototype/data/real.json data/raw/sales_all.csv
"""
import json
import os
import sys

import pandas as pd

from slabwise.meter import STALE_PREFIX, rescore, volume


def weekly(path):
    """Clean sales per week (the builder's weeks), day of the last sale and first day of week 0."""
    from slabwise.identity import identity_layer
    from slabwise.sources.csv_sales import load_sales_csv
    t0 = pd.to_datetime(pd.read_csv(path, usecols=["date"])["date"], utc=True, format="mixed").min().normalize()
    sales, _ = load_sales_csv(path)
    clean, _ = identity_layer(sales, None, verify_certs=False)
    live = ~clean["item_id"].astype(str).str.startswith(STALE_PREFIX)
    return clean[live].groupby("week").size().to_dict(), float(clean["day"].max()), t0


def main():
    real, sales_csv = sys.argv[1:3]
    D = json.load(open(real))
    if not D.get("slabmeter"):
        print("slab-meter: assente, niente da fare")
        return
    counts, last_day, t0 = weekly(sales_csv)
    w, now, base, ratio = volume(counts, last_day)
    day = lambda d: str((t0 + pd.Timedelta(days=int(d))).date())  # noqa: E731
    before = D["slabmeter"]
    D["slabmeter"] = rescore(before, now, base, ratio, day(7 * w), day(7 * w + 6))
    tmp = real + ".tmp"
    json.dump(D, open(tmp, "w"), ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, real)
    print("slab-meter prima", before)
    print("slab-meter dopo ", D["slabmeter"], "· rapporto", round(ratio, 3))


if __name__ == "__main__":
    main()
