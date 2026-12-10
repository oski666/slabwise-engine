"""H4 of the health bulletin in detail (10 Dec 2026): the groups of 3 or more sales of one card and grade on the same day
at the same price above 500 dollars, after the identity layer, with where each one comes from. The detail (item ids,
titles, certs) goes to the private repository (data/raw/eccezioni/doppioni.json); the log only says the counts.

  PYTHONPATH=. python scripts/dup_report.py data/raw/sales_all.csv data/raw/eccezioni/doppioni.json
"""
import collections
import json
import sys

import pandas as pd

from slabwise.identity import identity_layer
from slabwise.sources.csv_sales import load_sales_csv

src, out = sys.argv[1], sys.argv[2]
sales, cards = load_sales_csv(src)
clean, _ = identity_layer(sales, None, verify_certs=False)
print("vendite dopo il livello d'identità:", len(clean), flush=True)
raw = pd.read_csv(src, usecols=["item_id", "date", "card", "grade", "price_usd", "venue", "cert", "title"], dtype=str)
clean = clean[clean["price"] > 500]
clean = clean.assign(dd=clean["day"].astype(float).floordiv(1).astype(int), cid=clean["card"].map(lambda i: cards[int(i)]),
                     pp=clean["price"].round(2))
cand = []
for key, sub in clean.groupby(["cid", "grade", "dd", "pp"]):
    if len(sub) >= 3:
        cand.append((key, list(sub["item_id"])))
need = {i for _, ids in cand for i in ids}
raw = raw[raw["item_id"].isin(need)].drop_duplicates("item_id").set_index("item_id")
groups = []
for (c, g, d, p), ids in cand:
    rows = []
    for iid in ids:
        r = raw.loc[iid] if iid in raw.index else None
        rows.append(dict(item_id=iid, venue=None if r is None else r["venue"], cert=None if r is None else r["cert"],
                         date=None if r is None else r["date"], title=None if r is None else r["title"]))
    groups.append(dict(card=c, grade=int(g), day=d, price=float(p), n=len(ids), rows=rows))
json.dump(groups, open(out, "w"), ensure_ascii=False, indent=1)
kinds = collections.Counter()
for gr in groups:
    pre = sorted({str(r["item_id"]).split(":")[0] for r in gr["rows"]})
    same_title = len({r["title"] for r in gr["rows"]}) == 1
    certs = {r["cert"] for r in gr["rows"] if r["cert"] and str(r["cert"]) != "nan"}
    kinds[(len(pre), "stesso titolo" if same_title else "titoli diversi", f"{len(certs)} cert")] += 1
print(f"gruppi: {len(groups)} su {len({g['card'] for g in groups})} carte; vendite coinvolte: {sum(g['n'] for g in groups)}")
for k, n in kinds.most_common():
    print(f"  fonti diverse {k[0]} · {k[1]} · {k[2]}: {n}")
