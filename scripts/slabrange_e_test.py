"""Protocol §89 (D404): the SlabRange P (adopted, D308) against E1, the same with the errors of the 52 weeks weighted
by recency, 0.5 ** (age in weeks / 13), for the card x grade and the era x grade band alike. Weighted 10th and 90th
percentiles; the mix (n q_card + 10 q_group) / (n + 10) still uses the count n. Same sample A, same evaluation as §65.
Criteria for E1 (registered before the code): S1 78-82%, S2 each width tercile 75-85%, S3 rho >= A's + 0.10,
S7 value inside >= 99%, S8 every era 75-86%, S9 no era that P already has in 75-86% loses more than 2 points,
S10 median width <= 1.15 x P's.

Usage: PYTHONPATH=. python scripts/slabrange_e_test.py <work dir> [--e3]   Writes results/slabrange/summary_E.json
(summary_E3.json with --e3: protocol §90, E1 times a factor per era set on Nov 2025 - May 2026, judged from June 2026).
"""
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from slabwise.series import series_of  # noqa: E402

work = sys.argv[1]
os.makedirs(work, exist_ok=True)
RAW = os.path.join(ROOT, "data", "raw")
ERA = os.path.join(RAW, "era_map.json")
TIE, FROM = 10.0, "2025-11-01"
CUT = "2026-06-01"               # §90: the factors are set before this date, judged from it


def run(args, env=None, out=None):
    print("$", " ".join(os.path.basename(a) for a in args[:3]), flush=True)
    r = subprocess.run([sys.executable] + args, env=dict(os.environ, PYTHONPATH=ROOT, **(env or {})), capture_output=True, text=True)
    if out:
        open(out, "w").write(r.stdout + r.stderr)
    if r.returncode:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(f"errore in {args[0]}")


sales = os.path.join(work, "sales_hist.csv")
if not os.path.exists(sales):
    run([os.path.join(ROOT, "scripts", "build_sales.py"), os.path.join(RAW, "sales_base.csv"), os.path.join(RAW, "alt"), sales,
         os.path.join(RAW, "tcgcharts")], {"SLABWISE_TC_HISTORY": "1"})
rows_p = os.path.join(work, "rows_A.csv")
if not os.path.exists(rows_p):
    run([os.path.join(ROOT, "scripts", "real_phase_r.py"), sales, ERA, os.path.join(work, "phase_r_A.json"), "--adopted", "--v120"],
        {"SLABWISE_TC_HISTORY": "1", "SLABWISE_REVIEW_RECENT": "1", "SLABWISE_GRADE_JUMP": "1", "PHASE_R_ROWS": rows_p},
        os.path.join(work, "phase_r_A.txt"))

