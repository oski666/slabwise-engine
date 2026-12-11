"""Protocol §79 (D378): certs read from the titles of tcgcharts sales, with or without.

Usage: SLABWISE_TITLE_CERT=1 (sales CSV built with it)
       PYTHONPATH=. python scripts/chain_check.py data/raw/sales_all.csv data/raw/era_map.json results/real/chains.json

Part 1 (numbers only): how many sales get a cert from the title, how many copies are sold more than once, on which
venues, after how many days and with what price step. Part 2: the cards touched (a cert seen at least twice, one of
the sales read from tcgcharts) are run forward twice with the adopted engine, once with the title certs and once
without; every sale of the version without (all of them) is compared with the value made 2-6 weeks before (h = 4,
as in §21): median absolute log error and coverage of the 80% range. Cluster bootstrap by card (§18).
"""
import collections
import json
import sys

import numpy as np

from slabwise.calibrate import calibrate_clean
from slabwise.identity import identity_layer
from slabwise.model import LatentValueModel
from slabwise.schema import GRADE_INDEX
from slabwise.sources.csv_sales import era_of, load_sales_csv
from slabwise.stats import cluster_bootstrap_diff

path, era_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
H = 4
sales, cards = load_sales_csv(path)
era_map = json.load(open(era_path))
eras = sorted(set(era_map.values()))
era = np.array([eras.index(era_of(c, era_map)) for c in cards])
C, E = len(cards), len(eras)
TC = ("ebay:", "tc-")   # tcgcharts rows: eBay sales keep the "ebay:" id, the other venues "tc-<venue>:"
title = sales["item_id"].astype(str).str.startswith(TC) & sales["cert"].notna()
res = {"sales": int(len(sales)), "with_cert": int(sales["cert"].notna().sum()), "title_cert": int(title.sum())}

with_c, rem_c = identity_layer(sales, None, verify_certs=False)
no = sales.copy()
no.loc[title, "cert"] = None
without, rem_o = identity_layer(no, None, verify_certs=False)
DUP = "duplicato (stesso cert, altra fonte)"
res["duplicates_found"] = int((rem_c["reason"] == DUP).sum() - (rem_o["reason"] == DUP).sum())

# part 1: chains of the same cert among the clean sales
k = with_c[with_c["cert"].notna()].sort_values("day")
venue_pair, gaps, steps = collections.Counter(), [], []
for cert, g in k.groupby("cert"):
    if len(g) < 2:
        continue
    d, p, v = g["day"].to_numpy(float), g["price"].to_numpy(float), g["venue"].astype(str).to_numpy()
    for i in range(1, len(g)):
        gaps.append(d[i] - d[i - 1])
        steps.append(p[i] / p[i - 1])
        venue_pair[f"{v[i - 1]} -> {v[i]}"] += 1
rep = k.groupby("cert").size()
res["chains"] = {"copies_with_cert": int(len(rep)), "copies_sold_twice_or_more": int((rep > 1).sum()),
                 "resales": len(gaps), "within_60_days": int(sum(x <= 60 for x in gaps)),
                 "days_median": float(np.median(gaps)) if gaps else None,
                 "price_step_median": float(np.median(steps)) if steps else None,
                 "venues": dict(venue_pair.most_common(12))}
print(json.dumps(res, ensure_ascii=False), flush=True)

# part 2: the cards touched
tk = set(with_c.loc[with_c["item_id"].astype(str).str.startswith(TC) & with_c["cert"].notna(), "cert"])
touched = sorted({int(c) for c in with_c.loc[with_c["cert"].isin(tk & set(rep[rep > 1].index)), "card"]})
res["cards_touched"] = len(touched)
print("carte toccate:", len(touched), flush=True)


def run(clean):
    W = int(clean["week"].max()) + 1
    train = max(26, W // 3)
    params, _, _ = calibrate_clean(clean, C, era, E, train, trend=False)
    lvm = LatentValueModel(C, era, E, params)
    lvm.set_parents([cards.index(c.split("/")[0]) if "/" in c and c.split("/")[0] in cards else -1 for c in cards])
    M = np.full((W, C, 4), np.nan); SD = M.copy(); FV = M.copy(); K = np.ones(W)
    groups = {w: g for w, g in clean.groupby("week")}
    empty = clean.iloc[:0]
    for w in range(W):
        lvm.ingest(w, groups.get(w, empty))
        if w >= train:
            M[w], SD[w] = lvm.estimates_with_sd(w)
            FV[w] = lvm.forecast_var_week()
            K[w] = getattr(lvm, "kappa", 1.0)
    return M, SD, FV, K, params, train


if touched:
    sub_w = with_c[with_c["card"].isin(touched)]
    sub_o = without[without["card"].isin(touched)]
    A = run(sub_w)
    B = run(sub_o)
    rows = []
    train = max(A[5], B[5])
    for _, s in sub_o.iterrows():
        c, gi, t = int(s["card"]), GRADE_INDEX[int(s["grade"])], int(s["week"])
        y = float(np.log(s["price"]))
        for d in range(H - 2, H + 3):
            w = t - d
            if w < train or w >= min(len(A[0]), len(B[0])):
                continue
            r = [c, y]
            for (M, SD, FV, K, params, _) in (A, B):
                noise = (params.sigma_a if s["venue"] == "auction" else params.sigma_e) ** 2 + params.sigma_q ** 2
                r += [M[w, c, gi], 1.2816 * np.sqrt(SD[w, c, gi] ** 2 + H * FV[w, c, gi] + noise * K[w])]
            if all(np.isfinite(r)):
                rows.append(r)
    a = np.array(rows, dtype=float)
    if len(a):
        e_w, e_o = np.abs(a[:, 2] - a[:, 1]), np.abs(a[:, 4] - a[:, 1])
        cl = np.array([cards[int(c)].split("/")[0] for c in a[:, 0]])
        d_, lo, hi, _ = cluster_bootstrap_diff(e_w, e_o, cl)
        res["forecast"] = {"pairs": len(a), "error_with": float(np.median(e_w)), "error_without": float(np.median(e_o)),
                           "diff": d_, "ci": [lo, hi],
                           "coverage_with": float(np.mean(e_w <= a[:, 3])), "coverage_without": float(np.mean(e_o <= a[:, 5]))}
        f = res["forecast"]
        res["K1"] = f["error_with"] <= f["error_without"] * 1.005
        res["K2"] = 0.75 <= f["coverage_with"] <= 0.85 or abs(f["coverage_with"] - 0.80) <= abs(f["coverage_without"] - 0.80)
        res["passed"] = bool(res["K1"] and res["K2"])
print(json.dumps({k: v for k, v in res.items() if k != "chains"}, ensure_ascii=False), flush=True)
json.dump(res, open(out, "w"), indent=1, ensure_ascii=False)
