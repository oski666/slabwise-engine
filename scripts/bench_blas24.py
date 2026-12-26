"""Paired BLAS timing on one frozen input. No network or production writes."""
import os
import sys
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
from slabwise.identity import identity_layer
from slabwise.model import LatentValueModel
from slabwise.sim import simulate, SimConfig

THREADS = ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS")


def prepare(path, csv):
    if csv:
        from slabwise.sources.csv_sales import load_sales_csv
        sales, _ = load_sales_csv(csv)
        clean, _ = identity_layer(sales, None, verify_certs=False)
        ids = clean.card.value_counts().index[:80]
        s = clean[clean.card.isin(ids)].copy()
        s.card = s.card.map(dict(zip(ids, range(len(ids)))))
        era = np.zeros(len(ids), dtype=int)
        weeks = 52
    else:
        weeks = 52
        market = simulate(SimConfig(seed=24, weeks=weeks, n_cards=80,
                                    rate_scale=20.0, flood=False))
        s, _ = identity_layer(market.sales, None, verify_certs=False)
        era = market.era_obs
    s = s[s.week.between(0, weeks-1)]
    print("sample", len(s), len(era), weeks, flush=True)
    s.to_pickle(path / "input.pkl")
    np.savez(path / "config", era=era, weeks=weeks)


def worker(path, label):
    import pandas as pd
    with np.load(path / "config.npz") as cfg:
        era, weeks = cfg["era"], int(cfg["weeks"])
    # The parent wrote this input in its private temporary directory.
    s = pd.read_pickle(path / "input.pkl")
    groups = dict(iter(s.groupby("week")))
    m = LatentValueModel(len(era), era, int(era.max()) + 1)
    np.linalg.solve(np.eye(8), np.ones(8))
    out = []
    if label == "profile":
        import cProfile
        import pstats
        profiler = cProfile.Profile()
        profiler.enable()
    start = time.perf_counter()
    for w in range(weeks):
        m.ingest(w, groups.get(w, s.iloc[:0]))
        out.append(np.stack(m.estimates_with_sd(w)))
    elapsed = time.perf_counter() - start
    if label == "profile":
        profiler.disable()
        pstats.Stats(profiler).strip_dirs().sort_stats("tottime").print_stats(12)
    print("BLAS24", label, elapsed, flush=True)
    np.savez(path / label, result=np.stack(out), seconds=elapsed)


def run(csv=None):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        prepare(path, csv)
        values = {}
        timings = {"default": [], "one": []}
        order = ["one", "default"] if csv else ["default", "one", "one", "default"]
        for i, mode in enumerate(order):
            env = os.environ.copy()
            if mode == "one":
                env.update(dict.fromkeys(THREADS, "1"))
            label = mode + str(i)
            subprocess.run([sys.executable, __file__, "--worker", tmp, label],
                           check=True, env=env, timeout=1200)
            with np.load(path / (label + ".npz")) as f:
                timings[mode].append(float(f["seconds"]))
                x = f["result"]
            ref = values.setdefault("ref", x)
            if not np.isfinite(x).any() or np.isinf(x).any():
                raise ValueError("invalid results")
            print("BLAS24 max absolute delta mean/sd",
                  np.nanmax(abs(x-ref), axis=(0, 2, 3)), flush=True)
            np.testing.assert_allclose(x, ref, rtol=1e-10, atol=1e-10, equal_nan=True)
            np.testing.assert_array_equal(np.round(np.exp(x[:, 0]), 2),
                                          np.round(np.exp(ref[:, 0]), 2))
        if not csv:
            subprocess.run([sys.executable, __file__, "--worker", tmp, "profile"],
                           check=True, timeout=600)
        print("BLAS24 parity OK, median ratio",
              np.median(timings["default"]) / np.median(timings["one"]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(Path(sys.argv[2]), sys.argv[3])
    else:
        run(sys.argv[1] if len(sys.argv) > 1 else None)
