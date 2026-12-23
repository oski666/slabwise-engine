import json
import pytest
from scripts.publication_ledger import digest, evaluate, extract, open_db, record


def page(price=10, own=2, **other):
    g = dict(grade=10, value=price, sales_all=own, slo=price-2, shi=price+5,
             lo=price-1, hi=price+1, range_method="P")
    g.update(other)
    return "const D = " + json.dumps(dict(real=True, engine="fixture", asof="2026-12-21",
                                           cards=[dict(id="x/1st", grades=[g])])) + ";"


def stamp(name, hour, html, status="confirmed"):
    return dict(status=status, deployment=name, at=f"2026-12-21T{hour:02}:00:00Z",
                revision="fixture", source="Sito", page_sha256=digest(html))


def sale(t, **other):
    s = dict(item_id="test", grade=10, card="x/1st", sold_at="2026-12-21T"+t,
             precision="instant", price_usd=15)
    s.update(other)
    return s


@pytest.fixture
def db(tmp_path):
    con = open_db(tmp_path / "shadow.sqlite")
    yield con
    con.close()


def test_first_week_and_republication(db):
    a, b = page(), page(30)
    first = stamp("a", 9, a)
    v = record(db, first, a)
    assert record(db, first, a) == v
    record(db, stamp("b", 10, b), b)
    assert record(db, dict(stamp("c", 11, b), source="Occasioni"), b) != v
    assert record(db, dict(stamp("d", 12, a), source="rollback"), a) == v
    assert db.execute("SELECT * FROM weeks").fetchall() == [("2026-W52", "a")]
    assert db.execute("SELECT count(*) FROM packages").fetchone()[0] == 2
    assert db.execute("SELECT count(*) FROM events").fetchone()[0] == 4
    rs = list(evaluate(db, [sale(f"{h:02}:01:00Z") for h in range(9,13)]))
    assert [r["deployment"] for r in rs] == list("abcd")
    assert [r["inside"] for r in rs] == [True, False, False, True]
    assert rs[-1]["version"] == v and rs[-1]["low"] == 800 and rs[-1]["high"] == 1500
    with pytest.raises(ValueError):
        record(db, stamp("a", 9, b), b)
    assert db.execute("SELECT * FROM weeks").fetchall() == [("2026-W52", "a")]


def test_uncertainty(db):
    a = page()
    record(db, stamp("a", 9, a), a)
    record(db, stamp("b", 10, a, "failed"))
    record(db, stamp("c", 11, a, "gap"))
    record(db, stamp("d", 12, a), a)
    record(db, stamp("e", 12, page(20)), page(20))
    sales = [sale("08:50Z"), sale("09:00Z"), sale("10:00+01:00"), sale("10:10Z"),
             sale("11:30Z"), sale("12:30Z"), sale("12:30"), sale("12:30Z", precision="day")]
    assert [s["status"] for s in evaluate(db, sales)] == [
        "no_prior_event","uncertain_order","uncertain_order","matched",
        "gap","uncertain_order","uncertain_time","uncertain_time"]


def test_no_fallback_to_previous_grade_or_version(db):
    for i, a in enumerate([page(), page(own=0)]):
        record(db, stamp(str(i), 8+i, a), a)
    for sale_ in (sale("09:30Z"), sale("08:30Z", card="x"), sale("08:30Z", grade=9)):
        assert next(evaluate(db, [sale_]))["status"] == "ineligible"


def test_reject_bad_evidence(db):
    with pytest.raises(ValueError):
        record(db, stamp("x", 10, page()), page(40))
    for a in (page(slo=16), page(value=10.001), page(off=True)):
        with pytest.raises(ValueError):
            extract(a)
    record(db, stamp("x", 10, page()), page())
    db.execute("UPDATE packages SET payload='{}'")
    with pytest.raises(ValueError):
        list(evaluate(db, [sale("10:01Z")]))


def test_display_fallback_and_cents():
    assert extract(page(10.03, slo=None))["rows"]["x/1st"]["10"]["low"] == 903


def test_restart_between_site_and_deals(tmp_path):
    p = tmp_path / "shadow.sqlite"
    first, second = page(), page(35)
    db = open_db(p)
    try:
        record(db, stamp("site", 9, first), first)
    finally:
        db.close()
    db = open_db(p)
    try:
        record(db, dict(stamp("missing", 10, first), status="gap"))
        record(db, dict(stamp("deals", 11, second), source="Occasioni"), second)
        with pytest.raises(ValueError):
            record(db, stamp("site", 12, second), second)
    finally:
        db.close()
    db = open_db(p)
    try:
        events = list(evaluate(db, [sale(t) for t in
            ["09:01:00Z", "10:30:00Z", "11:00:00Z", "11:01:00Z"]]))
        assert [x["status"] for x in events] == [
            "matched", "gap", "uncertain_order", "matched"]
        assert events[0]["inside"] and not events[-1]["inside"]
        assert db.execute("SELECT * FROM weeks").fetchall() == [("2026-W52", "site")]
    finally:
        db.close()


def test_corrupt_saved_page_is_not_used(tmp_path):
    db = open_db(tmp_path / "shadow.sqlite")
    try:
        record(db, stamp("site", 9, page()), page())
        db.execute("UPDATE packages SET payload='{}'")
        with pytest.raises(ValueError, match="missing or changed package"):
            list(evaluate(db, [sale("09:01:00Z")]))
    finally:
        db.close()
