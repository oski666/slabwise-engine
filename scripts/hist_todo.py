"""The list of the Monday long-history run (D312), newest cards first (D402, Oscar 17 Dec 2026: "le carte che entrano per
ultime nel db vanno sempre per prime nel giro storico").

  python scripts/hist_todo.py ../slabwise-data /tmp/todo.json

Cards of the catalogue (prototype/data/cards.json and cards_ja.json, no "/" variants) that no file of the history archive
names; each with its tcgcharts id (data/raw/tcgcharts/cards.json, else the queue, else the request status). Order: the
day the card came in (`added` of prototype/data/requests_status.json), newest first; same day or no date: catalogue
order, last ones first. Requires a fresh data checkout and a new output path. Missing IDs block export.
"""
import subprocess
from pathlib import Path

import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(ROOT, "prototype", "data")


def load(p, d=None):
    try:
        return json.load(open(p))
    except FileNotFoundError:
        return d


def archive_rows(path):
    if __package__:
        from .history_stream import archive_rows as sales
    else:
        from history_stream import archive_rows as sales
    for row in sales(path):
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


def main(data_repo, out):
    if Path(out).exists():
        raise FileExistsError("Use a new output path")
    have = checked_archive(data_repo)
    en, ja = (load(os.path.join(DATA, name)) for name in ("cards.json", "cards_ja.json"))
    if not en or not ja:
        raise ValueError("Incomplete catalogue")
    cat = [c["id"] for c in en] + [c["id"] for c in ja if not c.get("pending")]
    pos = {cid: i for i, cid in enumerate(cat)}
    tc = load(os.path.join(data_repo, "data", "raw", "tcgcharts", "cards.json"), {})
    queue = load(os.path.join(DATA, "candidates_queue.json"), {})
    status = load(os.path.join(DATA, "requests_status.json"), {})
    st = lambda cid: status.get(cid if cid.startswith(("ja:", "zh:")) else f"en:{cid}", {})  # noqa: E731
    todo, unlinked = [], []
    for cid in cat:
        if "/" in cid or cid in have:
            continue
        t = (tc.get(cid) or {}).get("tc_id") or (queue.get(cid) or {}).get("tc_id") or st(cid).get("tc_id")
        typ = (tc.get(cid) or {}).get("card_type") or (queue.get(cid) or {}).get("tc_type") or st(cid).get("tc_type") or "base"
        row = (st(cid).get("added") or "", pos[cid], cid, t, typ)
        (todo if t else unlinked).append(row)
    todo.sort(key=lambda r: (r[0], r[1]), reverse=True)
    if unlinked:
        raise ValueError(f"{len(unlinked)} senza ID da collegare: " + " ".join(r[2] for r in unlinked))
    with open(out, "x", encoding="utf-8") as stream:
        json.dump([[r[2], r[3], r[4]] for r in todo], stream)
    print(f"{len(todo)} carte senza storico, dalla più nuova ({todo[0][0] or 'senza data'}: {todo[0][2]})" if todo else "nessuna carta senza storico")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
