"""Protocol §73 (registered 30 Nov 2026, D350): suspect sales by title (A) and repeated sales (D(2)), against the
engine of the site. B (isolated suspects) only moves the review issue and is measured apart.

  PYTHONPATH=. python scripts/s73_test.py rows R|T <work>   the scored sales of the site engine without (R) / with (T) A+D(2)
  PYTHONPATH=. python scripts/s73_test.py build <work>      the values of T without Oscar's hand exclusions of base1-4 (D1, D3)
  PYTHONPATH=. python scripts/s73_test.py compare <work>    A1 sample (private), A2, D1, D2, D3 -> results/s73/summary.json

A1 is read by hand: the 60 sampled titles go to data/raw/eccezioni/s73_a1.json (private: they carry the sources' ids).
"""
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data", "raw")
ERA = os.path.join(RAW, "era_map.json")
mode, work = sys.argv[1], sys.argv[-1]
os.makedirs(work, exist_ok=True)
SITE = {"SLABWISE_TC_HISTORY": "1", "SLABWISE_REVIEW_RECENT": "1", "SLABWISE_GRADE_JUMP": "1", "SLABWISE_CONFIRMED": "1"}
# 12 Dec 2026: the same harness for other rules on the sales (§80): PROVA=s80 -> arm T with SLABWISE_S80=1
PROVA = os.environ.get("PROVA", "s73")
ARM = {"s73": {"SLABWISE_S73": "1"}, "s80": {"SLABWISE_S80": "1"}}[PROVA]


def run(args, env=None, out=None):
    print("$", " ".join(os.path.basename(a) for a in args[:3]), env or "", flush=True)
    r = subprocess.run([sys.executable] + args, env=dict(os.environ, PYTHONPATH=ROOT, **(env or {})), capture_output=True, text=True)
    if out:
        open(out, "w").write(r.stdout + r.stderr)
    print(r.stdout[-1500:])
    if r.returncode:
        print(r.stderr[-3000:])
        raise SystemExit(f"errore in {args[0]}")


def sales(arm, extra=None):
    p = os.path.join(work, f"sales_{arm}.csv")
    if not os.path.exists(p):
        env = dict(SITE, **(ARM if arm != "R" else {}), **(extra or {}))
        run([os.path.join(ROOT, "scripts", "build_sales.py"), os.path.join(RAW, "sales_base.csv"), os.path.join(RAW, "alt"), p,
             os.path.join(RAW, "tcgcharts")], env, os.path.join(work, f"build_sales_{arm}.txt"))
    return p


if mode == "rows":
    arm = sys.argv[2]
    s = sales(arm)
    run([os.path.join(ROOT, "scripts", "real_phase_r.py"), s, ERA, os.path.join(work, f"phase_r_{arm}.json"), "--adopted", "--v120"],
        dict(SITE, PHASE_R_ROWS=os.path.join(work, f"rows_{arm}.csv")), os.path.join(work, f"phase_r_{arm}.txt"))
elif mode == "build":
    s = sales("TD1", {"SLABWISE_REG_IGNORE": "base1-4"})
    run([os.path.join(ROOT, "prototype", "build_real_data.py"), s, ERA],
        dict(SITE, SLABWISE_OUT=os.path.join(work, "real_TD1.json"), SLABWISE_INDEX_FULL="0"), os.path.join(work, "build_TD1.txt"))
elif mode == "compare":
    res = {}
    R = pd.read_csv(sales("R"), usecols=["item_id", "date", "card", "grade", "excluded", "title", "price_usd", "venue"], dtype=str)
    T = pd.read_csv(sales("T"), usecols=["item_id", "excluded"], dtype=str)
    m = R.merge(T, on="item_id", how="left", suffixes=("_r", "_t"), indicator=True)
    m["excluded_t"] = m["excluded_t"].where(m["_merge"] == "both", "§80: tolta dalla fonte" if PROVA == "s80" else "assente")
    new = m[(m["excluded_r"].fillna("") == "") & m["excluded_t"].fillna("").str.startswith("§")]
    res["excluded"] = new["excluded_t"].str.split(":").str[0].value_counts().to_dict()
    res["excluded_why"] = new["excluded_t"].value_counts().head(20).to_dict()
    a = new[new["excluded_t"].str.startswith("§73 A")] if PROVA == "s73" else new
    samp = a.sample(n=min(60, len(a)), random_state=73 if PROVA == "s73" else 80)
    os.makedirs(os.path.join(RAW, "eccezioni"), exist_ok=True)
    json.dump(samp[["item_id", "date", "card", "grade", "price_usd", "excluded_t", "title"]].to_dict("records"),
              open(os.path.join(RAW, "eccezioni", f"{PROVA}_campione.json"), "w"), ensure_ascii=False, indent=1)
    res["A1"] = {"n_sample": int(len(samp)), "read_by_hand": "data/raw/eccezioni/s73_a1.json (repository privato)"}
    last = (pd.to_datetime(R["date"], utc=True, format="mixed") >= pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=365))
    yr = m[last.values & (m["excluded_r"].fillna("") == "")]
    lost = yr.assign(a=yr["excluded_t"].fillna("").str.startswith("§73 A" if PROVA == "s73" else "§")).groupby("card")["a"].agg(["mean", "sum", "size"])
    over = lost[(lost["mean"] > (0.10 if PROVA == "s73" else 0.20))].sort_values("sum", ascending=False)
    res["A2"] = {"cards_over_10pct": int(len(over)), "cards": [(c, round(float(r["mean"]), 3), int(r["sum"]), int(r["size"])) for c, r in over.head(40).iterrows()],
                 "passed": bool(len(over) == 0)}
    rr, rt = pd.read_csv(os.path.join(work, "rows_R.csv")), pd.read_csv(os.path.join(work, "rows_T.csv"))
    j = rr.merge(rt, on="item_id", suffixes=("_r", "_t"))
    j["er"], j["et"] = (j["y_r"] - j["lvm_adj_r"]).abs(), (j["y_t"] - j["lvm_adj_t"]).abs()
    by = j.groupby("bucket_r")[["er", "et"]].median()
    res["D2"] = {"n_common": int(len(j)), "by_band": {str(k): {"ref": round(float(v.er), 4), "arm": round(float(v.et), 4),
                 "ratio": round(float(v.et / v.er), 4)} for k, v in by.iterrows()}}
    res["D2"]["passed"] = bool(all(v["ratio"] <= 1.01 for v in res["D2"]["by_band"].values()))
    if not os.path.exists(os.path.join(work, "real_TD1.json")):
        D = {"cards": []}
    else:
        D = json.load(open(os.path.join(work, "real_TD1.json")))
    c = next((x for x in D["cards"] if x["id"] == "base1-4"), None)
    gv = {g["grade"]: g["value"] for g in (c or {}).get("grades", [])}
    res["D1"] = {"base1-4": gv, "passed": bool(gv.get(10, 0) >= gv.get(9, 1e18))}
    held = tot = 0
    for x in D["cards"]:
        v = {g["grade"]: g["value"] for g in x["grades"] if g.get("value") and g.get("sales_all")}
        for g, val in v.items():
            tot += 1
            lo = [k for k in v if k < g]
            held += bool(lo) and val < 0.7 * v[max(lo)]
    res["D3"] = {"held": held, "published": tot, "share": round(held / max(tot, 1), 4), "passed": held <= 0.02 * tot}
    os.makedirs(os.path.join(ROOT, "results", PROVA), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "results", PROVA, "summary.json"), "w"), indent=1, ensure_ascii=False, default=str)
    print(json.dumps(res, indent=1, ensure_ascii=False, default=str)[:6000])
