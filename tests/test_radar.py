import gzip
from slabwise import radar


def test_note_and_write(tmp_path):
    radar._rows.clear(); radar._seen.clear()
    assert radar.unmatched("nessuna carta del catalogo") and radar.unmatched("nessuna carta giapponese del catalogo")
    assert not radar.unmatched("ambigua")
    radar.note("2001 Pokemon Neo Something PSA 10", 10, "120.5", "2026-12-01T10:00:00Z", "ebay", "ebay:1")
    radar.note("2001 Pokemon Neo Something PSA 10", 10, "120.5", "2026-12-01T10:00:00Z", "ebay", "ebay:1")   # same sale
    radar.note("Card PSA 6", 6, 10, "2026-12-01", "ebay", "ebay:2")                                         # not PSA 7-10
    p = tmp_path / "r.csv.gz"
    assert radar.write(str(p)) == 1
    assert "ebay:1" in gzip.open(p, "rt").read()
