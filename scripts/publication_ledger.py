"""D406. Offline shadow ledger. No network, deploy or write to historical seals."""
import argparse
import hashlib
import json
import sqlite3
from collections import Counter
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path


def instant(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("timezone required")
    return dt.astimezone(timezone.utc).isoformat(timespec="microseconds")


def cents(value):
    amount = Decimal(str(value)) * 100
    if not amount.is_finite() or amount <= 0 or amount != int(amount):
        raise ValueError("expected positive USD with at most two decimals")
    return int(amount)


def extract(html):
    marker = "const D = "
    lines = [line for line in html.splitlines() if line.startswith(marker)]
    if len(lines) != 1:
        raise ValueError("missing or ambiguous site payload")
    site, _ = json.JSONDecoder().raw_decode(lines[0][len(marker):])
    if not site.get("real") or not site.get("engine"):
        raise ValueError("expected real site data")
    rows = {}
    seen = set()
    for c in site["cards"]:
        key = c["id"]
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError("invalid or duplicate card")
        seen.add(key)
        grades = set()
        for g in c["grades"]:
            grade = g["grade"]
            if type(grade) is not int or grade in grades:
                raise ValueError("invalid or duplicate grade")
            grades.add(grade)
            if g.get("off") or not g.get("value"):
                continue
            price = cents(g["value"])
            low = cents(g["slo"] if g.get("slo") is not None else g["lo"])
            high = cents(g["shi"] if g.get("shi") is not None else g["hi"])
            if not low <= price <= high:
                raise ValueError("price outside range")
            method = g.get("range_method", "unknown")
            if g.get("slo") is None or g.get("shi") is None:
                method = "legacy-display"
            rows.setdefault(key, {})[str(grade)] = dict(
                price=price, low=low, high=high, method=method, own=g["sales_all"] > 0)
    if not rows:
        raise ValueError("empty publication")
    return dict(schema=1, currency="USD", engine=site["engine"],
                cutoff=date.fromisoformat(site["asof"][:10]).isoformat(), rows=rows)


def digest(content):
    return hashlib.sha256(content.encode()).hexdigest()


def open_db(path):
    db = sqlite3.connect(path, timeout=30)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS packages(version TEXT PRIMARY KEY, payload TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS events(
      deployment TEXT PRIMARY KEY, at TEXT NOT NULL, source TEXT NOT NULL,
      revision TEXT NOT NULL, page_sha256 TEXT, version TEXT REFERENCES packages(version));
    CREATE INDEX IF NOT EXISTS timeline ON events(at);
    CREATE TABLE IF NOT EXISTS weeks(week TEXT PRIMARY KEY, deployment TEXT REFERENCES events(deployment));
    """)
    db.execute("PRAGMA foreign_keys=ON")
    return db


def record(db, receipt, html=None):
    """Call only with a trusted deployment receipt. Gaps disable evaluation."""
    status = receipt["status"]
    if status == "failed":
        return None
    if status not in ("confirmed", "gap"):
        raise ValueError("unconfirmed deployment")
    when = instant(receipt["at"])
    dep, source, rev = (receipt[k] for k in ("deployment", "source", "revision"))
    if not all(isinstance(s, str) and s.strip() for s in (dep, source, rev)):
        raise ValueError("missing publication metadata")
    version = None
    if status == "confirmed":
        if not html or receipt["page_sha256"] != digest(html):
            raise ValueError("receipt and page differ")
        payload = json.dumps(extract(html), sort_keys=True, separators=(",", ":"), allow_nan=False)
        version = digest(payload)
    event = (dep, when, source, rev, receipt["page_sha256"] if version else None, version)
    with db:
        db.execute("BEGIN IMMEDIATE")
        old = db.execute("SELECT * FROM events WHERE deployment=?", (dep,)).fetchone()
        if old is not None:
            if old != event:
                raise ValueError("conflicting receipt")
            return version
        if version:
            db.execute("INSERT OR IGNORE INTO packages VALUES (?,?)", (version, payload))
        db.execute("INSERT INTO events VALUES (?,?,?,?,?,?)", event)
        if version:
            week = datetime.fromisoformat(when).strftime("%G-W%V")
            db.execute("INSERT OR IGNORE INTO weeks VALUES (?,?)", (week, dep))
    return version


def evaluate(db, sales):
    """Sales are preselected. Never infer the effective sale time from ingestion."""
    cached, rows = None, {}
    for sale in sales:
        result = {"sale": sale["item_id"]}
        try:
            if sale.get("precision") != "instant":
                raise ValueError
            when = instant(sale.get("sold_at"))
        except (ValueError, TypeError):
            yield dict(result, status="uncertain_time")
            continue
        events = db.execute("SELECT deployment,at,version FROM events WHERE at<=? ORDER BY at DESC LIMIT 2",
                            (when,)).fetchall()
        if not events:
            yield dict(result, status="no_prior_event")
            continue
        dep, at, version = events[0]
        if at == when or (len(events) == 2 and events[1][1] == at):
            yield dict(result, status="uncertain_order")
            continue
        if version is None:
            yield dict(result, status="gap")
            continue
        result.update(deployment=dep, published_at=at, version=version)
        if version != cached:
            data = db.execute("SELECT payload FROM packages WHERE version=?", (version,)).fetchone()
            if not data or digest(data[0]) != version:
                raise ValueError("missing or changed package")
            rows = json.loads(data[0])["rows"]
            cached = version
        row = rows.get(sale["card"], {}).get(str(sale["grade"]))
        if not row or not row["own"]:
            yield dict(result, status="ineligible")
            continue
        price = cents(sale["price_usd"])
        yield dict(result, status="matched", inside=row["low"] <= price <= row["high"],
                   sale_cents=price, **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database")
    sub = parser.add_subparsers(dest="action", required=True)
    add = sub.add_parser("record")
    add.add_argument("receipt", type=Path)
    add.add_argument("page", nargs="?", type=Path)
    score = sub.add_parser("compare")
    score.add_argument("sales", type=Path, help="Preselected sales, one JSON per line")
    score.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "compare" and not Path(args.database).is_file():
        parser.error("missing ledger")
    db = open_db(args.database)
    try:
        if args.action == "record":
            print(record(db, json.loads(args.receipt.read_bytes()),
                         args.page.read_bytes().decode() if args.page else None))
        else:
            counts = Counter()
            with args.sales.open(encoding="utf8") as src, args.output.open("x", encoding="utf8") as out:
                for res in evaluate(db, map(json.loads, src)):
                    counts[res["status"]] += 1
                    print(json.dumps(res), file=out)
            print(json.dumps(counts))
    finally:
        db.close()


if __name__ == "__main__":
    main()
