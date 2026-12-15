"""Protocol §84 (registered 15 Dec 2026, D391): slow rises of a grade. Arm S = the site engine + SLABWISE_GJ84=1
(a second look at the grade's last, up to 8 and at least 5, sales in 13 weeks; |median| > 0.5, agreement 80%).
R and S share the code, so they share every calibration (the D228 key is the same).

  PYTHONPATH=. python scripts/s84_test.py rows R|S <sales> <work>    phase R, one row per scored sale (S3, S4)
  PYTHONPATH=. python scripts/s84_test.py r1 R|S <sales> <work>      R1 and E2r (S1, S2)
  PYTHONPATH=. python scripts/s84_test.py compare <work>             with real_R.json and real_S.json from the site
                                                                     builds (S5, S6) -> results/s84/summary.json
"""
import ast
import json
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ERA = os.path.join(ROOT, "data", "raw", "era_map.json")
mode, work = sys.argv[1], sys.argv[-1]
os.makedirs(work, exist_ok=True)
SITE = {"SLABWISE_TC_HISTORY": "1", "SLABWISE_REVIEW_RECENT": "1", "SLABWISE_GRADE_JUMP": "1", "SLABWISE_CONFIRMED": "1"}
ARM = {"R": {}, "S": {"SLABWISE_GJ84": "1"}}


def run(args, env, out):
    print("$", " ".join(os.path.basename(a) for a in args[:3]), env, flush=True)
    r = subprocess.run([sys.executable] + args, env=dict(os.environ, PYTHONPATH=ROOT, **env), capture_output=True, text=True)
    open(out, "w").write(r.stdout + r.stderr)
    print(r.stdout[-1500:])
    if r.returncode:
        print(r.stderr[-3000:])
        raise SystemExit(f"errore in {args[0]}")
    return r.stdout


if mode == "rows":
    arm, sales = sys.argv[2], sys.argv[3]
    run([os.path.join(ROOT, "scripts", "real_phase_r.py"), sales, ERA, os.path.join(work, f"phase_r_{arm}.json"), "--adopted", "--v120"],
        dict(SITE, **ARM[arm], PHASE_R_ROWS=os.path.join(work, f"rows_{arm}.csv")), os.path.join(work, f"phase_r_{arm}.txt"))
elif mode == "r1":
    arm, sales = sys.argv[2], sys.argv[3]
    out = run([os.path.join(ROOT, "scripts", "real_r1.py"), sales, ERA, "--adopted", "--v120"], dict(SITE, **ARM[arm]),
              os.path.join(work, f"r1_{arm}.txt"))
    m1, m2 = re.search(r"R1:\s*(\d+)", out), re.search(r"E2r:\s*(\d+)", out)
    e2 = re.search(r"E2r: \d+ voci lontane dalle vendite recenti: (.*)", out)
    json.dump(dict(R1=int(m1.group(1)) if m1 else None, E2r=int(m2.group(1)) if m2 else None, E2r_items=e2.group(1) if e2 else "[]"),
              open(os.path.join(work, f"r1_{arm}.json"), "w"))
elif mode == "compare":
    def site(path):
        D = json.load(open(path))
        gr = [(c, g) for c in D["cards"] for g in c["grades"]]
        nosale = sum(1 for c, g in gr if not g.get("sales_all"))
        review = sum(1 for c, g in gr if g.get("sales_all") and g.get("off"))
        est10 = sum(1 for c, g in gr if g["grade"] == 10 and g.get("tier") == "Stimato" and g.get("sales_all") and not g.get("off"))
        far = [(c["id"], g["grade"]) for c, g in gr if (g.get("sales90") or 0) >= 5 and g.get("med90") and g.get("value")
               and abs(np.log(g["value"] / g["med90"])) > np.log(2)]
        return dict(cards=len(D["cards"]), hidden=nosale + review + est10, no_sales=nosale, in_review=review, psa10_stimato=est10,
                    far=len(far), far_items=far)

    res = {a: json.load(open(os.path.join(work, f"r1_{a}.json"))) for a in ("R", "S")}
    for a in ("R", "S"):
        res[a]["site"] = site(os.path.join(work, f"real_{a}.json"))
    rr, rs = pd.read_csv(os.path.join(work, "rows_R.csv")), pd.read_csv(os.path.join(work, "rows_S.csv"))
    m = rr.merge(rs, on="item_id", suffixes=("_n", "_h"))
    en, eh = np.abs(m["y_n"] - m["lvm_adj_n"]), np.abs(m["y_h"] - m["lvm_adj_h"])
    d = (eh - en).to_numpy()
    cards = m["card_n"].astype(str).to_numpy()
    uc = np.unique(cards)
    idx = {c: np.where(cards == c)[0] for c in uc}
    rng = np.random.default_rng(84)
    boots = [np.mean(np.concatenate([d[idx[c]] for c in rng.choice(uc, len(uc))])) for _ in range(2000)]
    cov = lambda y, e, s: float(np.mean(np.abs(y - e) <= 1.2816 * s))  # noqa: E731
    S, R = res["S"], res["R"]
    S["n_common"] = int(len(m))
    S["S3"] = dict(err_ref=float(en.mean()), err_arm=float(eh.mean()), diff_points=float(d.mean() * 100),
                   ci95_points=[float(np.percentile(boots, 2.5) * 100), float(np.percentile(boots, 97.5) * 100)])
    S["S4"] = dict(cov_ref=cov(m["y_n"], m["lvm_adj_n"], m["s_pred_n"]), cov_arm=cov(m["y_h"], m["lvm_adj_h"], m["s_pred_h"]))
    e2r = lambda r: len({tuple(x[:2]) for x in ast.literal_eval(r["E2r_items"])}) if r["E2r_items"].startswith("[") else (r["E2r"] or 0)  # noqa: E731
    S["passed"] = dict(
        S1=S["R1"] == 0,
        S2=S["E2r"] is not None and S["E2r"] <= 3 and S["E2r"] <= (R["E2r"] or 0),
        S3=S["S3"]["ci95_points"][1] <= 0.2,
        S4=S["S4"]["cov_arm"] >= S["S4"]["cov_ref"] - 0.01 and S["S4"]["cov_arm"] <= max(0.85, S["S4"]["cov_ref"]),
        S5=S["site"]["hidden"] <= R["site"]["hidden"],
        S6=S["site"]["far"] <= 0.75 * R["site"]["far"])
    S["all_passed"] = all(S["passed"].values())
    os.makedirs(os.path.join(ROOT, "results", "s84"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "results", "s84", "summary.json"), "w"), indent=1, ensure_ascii=False, default=str)
    print(json.dumps({k: v for k, v in res.items()}, indent=1, ensure_ascii=False, default=str)[:5000])
