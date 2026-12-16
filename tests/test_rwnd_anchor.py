"""D400: a move on the RWND card screens starts and ends on prices the market paid."""
from slabwise import rwnd


def _card(sales):
    return {"id": "x", "sales": [{"grade": 10, "date": d, "price": p, "pgen": 1.0} for d, p in sales]}


def test_start_needs_sales_near_it():
    c = _card([("2026-02-22", 12500.0)])
    assert not rwnd._anchored(c, 10, ["2026-01-02", 727.0])                  # the Magby case: first sale 12,500 $
    assert rwnd._anchored(_card([("2026-01-17", 807.0)]), 10, ["2026-01-02", 693.0])
    assert not rwnd._anchored(_card([]), 10, ["2026-01-02", 693.0])


def test_end_looks_back_only_and_book_wins():
    c = _card([("2026-12-20", 100.0)])
    assert not rwnd._anchored(c, 10, ("2026-12-16", 100.0), days=90, before_only=True)
    book = {("x", 10): [("2026-11-15", 360.0)]}
    assert not rwnd._anchored(c, 10, ("2026-12-16", 581.0), days=90, before_only=True, book=book)   # Porygon2: 581 vs 360
    assert rwnd._anchored(c, 10, ("2026-12-16", 400.0), days=90, before_only=True, book=book)
