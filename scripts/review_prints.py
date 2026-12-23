"""D407. Private diagnostic only. Reads a sales CSV, writes proposed checks to a new JSONL."""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "prototype/data"
NUMBER = re.compile(r"(?<![\w/])(\d{1,3})\s*/\s*(\d{1,3}|[a-z]{1,4}-?p|p)(?![\w/])", re.I)
REPRINT = re.compile(r"\b(world championships?|mcdo[n]+ald[’']?s|terastal|starter set)\b")
PROMO = re.compile(r"^ja:([a-z]+)-promos-")
DECK = re.compile(r"\bdeck\s*#?0*(\d{1,3})\s+([a-z]+)\b")


def catalogue():
    cards = {}
    for filename in ("cards.json", "cards_ja.json", "cards_zh.json"):
        for c in json.loads((ROOT / filename).read_bytes()):
            cards[c["id"]] = c
    return cards


def name(card, cards):
    label = card.get("n") or card.get("name") or ""
    if not re.search("[a-z]", label, re.I):
        label = cards.get(card.get("en"), {}).get("n", "")
    base = label.lower().split(" (")[0].strip()
    return re.sub(r"\s+(?:ex|gx|v|vstar|vmax|☆|δ)$", "", base)


def inspect(card, title, cards, species):
    t = " ".join((title or "").lower().split())
    if not t or not card:
        return "insufficient"
    cid = card.get("id", "")
    label = name(card, cards)
    no = str(card.get("no") or "")
    size = str(card.get("tot") or "")
    promo = PROMO.match(cid)
    if no.isdigit():
        pairs = [(int(n), d) for n, d in NUMBER.findall(t) if int(n) == int(no)]
        expected = promo[1] if promo and promo[1] == "p" else size
        if expected == "p" and pairs and not any(d == "p" for _, d in pairs):
            return "number_suffix"
        if expected.isdigit() and pairs:
            totals = [int(d) for _, d in pairs if d.isdigit()]
            if totals and int(expected) not in totals:
                if any(len(str(t)) < len(str(int(expected))) for t in totals):
                    return "insufficient"
                return "number_suffix"
        deck = DECK.search(t)
        if deck and int(deck[1]) == int(no) and label:
            printed = t[deck.start(2):].replace("’", "'")
            expected_name = label.replace("’", "'")
            # A Gym deck and the expansion can share owner, species and number.
            if re.search(r"\b(?:yamabuki|hanada) city gym deck\b", t):
                group = str(card.get("set_en") or card.get("set") or "").lower()
                owner = re.match(r"(?:sabrina|misty)'s\s+([a-z]+)", printed)
                if owner and owner[1] != expected_name.split()[-1] and owner[1] in species:
                    return "deck_species"
                if owner and not group:
                    return "insufficient"
                if owner and "deck" not in group:
                    return "edition_marker"
            if re.match(re.escape(expected_name) + r"(?![\w.])", printed):
                if " " in expected_name:
                    return "insufficient"
            elif deck[2] in species and deck[2] != label:
                return "deck_species"
    if not label or not re.fullmatch("[a-z]{3,}", label):
        return "insufficient"
    tokens = set(re.findall("[a-z]+", t))
    if label not in tokens:
        return "other_species" if tokens & species else "insufficient"
    mark = REPRINT.search(t)
    group = str(card.get("set_en") or card.get("set") or "").lower()
    if mark and group and re.sub("[’']", "", mark[0]) not in re.sub("[’']", "", group):
        if mark[0] == "starter set" and not promo:
            return "no_signal"
        return "edition_marker"
    return "no_signal"


def vocabulary(cards):
    words = {name(c, cards) for c in cards.values()}
    return {w for w in words if re.fullmatch("[a-z]{4,}", w)} - {
        "energy", "trainer", "pokemon", "switch", "collector", "judge", "copycat", "friends"}


def scenario(row):
    """D275 stores the rounded ratio (with / without) minus one."""
    pull, value = row.get("pull"), row.get("value")
    if row.get("in_use") is not True or pull is None or not value or pull <= -1:
        return None
    return round(value / (1 + pull), 2)


def review(rows, cards, output):
    species = vocabulary(cards)
    counts = Counter()
    for r in rows:
        counts["rows"] += 1
        excluded = str(r.get("excluded") or "").strip().lower() not in ("", "0", "false", "no")
        if excluded or str(r.get("confirmed", "")).strip().lower() in ("1", "true", "yes"):
            counts["decided"] += 1
            continue
        card = cards.get(r["card"].split("/")[0])
        reason = inspect(card, r.get("title"), cards, species)
        counts[reason] += 1
        if reason in ("insufficient", "no_signal"):
            continue
        record = {k: r.get(k) for k in ("item_id", "card", "grade", "date", "title")}
        record.update(reason=reason, expected_set=card.get("set"), number=card.get("no"),
                      expected_name=name(card, cards), without_one=scenario(r))
        print(json.dumps(record, ensure_ascii=False), file=output)
    return counts


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sales", type=Path)
    cli.add_argument("report", type=Path)
    args = cli.parse_args()
    with args.sales.open(encoding="utf-8-sig", newline="") as src, args.report.open("x", encoding="utf-8") as out:
        print(json.dumps(review(csv.DictReader(src), catalogue(), out)))
