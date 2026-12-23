"""D407. Private diagnostic only. Reads a sales CSV, writes proposed checks to a new JSONL."""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "prototype/data"
NUMBER = re.compile(r"(?<![\w/])(\d{1,3})\s*/\s*(\d{1,3}|[a-z]{1,4}-?p|p)(?![\w/])", re.I)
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
            # The 30th reprint retains the original printed 4/102.
            if cid == "30th-c-004" and int(no) == 4 and 102 in totals:
                if any(d not in (30, 102) for d in totals):
                    return "number_suffix"
                if not (re.search(r"\b(?:30th|30c)\b", t)
                        or ("classic collection" in t and re.search(r"\b2026\b", t))):
                    return "insufficient"
                totals = [d for d in totals if d != 102]
            if totals and int(expected) not in totals:
                if any(len(str(t)) < len(str(int(expected))) for t in totals):
                    return "insufficient"
                return "number_suffix"
        deck = DECK.search(t)
        # Compare the species after the deck number, not the full game label.
        if label == "charizard g lv.x" and deck and deck[2] == "charizard":
            label = "charizard"
        if deck and int(deck[1]) == int(no) and deck[2] in species and label and deck[2] != label:
            return "deck_species"
    if not label or not re.fullmatch("[a-z]{3,}", label):
        return "insufficient"
    tokens = set(re.findall("[a-z]+", t))
    if label not in tokens:
        return "other_species" if tokens & species else "insufficient"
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
        if r.get("excluded") or str(r.get("confirmed", "")).lower() in ("1", "true", "yes"):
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
