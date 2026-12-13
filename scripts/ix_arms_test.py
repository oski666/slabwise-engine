"""Protocol §69 (SlabDex of every language) and §78 (tolerance in the baskets), from results/ix_arms/series.json
written by build_real_data.py with SLABWISE_IX_ARMS=1 (D385). Writes results/ix_arms/summary.json.

§69: A today's SlabDex (English), Q every language in its era, M the plain mean of the era indices (Giappone, and
Cina only with at least 10 priced Chinese cards). X1 median |13-week return of Q - M| < the same for A; X2 volatility of
Q (last 26 weekly log changes x sqrt 52) <= 1.5 x A; X3 no weekly change of Q beyond +-15%.
§78: sample (E, A) against variant T (ET, AT) on the era indices, Giappone and the SlabDex. T1 mean share of items
changed per rebalance down by at least 25%; T2 for each index correlation of weekly changes >= 0.95 and 52-week return
within 5 points; T3 at each rebalance at least 80% of T's basket among the sample's N items; T4 median margin4 up by at
most 10%.
"""
import json
import math
import os
import sys

import numpy as np

src = sys.argv[1] if len(sys.argv) > 1 else "results/ix_arms/series.json"
d = json.load(open(src))
W = len(d["weeks"])
arr = lambda xs: np.array([np.nan if v is None else v for v in xs], float)   # noqa: E731


def r_k(s, k):
    out = np.full(len(s), np.nan)
    out[k:] = s[k:] - s[:-k]
    return out


def vol26(s):
    x = np.diff(s[np.isfinite(s)])[-26:]
    return float(np.std(x, ddof=1) * math.sqrt(52))


names = d["series_names"]
eras = [n for n in names if n != "Cina" or d["zh_priced"] >= 10]
E = {n: arr(d["E"][n]) for n in names}
# M: each week the mean of the weekly log changes of the era indices that have a value, chained
dM = []
for w in range(1, W):
    ch = [E[n][w] - E[n][w - 1] for n in eras if np.isfinite(E[n][w]) and np.isfinite(E[n][w - 1])]
    dM.append(np.mean(ch) if ch else np.nan)
M = np.concatenate([[0.0], np.nancumsum(np.nan_to_num(dM, nan=0.0))])
A, Q = arr(d["A"]), arr(d["Q"])
ok = np.isfinite(A) & np.isfinite(Q)
first = int(np.argmax(ok))
rA, rQ, rM = r_k(A, 13), r_k(Q, 13), r_k(M, 13)
m = np.isfinite(rA) & np.isfinite(rQ) & np.isfinite(rM)
x1q, x1a = float(np.median(np.abs(rQ[m] - rM[m]))), float(np.median(np.abs(rA[m] - rM[m])))
vq, va = vol26(Q), vol26(A)
jumps = np.diff(Q[np.isfinite(Q)])
x3 = float(np.max(np.abs(np.expm1(jumps)))) if len(jumps) else 0.0
lang = d["lang"]
asia = [[w_, round(sum(lang[c] != "en" for c, g in b_) / max(1, len(b_)), 3)] for w_, e_, b_ in d["baskets"]["Q"]]
s69 = dict(X1=dict(Q=round(x1q, 4), A=round(x1a, 4), ok=x1q < x1a), X2=dict(Q=round(vq, 4), A=round(va, 4), ok=vq <= 1.5 * va),
           X3=dict(max_abs=round(x3, 4), ok=x3 <= 0.15), weeks=int(m.sum()), asian_share=asia, zh_priced=d["zh_priced"])
s69["passed"] = all(s69[k]["ok"] for k in ("X1", "X2", "X3"))


# §78
def baskets(key, e):
    return [(w_, [tuple(x) for x in b_]) for w_, e_, b_ in d["baskets"][key] if e_ == e]


pairs = [(n, ("E", i), ("ET", i), E[n], arr(d["ET"][n])) for i, n in enumerate(names) if n != "Cina"]
pairs.append(("SlabDex", ("A", 0), ("AT", 0), A, arr(d["AT"])))
rows = {}
for n, (ks, es), (kt, et), S, T in pairs:
    bs, bt = baskets(ks, es), baskets(kt, et)

    def turnover(bb):
        ch = [1 - len(set(b) & set(p)) / max(1, len(b)) for (_, p), (_, b) in zip(bb, bb[1:]) if b and p]
        return float(np.mean(ch)) if ch else None
    share = [len(set(t) & set(s)) / len(t) for (_, s), (_, t) in zip(bs, bt) if t]
    mm = np.isfinite(S) & np.isfinite(T)
    dS, dT = np.diff(S[mm]), np.diff(T[mm])
    corr = float(np.corrcoef(dS, dT)[0, 1]) if len(dS) > 3 and np.std(dS) > 0 and np.std(dT) > 0 else None
    r52 = (float(np.expm1(T[mm][-1] - T[mm][-53])) - float(np.expm1(S[mm][-1] - S[mm][-53]))) if mm.sum() > 53 else None

    def margins(bb):
        out = []
        for w_, b in bb:
            if w_ < max(4, W - 52) or not b:
                continue
            em = d["est_m4"].get(str(w_), {})
            ch = [v[0] - v[1] for c, g in b for v in [em.get(f"{c}:{g}")] if v and v[0] is not None and v[1] is not None]
            if len(ch) >= 5:
                out.append(1.96 * np.std(ch, ddof=1) / math.sqrt(len(ch)))
        return out
    rows[n] = dict(turnover_S=turnover(bs), turnover_T=turnover(bt), corr=corr, r52_diff=r52,
                   T3_min_share=round(min(share), 3) if share else None, margins_S=margins(bs), margins_T=margins(bt))
tS = [r["turnover_S"] for r in rows.values() if r["turnover_S"] is not None]
tT = [r["turnover_T"] for r in rows.values() if r["turnover_T"] is not None]
t1 = (1 - np.mean(tT) / np.mean(tS)) if tS and np.mean(tS) > 0 else None
t2 = all(r["corr"] is not None and r["corr"] >= 0.95 and r["r52_diff"] is not None and abs(r["r52_diff"]) <= 0.05 for r in rows.values())
t3 = all(r["T3_min_share"] is not None and r["T3_min_share"] >= 0.8 for r in rows.values())
mS = [x for r in rows.values() for x in r["margins_S"]]
mT = [x for r in rows.values() for x in r["margins_T"]]
t4 = float(np.median(mT) / np.median(mS) - 1) if mS and mT else None
s78 = dict(T1=dict(drop=None if t1 is None else round(float(t1), 4), ok=t1 is not None and t1 >= 0.25), T2=dict(ok=t2), T3=dict(ok=t3),
           T4=dict(rise=None if t4 is None else round(t4, 4), ok=t4 is not None and t4 <= 0.10),
           indices={n: {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if not k.startswith("margins")} for n, r in rows.items()})
s78["passed"] = all(s78[k]["ok"] for k in ("T1", "T2", "T3", "T4"))
os.makedirs(os.path.dirname(src) or ".", exist_ok=True)
json.dump({"§69": s69, "§78": s78}, open(os.path.join(os.path.dirname(src), "summary.json"), "w"), indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(json.dumps({"§69": {k: v for k, v in s69.items() if k != "asian_share"}, "§78": {k: v for k, v in s78.items() if k != "indices"}}, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
for n, r in s78["indices"].items():
    print(" ", n, r)
