"""§78 variant T (D385): an item already in the basket stays while it ranks within ceil(tol x seats)."""
import numpy as np
from slabwise.index import EraIndex


def test_keep_within_tolerance():
    x = EraIndex(np.zeros(6, int), 1, k=2, tol=1.5)
    x.basket[0] = [(4, 0)]
    assert x._keep(0, [(0, 0), (1, 0), (4, 0), (3, 0)], 2) == [(4, 0), (0, 0)]
    assert x._keep(0, [(0, 0), (1, 0), (3, 0), (4, 0)], 2) == [(0, 0), (1, 0)]


def test_off_by_default():
    x = EraIndex(np.zeros(6, int), 1, k=2)
    x.basket[0] = [(4, 0)]
    assert x._keep(0, [(0, 0), (1, 0), (4, 0)], 2) == [(0, 0), (1, 0)]
