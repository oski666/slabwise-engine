import gzip
import json
import pytest
from scripts import tc_history_merge as m


@pytest.fixture
def batch(tmp_path):
    sale = dict(card="a", tc_grade=10, sale_id=7, price_cents=500, sold_date="2026-01-02")
    (tmp_path / "history.json.gz").write_bytes(gzip.compress(json.dumps([sale]).encode()))
    exp = tmp_path / "sales.json"
    exp.write_text(json.dumps([dict(sale, sale_id=8)] * 2))
    return exp, tmp_path, sale


def contents(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def test_preview_then_repeat(batch):
    exp, folder, _ = batch
    before = contents(folder)
    m.merge(exp, folder, True)
    assert contents(folder) == before
    for _ in range(2):
        m.merge(exp, folder)
        assert len(m.tc_history.load(str(folder))) == 2


@pytest.mark.parametrize("bad", ["duplicate", "cut", "empty", "date", "price", "identity", "rehist"])
def test_reject(batch, bad):
    exp, folder, sale = batch
    if bad == "cut":
        (folder / "history.json.gz").write_bytes(gzip.compress(json.dumps([sale]).encode()[:-1]))
    elif bad == "rehist":
        (folder / "rehist.json").write_text("{")
    else:
        row = dict(sale, **{"duplicate":dict(price_cents=8), "date":dict(sold_date="invalid"),
                            "price":dict(price_cents=0), "identity":dict(sale_id=None)}.get(bad, {}))
        exp.write_text(json.dumps([] if bad == "empty" else [sale, row]))
    before = contents(folder)
    with pytest.raises(ValueError):
        m.merge(exp, folder)
    assert contents(folder) == before
    assert not (folder / ".history-merge").exists()


def test_restore_after_replace_failure(batch, monkeypatch):
    exp, folder, _ = batch
    before = contents(folder)
    original = m.os.replace
    def fail(src, dest):
        if dest.name == "rehist.json":
            raise OSError("disk")
        original(src, dest)
    monkeypatch.setattr(m.os, "replace", fail)
    with pytest.raises(OSError):
        m.merge(exp, folder)
    assert contents(folder) == before
    with pytest.raises(ValueError, match="Unfinished"):
        m.merge(exp, folder, True)
    with pytest.raises(FileExistsError):
        m.merge(exp, folder)


def test_reconcile_missing_and_foreign(batch):
    from scripts.preview_history import reconcile
    exp, _, _ = batch
    fresh = m.read_export(exp)
    a, b = ["a", 1, "base"], ["b", 2, "base"]
    assert reconcile([a, b], fresh) == {"a": [7, 8, 9], "b": [7, 8, 9, 10]}
    for queue in ([b], [a, a], [], [[]]):
        with pytest.raises(ValueError):
            reconcile(queue, fresh)


def test_anonymous_pokedata():
    r = dict(card="a", tc_grade=9, sale_id="", source="pokedata", platform="unknown", price_cents=500)
    assert m.key(r) != m.key(dict(r, price_cents=700))
    with pytest.raises(ValueError):
        m.key(dict(r, platform="ebay"))
    with pytest.raises(ValueError):
        m.key(dict(r, source="other"))
