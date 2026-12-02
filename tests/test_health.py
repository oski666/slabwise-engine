import importlib.util
import os

spec = importlib.util.spec_from_file_location("health", os.path.join(os.path.dirname(__file__), "..", "scripts", "health.py"))
health = importlib.util.module_from_spec(spec)
spec.loader.exec_module(health)


def test_run_and_dups():
    h = [[f"2026-10-{d:02d}", 2000] for d in range(1, 9)] + [["2026-11-30", 100000]]
    c = {"id": "x", "grades": [{"grade": 10, "value": 100000, "history": h}],
         "sales": [{"date": "2026-11-15", "grade": 10, "price": 108000, "venue": "Casa d'aste"}] +
                  [{"date": "2026-11-17", "grade": 10, "price": 900, "venue": "eBay"}] * 3}
    assert health.runs(c)[0]["grade"] == 10
    assert health.dups(c)[0]["n"] == 3


def test_confirmed_sale_flag_d355():
    from slabwise.model import LatentValueModel as LatentModel
    o = LatentModel._obs(0.0, 1.0, 0, 1, 0, None, False, True)
    assert o["f"] is True
    assert "f" not in LatentModel._obs(0.0, 1.0, 0, 1, 0, None, False)
