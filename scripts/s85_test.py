"""Protocol §85 (registered 16 Dec 2026, D393): the card or the era follow faster. Arms (SLABWISE_ARM85): C card slow
jump, E tau_f x4, D q_L x4, against R = the site engine. All share the code, so they share every calibration (D228).

  PYTHONPATH=. python scripts/s85_test.py rows R|C|E|D <sales> <work>    phase R, one row per scored sale (S3, S4)
  PYTHONPATH=. python scripts/s85_test.py r1 R|C|E|D <sales> <work>      R1 and E2r (S1, S2)
  PYTHONPATH=. python scripts/s85_test.py compare <work>             with real_R.json and real_S.json from the site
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
ARM = {"R": {}, "C": {"SLABWISE_ARM85": "C"}, "E": {"SLABWISE_ARM85": "E"}, "D": {"SLABWISE_ARM85": "D"}}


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
        sel = [(c, g) for c, g in gr if (g.get("sales90") or 0) >= 5 and g.get("med90") and g.get("value")]
        lr = np.array([np.log(g["value"] / g["med90"]) for c, g in sel])
        far = [(c["id"], g["grade"]) for (c, g), x in zip(sel, lr) if abs(x) > np.log(2)]
        return dict(cards=len(D["cards"]), hidden=nosale + review + est10, no_sales=nosale, in_review=review, psa10_stimato=est10,
                    far=len(far), ratio_median=float(np.exp(np.median(lr))), far_items=far)

    arms = [a for a in ("R", "C", "E", "D") if os.path.exists(os.path.join(work, f"r1_{a}.json"))]
    res = {a: json.load(open(os.path.join(work, f"r1_{a}.json"))) for a in arms}
    for a in arms:
        res[a]["site"] = site(os.path.join(work, f"real_{a}.json"))
    rr = pd.read_csv(os.path.join(work, "rows_R.csv"))
    cov = lambda y, e, s: float(np.mean(np.abs(y - e) <= 1.2816 * s))  # noqa: E731
    R = res["R"]
    for a in arms[1:]:
        A = res[a]
        rs = pd.read_csv(os.path.join(work, f"rows_{a}.csv"))
        m = rr.merge(rs, on="item_id", suffixes=("_n", "_h"))
        en, eh = np.abs(m["y_n"] - m["lvm_adj_n"]), np.abs(m["y_h"] - m["lvm_adj_h"])
        d = (eh - en).to_numpy()
        cards = m["card_n"].astype(str).to_numpy()
        order = np.argsort(cards, kind="stable")
        uc, start = np.unique(cards[order], return_index=True)
        sums = np.add.reduceat(d[order], start)
        cnts = np.diff(np.append(start, len(d)))
        rng = np.random.default_rng(85)
        boots = []
        for _ in range(2000):
            w = np.bincount(rng.integers(0, len(uc), len(uc)), minlength=len(uc))
            boots.append((w * sums).sum() / (w * cnts).sum())
        A["n_common"] = int(len(m))
        A["T3"] = dict(err_ref=float(en.mean()), err_arm=float(eh.mean()), diff_points=float(d.mean() * 100),
                       ci95_points=[float(np.percentile(boots, 2.5) * 100), float(np.percentile(boots, 97.5) * 100)])
        A["T4"] = dict(cov_ref=cov(m["y_n"], m["lvm_adj_n"], m["s_pred_n"]), cov_arm=cov(m["y_h"], m["lvm_adj_h"], m["s_pred_h"]))
        A["passed"] = dict(
            T1=A["R1"] is not None and R["R1"] is not None and A["R1"] <= R["R1"],
            T2=A["E2r"] is not None and R["E2r"] is not None and A["E2r"] <= R["E2r"],
            T3=A["T3"]["ci95_points"][1] <= 0.2,
            T4=A["T4"]["cov_arm"] >= A["T4"]["cov_ref"] - 0.01 and A["T4"]["cov_arm"] <= max(0.85, A["T4"]["cov_ref"]),
            T5=A["site"]["hidden"] <= R["site"]["hidden"],
            T6=A["site"]["far"] <= 0.75 * R["site"]["far"])
        A["all_passed"] = all(A["passed"].values())
    os.makedirs(os.path.join(ROOT, "results", "s85"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "results", "s85", "summary.json"), "w"), indent=1, ensure_ascii=False, default=str)
    for a in arms:
        print(a, {k: v for k, v in res[a].items() if k != "site"}, {k: v for k, v in res[a]["site"].items() if k != "far_items"})
