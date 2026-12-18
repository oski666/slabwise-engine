"""Protocol §88 (D403): the engine gate calibrated (A) and with the site's parameters (B) on the same sales.

Usage: python scripts/s88_check.py <A real_r1 output> <B real_r1 output> <B seconds> <out.json>"""
import json
import re
import sys

# the 40 cards of 17-18 Dec 2026 (as in s87_check.py)
IN = "30th-150 30th-c-030 base4-11 base4-13 base4-15 base4-16 base4-17 base4-19 base4-20 base4-6 basep-2 basep-52 bw5-103 bw7-146 bw9-109 bw9-83 bwp-BW90 cel25-11 col1-12 col1-13 dp1-122 dp5-10 dp5-14 ecard1-7 ecard1-8 ex1-13 ex1-97 ex10-101 ex13-11 ex15-2 ex15-92 ex2-5 ex3-91 ex3-95".split()
OUT = "basep-50 dv1-5 ecard2-H26 ex1-11 ex3-8 ex5-100".split()

CARDS = IN + OUT


def flagged(path):
    lines = [ln for ln in open(path).read().splitlines() if ln.startswith("E2r:") or "R1:" in ln]
    ids = {m.split("/")[0] for ln in lines for m in re.findall(r"\('([^']+)'", ln)}
    gate = {c for c in CARDS if any(f"'{c}'" in ln or f"'{c}/" in ln for ln in lines)}    # as add_batch.py reads them
    return ids, gate, bool(lines)


a_all, a_gate, a_ok = flagged(sys.argv[1])
b_all, b_gate, b_ok = flagged(sys.argv[2])
secs = float(sys.argv[3])
diff = a_all ^ b_all
res = dict(A_removed=sorted(a_gate), B_removed=sorted(b_gate), A_flagged=len(a_all), B_flagged=len(b_all),
           sym_diff=len(diff), sym_diff_ids=sorted(diff)[:200], B_seconds=round(secs), measured=a_ok and b_ok,
           Q1=a_gate == b_gate, Q2=len(diff) <= 0.05 * len(a_all), Q3=secs < 2 * 3600)
res["passa"] = res["measured"] and res["Q1"] and res["Q2"] and res["Q3"]
json.dump(res, open(sys.argv[4], "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "sym_diff_ids"}, indent=1))
