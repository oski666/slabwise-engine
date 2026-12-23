"""D407. Local read-only preflight on annual files, including unfiltered rows."""
import argparse
import json
from pathlib import Path
import tempfile
import subprocess

if __package__:
    from . import history_stream, review_prints
else:
    import history_stream, review_prints


def archive_rows(path):
    for row in history_stream.archive_rows(path):
        yield row["card"]


def checked_archive(root):
    """Require the complete tracked archive at local HEAD, including future shards."""
    directory = Path(root) / "data/raw/tcgcharts"
    if (directory / ".history-merge").exists():
        raise ValueError("Unfinished archive import")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(directory), *args], text=True).strip()

    head = git("rev-parse", "HEAD")
    expected = {}
    for line in git("ls-tree", head).splitlines():
        meta, name = line.split("\t", 1)
        if name.startswith("history") and name.endswith(".json.gz"):
            expected[name] = meta.split()[-1]
    required = {"history.json.gz", *(f"history_{y}.json.gz" for y in range(2024, 2027))}
    if not required <= expected.keys() or set(expected) != {p.name for p in directory.glob("history*.json.gz")}:
        raise ValueError("Incomplete or unexpected history archive")
    have = set()
    count = 0
    for name, blob in sorted(expected.items()):
        path = directory / name
        if path.is_symlink() or git("hash-object", "--no-filters", "--", name) != blob:
            raise ValueError(f"{name}: differs from HEAD")
        for card in archive_rows(path):
            count += 1
            have.add(card)
    if git("rev-parse", "HEAD") != head:
        raise ValueError("Archive changed during scan")
    print(f"Archivio locale {head}: {len(expected)} file, {count} vendite, {len(have)} carte")
    return have


def sales(folder):
    for path in sorted(folder.glob("history*.json.gz")):
        for row in history_stream.archive_rows(path):
            if row.get("is_excluded") or row.get("payment_pending") or row.get("payment_held"):
                continue
            yield dict(card=row["card"], title=row.get("title"), grade=row.get("tc_grade"),
                       date=row.get("sold_date"), item_id=f"{row.get('platform')}:{row['sale_id']}")


def scan(root):
    checked_archive(root)
    folder = root / "data/raw/tcgcharts"
    files = sorted(folder.glob("history*.json.gz"))
    stamps = [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in files]
    with tempfile.TemporaryDirectory() as work:
        result = Path(work) / "checks.jsonl"
        with result.open("w", encoding="utf-8") as out:
            counts = review_prints.review(sales(folder), review_prints.catalogue(), out)
        if (stamps != [(p.name, p.stat().st_size, p.stat().st_mtime_ns)
                       for p in sorted(folder.glob("history*.json.gz"))]
                or (folder / ".history-merge").exists()):
            raise ValueError("Archive changed during scan")
        dest = Path(tempfile.mkdtemp(prefix="slabwise-review-"))
        import shutil
        shutil.copyfile(result, dest / result.name)
        (dest / "counts.json").write_text(json.dumps(counts, indent=2), encoding="utf-8")
    print("Archivio grezzo, prima delle decisioni manuali e della selezione del motore.")
    print(json.dumps(counts), dest)
    return dest


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path, nargs="?", default=Path(__file__).resolve().parents[2] / "slabwise-data")
    scan(cli.parse_args().root)
