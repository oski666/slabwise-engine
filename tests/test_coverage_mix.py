import pytest
from scripts.coverage_mix import KEYS, bounds


def test_known_shares():
    data = {a: {"cov": share, "cov_bucket": dict(zip(KEYS, values))}
            for a, share, values in [("A", .1, [1,0,0]), ("P", .2, [0,1,0]), ("E3", .7, [0,0,1])]}
    result = bounds(data)
    for k, expected in zip(KEYS, [.1, .2, .7]):
        lo, hi = result[k]
        assert lo <= expected <= hi and hi-lo < .00021
    data["P"]["cov"] = .9
    with pytest.raises(ValueError):
        bounds(data)


def test_no_information():
    same = {"cov": .8, "cov_bucket": dict.fromkeys(KEYS, .8)}
    assert all(pair == (0, 1) for pair in bounds(dict.fromkeys(["A","P","E3"], same)).values())
