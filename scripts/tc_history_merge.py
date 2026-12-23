"""D123/D326/D345. Validate and stage a history merge. Use --dry-run to preview."""
import argparse
from contextlib import ExitStack
from datetime import date, timedelta
import gzip
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

if __package__:
    from .history_stream import archive_rows
else:
    from history_stream import archive_rows
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from slabwise.sources import tc_history


def key(row):
    card, grade, sale = row["card"], row["tc_grade"], row["sale_id"]
    if sale == "" and row.get("platform") == "unknown" and row.get("source") == "pokedata":
        # No stable external ID. Never collapse different historical sales.
        sale = ("anonymous", json.dumps(row, sort_keys=True, separators=(",", ":")))
    if (not isinstance(card, str) or not card.strip() or type(grade) is not int
            or type(sale) not in (int, str, tuple) or not str(sale).strip()):
        raise ValueError("Invalid sale identity")
    return card, grade, sale if isinstance(sale, tuple) else str(sale)


def read_export(path):
    rows = json.loads(path.read_bytes())
    if not isinstance(rows, list) or not rows:
        raise ValueError("Missing or empty export")
    fresh = {}
    for row in rows:
        k = key(row)
        if k[1] not in (7, 8, 9, 10) or type(row.get("price_cents")) is not int or row["price_cents"] <= 0:
            raise ValueError("Invalid grade or price")
        date.fromisoformat(row["sold_date"][:10])
        if k in fresh and row != fresh[k]:
            raise ValueError("Conflicting duplicate in export")
        fresh[k] = row
    return fresh


def stage(folder, temp, fresh):
    if temp != folder / ".history-merge" and (folder / ".history-merge").exists():
        raise ValueError("Unfinished archive import")
    old = [Path(p) for p in tc_history.paths(str(folder))]
    if not old:
        raise ValueError("Missing archive")
    if set(old) != set(folder.glob("history*.json.gz")) or any(p.is_symlink() for p in old):
        raise ValueError("Unexpected archive file")
    rh = folder / "rehist.json"
    history = json.loads(rh.read_bytes()) if rh.exists() else {}
    today = date.today()
    history = {c: d for c, d in history.items() if date.fromisoformat(d) >= today - timedelta(days=60)}
    seen, counts, streams, cards = set(), {}, {}, set()
    updated = before = 0

    with ExitStack() as stack:
        def write(row):
            name = tc_history.shard_name(row.get("sold_date"))
            if name not in streams:
                streams[name] = stack.enter_context(gzip.open(temp / name, "wt", encoding="utf-8"))
                counts[name] = 0
            streams[name].write(("," if counts[name] else "[") +
                                json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
            counts[name] += 1
            cards.add(row["card"])

        for src in old:
            for row in archive_rows(src):
                before += 1
                k = key(row)
                if k in fresh:
                    if k in seen:
                        raise ValueError("Duplicate archive key for incoming sale")
                    seen.add(k)
                    updated += row != fresh[k]
                    row = fresh[k]
                write(row)
        for k, row in fresh.items():
            if k not in seen:
                write(row)
                history[k[0]] = today.isoformat()
        for stream in streams.values():
            stream.write("]")

    added = len(fresh) - len(seen)
    if sum(counts.values()) != before + added:
        raise ValueError("Row count mismatch")
    for name, count in counts.items():
        if sum(1 for _ in archive_rows(temp / name)) != count:
            raise ValueError("Staged archive unreadable")
    (temp / rh.name).write_text(json.dumps(dict(sorted(history.items())), indent=0), encoding="utf-8")
    print(f"{added} nuove, {updated} aggiornate, {before + added} in tutto, {len(cards)} carte")
    return sorted(set(counts) | {p.name for p in old}) + [rh.name]


def publish(folder, temp, names):
    backup = temp / "backup"
    backup.mkdir()
    for name in names:
        if (folder / name).exists():
            shutil.copy2(folder / name, backup / name)
    changed = []
    try:
        for name in names:
            if (temp / name).exists():
                os.replace(temp / name, folder / name)
            else:
                (folder / name).unlink()
            changed.append(name)
    except BaseException:
        for name in reversed(changed):
            if (backup / name).exists():
                os.replace(backup / name, folder / name)
            else:
                (folder / name).unlink()
        raise


def merge(export, folder, dry_run=False):
    fresh = read_export(export)
    if dry_run:
        with tempfile.TemporaryDirectory() as tmp:
            stage(folder, Path(tmp), fresh)
        return
    temp = folder / ".history-merge"
    temp.mkdir()  # Exclusive. Preserve recovery files if interrupted.
    try:
        names = stage(folder, temp, fresh)
    except BaseException:
        shutil.rmtree(temp)
        raise
    publish(folder, temp, names)
    shutil.rmtree(temp)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("archive", nargs="?", type=Path, default=Path("data/raw/tcgcharts/history.json.gz"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    merge(args.export, args.archive.parent, args.dry_run)
