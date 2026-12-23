import gzip
import json
import subprocess

import pytest

from scripts.scan_print_archive import checked_archive, sales


def test_checked_archive_and_payment_filters(tmp_path):
    folder = tmp_path / "data/raw/tcgcharts"
    folder.mkdir(parents=True)
    for i, suffix in enumerate(["", "_2024", "_2025", "_2026"]):
        row = dict(card=str(i), sale_id=i, platform="test")
        payload = [row] + [dict(row, **{key: True}) for key in
                           ("is_excluded", "payment_held", "payment_pending")]
        path = folder / f"history{suffix}.json.gz"
        path.write_bytes(gzip.compress(json.dumps(payload).encode()))
    for args in (["init", "-q"], ["add", "data"], ["-c", "user.name=Test",
                 "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture"]):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    assert checked_archive(tmp_path) == {"0", "1", "2", "3"}
    assert [r["item_id"] for r in sales(folder)] == [f"test:{i}" for i in range(4)]
    path.write_bytes(gzip.compress(b'[{"card":"changed"}]'))
    with pytest.raises(ValueError, match="differs from HEAD"):
        checked_archive(tmp_path)
    path.unlink()
    with pytest.raises(ValueError, match="Incomplete"):
        checked_archive(tmp_path)
