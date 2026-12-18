"""Protocol §87 (D403): the engine gate with the site's parameters, on the 40 radar cards of 17-18 Dec 2026.

Usage: python scripts/s87_check.py <real_r1 output> <seconds> <out.json>"""
import json
import sys

IN = "30th-150 30th-c-030 base4-11 base4-13 base4-15 base4-16 base4-17 base4-19 base4-20 base4-6 basep-2 basep-52 bw5-103 bw7-146 bw9-109 bw9-83 bwp-BW90 cel25-11 col1-12 col1-13 dp1-122 dp5-10 dp5-14 ecard1-7 ecard1-8 ex1-13 ex1-97 ex10-101 ex13-11 ex15-2 ex15-92 ex2-5 ex3-91 ex3-95".split()
OUT = "basep-50 dv1-5 ecard2-H26 ex1-11 ex3-8 ex5-100".split()

text, secs, dst = open(sys.argv[1]).read(), float(sys.argv[2]), sys.argv[3]
lines = [ln for ln in text.splitlines() if ln.startswith("E2r:") or "R1:" in ln]   # as add_batch.py reads them
hit = {c for c in IN + OUT if any(f"'{c}'" in ln or f"'{c}/" in ln for ln in lines)}
res = dict(removed=sorted(hit & set(OUT)), kept_flagged=sorted(hit & set(IN)), seconds=round(secs),
           P1=hit & set(OUT) == set(OUT) and not hit & set(IN), P2=not hit & set(IN), P3=secs < 2 * 3600)
res["passa"] = res["P1"] and res["P2"] and res["P3"]
json.dump(res, open(dst, "w"), indent=1)
print(json.dumps(res, indent=1))
