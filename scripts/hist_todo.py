"""The list of the Monday long-history run (D312), newest cards first (D402, Oscar 17 Dec 2026: "le carte che entrano per
ultime nel db vanno sempre per prime nel giro storico").

  python scripts/hist_todo.py ../slabwise-data /tmp/todo.json

Cards of the catalogue (prototype/data/cards.json and cards_ja.json, no "/" variants) that no file of the history archive
names; each with its tcgcharts id (data/raw/tcgcharts/cards.json, else the queue, else the request status). Order: the
day the card came in (`added` of prototype/data/requests_status.json), newest first; same day or no date: catalogue
order, last ones first. Cards without a tcgcharts id are listed apart, to be linked before the run.
"""
import glob
import gzip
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


def main(data_repo, out):
    have = set()
    for f in glob.glob(os.path.join(data_repo, "data", "raw", "tcgcharts", "history*.json.gz")):
        for r in json.load(gzip.open(f)):
            have.add(r.get("card"))
    cat = [c["id"] for c in load(os.path.join(DATA, "cards.json"), [])] + \
          [c["id"] for c in load(os.path.join(DATA, "cards_ja.json"), []) if not c.get("pending")]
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
    json.dump([[r[2], r[3], r[4]] for r in todo], open(out, "w"))
    print(f"{len(todo)} carte senza storico, dalla più nuova ({todo[0][0] or 'senza data'}: {todo[0][2]})" if todo else "nessuna carta senza storico")
    if unlinked:
        print(f"{len(unlinked)} senza id tcgcharts, da collegare prima del giro: {' '.join(r[2] for r in unlinked)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
