"""Bound sales shares from §90 coverages rounded to four decimal places."""
from itertools import combinations
import json
from pathlib import Path

KEYS = ("bassa (≤5)", "media (6-25)", "alta (≥26)")


def bounds(summary):
    # x, y, 1-x-y are the shares. Each row means a*x+b*y >= c.
    constraints = [(1, 0, 0), (0, 1, 0), (-1, -1, -1)]
    for arm in ("A", "P", "E3"):
        row = summary[arm]
        if set(row["cov_bucket"]) != set(KEYS):
            raise ValueError("Unexpected liquidity groups")
        low, med, high = (row["cov_bucket"][k] for k in KEYS)
        for sign in (-1, 1):
            # One half unit for the total, one for the weighted group means.
            constraints.append((sign*(low-high), sign*(med-high),
                                sign*(row["cov"]-high) - 0.0001))
    vertices = []
    for (a,b,c), (d,e,f) in combinations(constraints, 2):
        det = a*e-b*d
        if abs(det) < 1e-14:
            continue
        x, y = (c*e-b*f)/det, (a*f-c*d)/det
        if all(u*x+v*y >= w-1e-12 for u,v,w in constraints):
            vertices.append((x, y, 1-x-y))
    if not vertices:
        raise ValueError("Incompatible summary or different samples")
    return {key: (max(0, min(col)), min(1, max(col)))
            for key, col in zip(KEYS, zip(*vertices))}


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "results/slabrange/summary_E3.json"
    print(json.dumps(bounds(json.loads(path.read_text(encoding="utf-8"))), ensure_ascii=False))
