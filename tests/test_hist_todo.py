import gzip
import json
import subprocess

import pytest
from scripts import hist_todo as h


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    folder = tmp_path / "data/raw/tcgcharts"
    folder.mkdir(parents=True)
    for year in ("", "_2024", "_2025", "_2026"):
        (folder / f"history{year}.json.gz").write_bytes(gzip.compress(b'[{"card":"old"}]'))
    for args in (["init", "-q"], ["add", "data"], ["-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                                      "commit", "-qm", "fixture"]):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    monkeypatch.setattr(h, "DATA", str(tmp_path))
    (tmp_path / "cards.json").write_text('[{"id":"old"},{"id":"a"},{"id":"b"}]')
    (tmp_path / "cards_ja.json").write_text('[{"id":"ja:c","pending":true}]')
    return folder


def test_order_and_missing_links(tmp_path, checkout, capsys):
    out = tmp_path / "list.json"
    (tmp_path / "requests_status.json").write_text('{"en:a":{"tc_id":1}}')
    missing = tmp_path / "partial.json"
    h.main(tmp_path, missing)
    assert json.loads(missing.read_text()) == [["a", 1, "base"]]
    assert "senza ID da collegare: b" in capsys.readouterr().out
    (tmp_path / "requests_status.json").write_text('{"en:a":{"tc_id":1,"added":"2026-12-20"},"en:b":{"tc_id":2}}')
    h.main(tmp_path, out)
    assert json.loads(out.read_text()) == [["a", 1, "base"], ["b", 2, "base"]]
    with pytest.raises(FileExistsError):
        h.main(tmp_path, out)


@pytest.mark.parametrize("scenario", ["missing", "extra", "modified"])
def test_partial_archive(tmp_path, checkout, scenario):
    p = checkout / "history_2025.json.gz"
    if scenario == "missing":
        p.unlink()
    elif scenario == "extra":
        (checkout / "history_2027.json.gz").write_bytes(p.read_bytes())
    else:
        p.write_bytes(gzip.compress(b'[{"card":"other"}]'))
    with pytest.raises(ValueError):
        h.checked_archive(tmp_path)


@pytest.mark.parametrize("raw", [b'[]', b'[{}]', b'[{"card":"x"},]', b'[{"card":"x"}', b'[{"card":"x"}]x'])
def test_bad_sales(tmp_path, raw):
    p = tmp_path / "archive.gz"
    p.write_bytes(gzip.compress(raw))
    with pytest.raises(ValueError):
        list(h.archive_rows(p))


def test_split_row_and_truncated_stream(tmp_path):
    p = tmp_path / "archive.gz"
    raw = json.dumps([{"card": "a", "note": "x" * (1 << 20)}, {"card": "b"}])
    p.write_bytes(gzip.compress(raw.encode()))
    assert list(h.archive_rows(p)) == ["a", "b"]
    p.write_bytes(p.read_bytes()[:-4])
    with pytest.raises(EOFError):
        list(h.archive_rows(p))
