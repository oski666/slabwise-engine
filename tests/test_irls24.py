import numpy as np
import pytest
from slabwise.model import LatentValueModel
from scripts.bench_refit24 import Reference


@pytest.mark.parametrize("priors", [False, True])
@pytest.mark.parametrize("cert", ["none", "all", "mixed"])
def test_irls_parity(priors, cert):
    rng = np.random.default_rng(42)
    n = 30
    X = rng.normal(size=(n, 5))
    y = rng.normal(size=n)
    ok = np.arange(n) % 2 == 0 if cert == "mixed" else np.full(n, cert == "all")
    var = rng.uniform(.03, 1, n)
    step = (np.zeros(3), np.ones(3), 4.) if priors else None
    precision = np.eye(5) if priors else np.ones(5)
    results = []
    for cls in (Reference, LatentValueModel):
        m = cls(1, np.array([0]), 1)
        m._conf = np.arange(n) % 7 == 0
        th, cov, post, obj = m._irls(X, y, var, var, np.eye(n)*.1, ok,
                                     np.zeros(5), np.zeros(5), precision, 4, step)
        results.append((th, cov, *post, obj))
    for before, after in zip(*results):
        np.testing.assert_array_equal(before, after)