raw = pd.read_csv(sales, usecols=["date", "excluded"], low_memory=False)
t0 = pd.to_datetime(raw.loc[raw["excluded"].isna() | (raw["excluded"] == ""), "date"], utc=True, format="mixed").min().normalize()
w_from = int((pd.Timestamp(FROM, tz="UTC") - t0).days // 7)

d = pd.read_csv(rows_p)
d["era"] = ["Giappone" if str(c).startswith("ja:") else series_of(str(c).split("/")[0]) for c in d["card"]]
d["band"] = np.where(d["grade"] >= 10, "PSA 10", np.where(d["grade"] >= 9, "PSA 9", "PSA 8 e sotto"))
d["e"] = d["y"] - d["lvm_adj"]
d = d.sort_values("week", kind="stable").reset_index(drop=True)
ev_mask = ((d["week"] >= w_from) & (d["pgen"] >= 0.5)).to_numpy()


def wquant(v, w, qs):
    """Weighted quantiles (linear in the cumulative weight, midpoints)."""
    o = np.argsort(v, kind="stable")
    v, w = v[o], w[o]
    c = (np.cumsum(w) - 0.5 * w) / w.sum()
    return np.interp(qs, c, v)


def window_q(keys, vals, qs, keep=None, span=52, half=None):
    """For each evaluated row: the quantiles qs of vals over the rows of the same key in the `span` weeks before its
    week (only rows where keep is True, if given), and how many rows that is. Computed once per (key, week)."""
    out = np.full((len(d), len(qs)), np.nan)
    n = np.zeros(len(d))
    wk_all = d["week"].to_numpy()
    for _, idx in d.groupby(keys).indices.items():
        sel = idx[ev_mask[idx]]
        if keep is not None:
            idx = idx[keep[idx]]
        wk = wk_all[idx]
        v = vals[idx]
        for w in np.unique(wk_all[sel]):
            lo, hi = np.searchsorted(wk, w - span, side="left"), np.searchsorted(wk, w, side="left")
            rows = sel[wk_all[sel] == w]
            n[rows] = hi - lo
            if hi > lo:
                if half:
                    out[rows] = wquant(v[lo:hi], 0.5 ** ((w - wk[lo:hi]) / half), qs)
                else:
                    out[rows] = np.quantile(v[lo:hi], qs)
    return out, n


def mixed(qs, vals, keep=None, span=52, half=None):
    qc, nc = window_q(["card", "grade"], vals, qs, keep, span, half)
    qg, ng = window_q(["era", "band"], vals, qs, keep, span, half)
    qc = np.where(np.isnan(qc), 0.0, qc)
    return (nc[:, None] * qc + TIE * qg) / (nc[:, None] + TIE), nc


e = d["e"].to_numpy()
genuine = (d["pgen"] >= 0.5).to_numpy()
V = {}
V["P"], n_cg = mixed([0.1, 0.9], e, genuine)
V["E1"], _ = mixed([0.1, 0.9], e, genuine, 52, 13.0)
for k, v in V.items():
    d[k + "_lo"], d[k + "_hi"] = v[:, 0], v[:, 1]

ev = d[ev_mask & d[[k + "_lo" for k in V]].notna().all(axis=1)].copy()
E3 = "--e3" in sys.argv          # §90: E1 times a factor per era, set on Nov 2025 - May 2026, judged from June 2026
K = {}
if E3:
    w_cut = int((pd.Timestamp(CUT, tz="UTC") - t0).days // 7)
    cal = ev[ev["week"] < w_cut]
    grid = np.round(np.arange(0.80, 1.6001, 0.01), 2)
    for era, g in cal.groupby("era"):
        covs = [float(((g["e"] >= k * g["E1_lo"]) & (g["e"] <= k * g["E1_hi"])).mean()) for k in grid]
        K[era] = float(grid[int(np.argmin(np.abs(np.array(covs) - 0.80)))])
    k = ev["era"].map(K).fillna(1.0)
    ev["E3_lo"], ev["E3_hi"] = k * ev["E1_lo"], k * ev["E1_hi"]
    ev = ev[ev["week"] >= w_cut].copy()
    V = {"P": None, "E3": None}
ae = ev["e"].abs()


def judge(lo, hi):
    inside, width = (ev["e"] >= lo) & (ev["e"] <= hi), hi - lo
    terc = pd.qcut(width.rank(method="first"), 3, labels=["bassa", "media", "alta"])
    return dict(cov=round(float(inside.mean()), 4),
                cov_tercile={str(k): round(float(inside[terc == k].mean()), 4) for k in ["bassa", "media", "alta"]},
                rho=round(float(pd.Series(width.to_numpy()).corr(pd.Series(ae.to_numpy()), method="spearman")), 4),
                value_inside=round(float(((lo <= 0) & (hi >= 0)).mean()), 4),
                cov_era={k: round(float(inside[ev["era"] == k].mean()), 4) for k in sorted(ev["era"].unique())},
                cov_bucket={k: round(float(inside[ev["bucket"] == k].mean()), 4) for k in sorted(ev["bucket"].unique())},
                width_median=round(float(width.median()), 4), width_p90=round(float(width.quantile(0.9)), 4))


A = judge(-1.2816 * ev["s_pred"], 1.2816 * ev["s_pred"])
R = {k: judge(ev[k + "_lo"], ev[k + "_hi"]) for k in V}


def passed(x, p):
    ok_p = {k for k, v in p["cov_era"].items() if 0.75 <= v <= 0.86}
    return dict(S1=0.78 <= x["cov"] <= 0.82, S2=all(0.75 <= v <= 0.85 for v in x["cov_tercile"].values()),
                S3=x["rho"] >= A["rho"] + 0.10, S7=x["value_inside"] >= 0.99,
                S8=all(0.75 <= v <= 0.86 for v in x["cov_era"].values()),
                S9=all(x["cov_era"][k] >= p["cov_era"][k] - 0.02 for k in ok_p),
                S10=x["width_median"] <= 1.15 * p["width_median"])


arm = "E3" if E3 else "E1"
P_ = {arm: passed(R[arm], R["P"])}
res = dict(n_eval=int(len(ev)), from_=CUT if E3 else FROM, A=A, **R, passed=P_, passa=all(P_[arm].values()),
           factors=K, n_cg_median=float(np.median(n_cg[ev.index])))
os.makedirs(os.path.join(ROOT, "results", "slabrange"), exist_ok=True)
json.dump(res, open(os.path.join(ROOT, "results", "slabrange", "summary_E3.json" if E3 else "summary_E.json"), "w"),
          indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
