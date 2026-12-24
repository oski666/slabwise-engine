"""Frozen IRLS implementation from c4e5d03 for the A/B regression test."""
from slabwise.model import LatentValueModel
import numpy as np


class Reference(LatentValueModel):
    def _irls(self, X, y, var, base, shared, ok, th, m0, prec0, iters, tprior=None):
        """Robust generalised least squares: the exact posterior of a local-level
        model (random walk + noise) evaluated today, with each sale's noise
        inflated by 1 / P(genuine). Equivalent to a robust Kalman smoother.
        tprior = (step means, step scales, nu): v1.15 (D124), Student-t prior on the three grade steps,
        by reweighting their precision at every iteration (the t as a scale mixture of normals)."""
        D = np.array([[1.0, 0, 0], [-1, 1, 0], [0, -1, 1]])          # gaps -> steps
        if tprior is not None:
            prec0 = np.array(prec0, float, copy=True)

        def tweights(th_):
            ms, ss, nu = tprior
            z = (D @ th_[1:4] - ms) / ss
            return z, (nu + 1) / (nu + z ** 2)

        for _ in range(iters):
            if tprior is not None:
                _, wt = tweights(th)
                prec0[1:4, 1:4] = D.T @ np.diag(wt / tprior[1] ** 2) @ D
            r = y - X @ th
            pg = np.empty(len(r))
            pl = np.empty(len(r))
            ph = np.empty(len(r))
            for flag in (False, True):
                sel = ok == flag
                if sel.any():
                    pg[sel], pl[sel], ph[sel], _ = self._mix(r[sel], var[sel], flag)
            conf = getattr(self, "_conf", None)
            if conf is not None and len(conf) == len(pg) and conf.any():   # D355: a confirmed sale is genuine
                pg[conf], pl[conf], ph[conf] = 1.0, 0.0, 0.0
            S = shared + np.diag(base / np.maximum(pg, 1e-4))
            SX = np.linalg.solve(S, np.column_stack([X, y]))
            A = X.T @ SX[:, :-1] + (prec0 if prec0.ndim == 2 else np.diag(prec0))
            b = X.T @ SX[:, -1] + (prec0 @ m0 if prec0.ndim == 2 else prec0 * m0)
            th = np.linalg.solve(A, b)
        r = y - X @ th
        obj = 0.0
        pg = np.empty(len(r))
        pl = np.empty(len(r))
        ph = np.empty(len(r))
        for flag in (False, True):
            sel = ok == flag
            if sel.any():
                pg[sel], pl[sel], ph[sel], ll = self._mix(r[sel], var[sel], flag)
                obj += ll.sum()
        conf = getattr(self, "_conf", None)
        if conf is not None and len(conf) == len(pg) and conf.any():
            pg[conf], pl[conf], ph[conf] = 1.0, 0.0, 0.0
        dth = th[1:] - m0[1:]
        if tprior is not None:                           # v1.15: t penalty on the steps, quadratic on the rest
            pr = prec0.copy()
            pr[1:4, 1:4] = 0
            z, _ = tweights(th)
            obj -= 0.5 * (dth @ pr[1:, 1:] @ dth) + float(np.sum((tprior[2] + 1) / 2 * np.log1p(z ** 2 / tprior[2])))
        else:
            obj -= 0.5 * (dth @ prec0[1:, 1:] @ dth if prec0.ndim == 2 else np.sum(prec0[1:] * dth ** 2))
        cov = np.linalg.inv(A)
        return th, cov, (pg, pl, ph), obj

import sys
import time
import tempfile
from pathlib import Path
from scripts.bench_blas24 import prepare
import pandas as pd


def compare(csv=None):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        prepare(path, csv)
        with np.load(path / "config.npz") as cfg:
            era, weeks = cfg["era"], int(cfg["weeks"])
        s = pd.read_pickle(path / "input.pkl")
    groups = dict(iter(s.groupby("week")))
    empty = s.iloc[:0]
    timings = {Reference: [], LatentValueModel: []}
    baseline = None
    for cls in (Reference, LatentValueModel, LatentValueModel, Reference):
        model = cls(len(era), era, int(era.max()) + 1)
        series = []
        start = time.perf_counter()
        for w in range(weeks):
            model.ingest(w, groups.get(w, empty))
            series.append(np.stack(model.estimates_with_sd(w)))
        seconds = time.perf_counter() - start
        timings[cls].append(seconds)
        print("REFIT24", cls.__name__, seconds, flush=True)
        result = np.stack(series)
        if not np.isfinite(result).any() or np.isinf(result).any():
            raise ValueError("invalid results")
        if baseline is None:
            baseline = result
        np.testing.assert_array_equal(result, baseline)
        np.testing.assert_array_equal(np.round(np.exp(result[:, 0]), 2),
                                      np.round(np.exp(baseline[:, 0]), 2))
    print("REFIT24 exact parity, speedup",
          np.median(timings[Reference]) / np.median(timings[LatentValueModel]))


if __name__ == "__main__":
    compare(sys.argv[1] if len(sys.argv) > 1 else None)
