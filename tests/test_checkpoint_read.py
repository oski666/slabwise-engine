import pickle
from types import SimpleNamespace

import numpy as np
import pandas as pd
from slabwise.checkpoint_read import readable
from slabwise.sources.csv_sales import load_sales_csv


def test_checkpoint_fallback(tmp_path):
    a = np.zeros((2, 3, 4))
    state = (SimpleNamespace(p=1), None, None, None, a, a, {})
    good = tmp_path / "good"
    good.write_bytes(pickle.dumps(state))
    bad = tmp_path / "bad"
    bad.write_bytes(b"truncated")
    short = tmp_path / "short"
    short.write_bytes(pickle.dumps(state[:6]))
    options = [(1, good, "old"), (3, bad, None), (2, short, None)]
    assert readable(options)[:2] == (1, "old")
    assert readable(options, shape=(3, 4))[0] == 1
    assert readable(options, shape=(4, 4)) is None
    assert readable([(-1, good, None)]) is None
    assert readable([]) is None
    assert readable([(0, good, None), (1, good, None)])[0] == 1


def test_origin_before_price_filter(tmp_path):
    path = tmp_path / "input.csv"
    path.write_text("item_id,date,card,grade,price_usd,venue\na,2022-07-01,x,9,0,ebay\nb,2022-07-09,x,9,20,ebay\n")
    expected, ids = load_sales_csv(path)
    actual, cards, origin = load_sales_csv(path, with_origin=True)
    pd.testing.assert_frame_equal(actual, expected)
    assert cards == ids
    assert origin == pd.Timestamp("2022-07-01", tz="UTC")
    assert actual.week.tolist() == [1]


def test_incremental_rejects_mismatched_history_before_calibration(tmp_path):
    meta = {"cards": ["a", "b"]}
    options = []
    for week, columns in enumerate((2, 1)):
        path = tmp_path / str(week)
        a = np.zeros((week + 1, columns, 4))
        state = (SimpleNamespace(p=week), None, None, None, a, a, {})
        path.write_bytes(pickle.dumps(state))
        options.append((week, path, meta))
    assert readable(options)[2][0].p == 0


def test_retention_ignores_incomplete_headers(tmp_path):
    from slabwise.checkpoint_read import saved_week

    state = tmp_path / "state_0.pkl"
    assert saved_week(state) is None
    for raw in ("{", "[]", "{}", '{"w":true}', '{"w":-1}', '{"w":"0"}'):
        state.with_suffix(".json").write_text(raw)
        assert saved_week(state) is None
    state.with_suffix(".json").write_text('{"w":0}')
    assert saved_week(state) == 0
