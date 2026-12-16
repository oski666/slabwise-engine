"""Prezzo per mercato (D394, spec docs/specs/2026-12-prezzo-per-mercato.md). After the site build, for every card x grade
and each market group with at least 5 sales in the last 90 days: the number of sales, their median and a 90% bootstrap
interval of that median. Presentation only: no value changes (P12). Runs after the builder, so the D228 calibration and
the D244 chain do not see it. The landed cost per buyer country is computed in the page from data/costi_mercato.json,
which is copied into real.json as D["mercati"].

  PYTHONPATH=. python scripts/mercati.py prototype/data/real.json data/raw/sales_all.csv data/costi_mercato.json

Sales used: the recorded sales of the CSV that the source did not exclude, without hidden Best Offer prices (the shown
price is the asking one), within a factor 4 of the Slabprice (a wider gap is a different object or a typo more often than
a market), one sale per certificate and day, and for the Japanese fixed-price market one copy per card x grade x week
(the D302 rule: the copy with more sales wins).
"""
import json
import sys

import numpy as np
import pandas as pd

MARKET = {"snkrdunk_fixed": "jp", "cardova": "jp",
          "fanatics": "aste", "goldin": "aste", "heritage": "aste", "pristine": "aste"}   # everything else: "mkt"
MIN_N = 5
DAYS = 90
B = 1000


def market_of(venue: str) -> str:
    return MARKET.get(str(venue).lower(), "mkt")


def median_ci(p: np.ndarray, rng) -> tuple[float, float, float]:
    """Median and 90% bootstrap interval of the median."""
    med = float(np.median(p))
    bs = np.median(rng.choice(p, size=(B, len(p)), replace=True), axis=1)
    return med, float(np.percentile(bs, 5)), float(np.percentile(bs, 95))


def load(sales_csv: str, ids: set, since: str) -> pd.DataFrame:
    cols = ["item_id", "date", "card", "grade", "price_usd", "venue", "cert", "best_offer_hidden", "excluded"]
    parts = []
    for ch in pd.read_csv(sales_csv, usecols=lambda c: c in cols, chunksize=400_000, low_memory=False, dtype={"cert": str}):
        ch = ch[(ch["date"].astype(str) >= since) & ch["card"].astype(str).isin(ids)]
        if "excluded" in ch:
            ch = ch[ch["excluded"].isna() | (ch["excluded"].astype(str) == "")]
        if "best_offer_hidden" in ch:
            ch = ch[~ch["best_offer_hidden"].astype(str).str.lower().isin(("true", "1", "yes"))]
        parts.append(ch)
    s = pd.concat(parts) if parts else pd.DataFrame(columns=cols)
    if "cert" not in s:
        s["cert"] = None
    s["card"] = s["card"].astype(str)
    s["grade"] = pd.to_numeric(s["grade"], errors="coerce")
    s["price_usd"] = pd.to_numeric(s["price_usd"], errors="coerce")
    s = s[s["grade"].isin((7, 8, 9, 10)) & (s["price_usd"] > 0)].copy()
    s["grade"] = s["grade"].astype(int)
    s["mk"] = s["venue"].map(market_of)
    s["day"] = s["date"].astype(str).str[:10]
    # one sale per certificate and day (the same slab seen twice)
    has = s["cert"].notna() & (s["cert"].astype(str).str.len() > 3)
    s = pd.concat([s[has].drop_duplicates(["card", "grade", "cert", "day"]), s[~has]])
    # D302: Japanese fixed-price sales come from two copies of the same feed; per card x grade x week keep the larger one
    jpf = s["venue"].astype(str).str.lower() == "snkrdunk_fixed"
    if jpf.any():
        f = s[jpf].copy()
        f["src"] = f["item_id"].astype(str).str.split(":").str[0]
        f["wk"] = pd.to_datetime(f["day"]).dt.to_period("W").astype(str)
        n = f.groupby(["card", "grade", "wk", "src"]).size().rename("n").reset_index()
        best = n.sort_values("n", ascending=False).drop_duplicates(["card", "grade", "wk"])
        f = f.merge(best[["card", "grade", "wk", "src"]], on=["card", "grade", "wk", "src"])
        s = pd.concat([s[~jpf], f.drop(columns=["src", "wk"])])
    return s


def build(D: dict, s: pd.DataFrame, costs: dict, seed: int = 394) -> dict:
    rng = np.random.default_rng(seed)
    val = {(c["id"], g["grade"]): g.get("value") for c in D["cards"] for g in c.get("grades", [])}
    s = s.assign(v=[val.get(k) for k in zip(s["card"], s["grade"])])
    s = s[s["v"].notna() & (s["v"] > 0)]
    s = s[np.abs(np.log(s["price_usd"] / s["v"])) <= np.log(4)]
    out = {}
    for (cid, gr, mk), x in s.groupby(["card", "grade", "mk"]):
        if len(x) < MIN_N:
            continue
        med, lo, hi = median_ci(x["price_usd"].to_numpy(float), rng)
        out.setdefault((cid, gr), {})[mk] = [int(len(x)), round(med, 2), round(lo, 2), round(hi, 2)]
    n_cells = n_two = 0
    for c in D["cards"]:
        for g in c.get("grades", []):
            g.pop("mk", None)
            m = out.get((c["id"], g["grade"]))
            if m:
                g["mk"] = m
                n_cells += 1
                n_two += len(m) >= 2
    D["mercati"] = costs
    return dict(cells=n_cells, two_markets=n_two)


def main():
    real, sales_csv, costs_path = sys.argv[1:4]
    D = json.load(open(real))
    costs = json.load(open(costs_path))
    ids = {c["id"] for c in D["cards"]}
    last = max((g.get("last_sale") or "" for c in D["cards"] for g in c.get("grades", [])), default="")
    since = str((pd.Timestamp(last or pd.Timestamp.utcnow().date()) - pd.Timedelta(days=DAYS)).date())
    s = load(sales_csv, ids, since)
    stats = build(D, s, costs)
    json.dump(D, open(real, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"mercati: {stats['cells']} voti con almeno un mercato da {MIN_N} vendite, {stats['two_markets']} con due o più (dal {since})")


if __name__ == "__main__":
    main()
