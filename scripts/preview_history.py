"""Read-only reconciliation of a local weekly queue and sales export."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import tempfile

if __package__:
    from . import hist_todo, tc_history_merge as importer
else:
    import hist_todo
    import tc_history_merge as importer


def reconcile(queue, fresh):
    if not isinstance(queue, list) or not queue:
        raise ValueError("Missing or empty weekly queue")
    expected = set()
    for entry in queue:
        if not isinstance(entry, list) or len(entry) != 3:
            raise ValueError("Invalid queue entry")
        card, external, kind = entry
        if not isinstance(card, str) or not card.strip() or card in expected or not external or not kind:
            raise ValueError("Invalid or duplicate card in queue")
        expected.add(card)
    grades = defaultdict(set)
    for card, grade, _ in fresh:
        if card not in expected:
            raise ValueError("Export includes a card outside the selected queue")
        grades[card].add(grade)
    return {card: sorted({7, 8, 9, 10} - grades[card]) for card in sorted(expected)
            if len(grades[card]) < 4}


def preview(root, queue, export):
    choices = json.loads(queue.read_bytes())
    fresh = importer.read_export(export)
    gaps = reconcile(choices, fresh)
    missing = [c for c, grades in gaps.items() if len(grades) == 4]
    print(f"{len(choices)} carte attese, {len(fresh)} vendite distinte in ingresso")
    print(f"{len(missing)} carte senza righe, {sum(map(len, gaps.values()))} coppie carta/voto senza righe")
    if gaps:
        print("Verificare il riepilogo del giro. Zero vendite e lettura incompleta non sono distinguibili.")
        for card, grades in gaps.items():
            print(card, *grades)
    hist_todo.checked_archive(root)
    with tempfile.TemporaryDirectory() as tmp:
        importer.stage(root / "data/raw/tcgcharts", Path(tmp), fresh)
    print("Solo simulazione. Nessuna modifica all'archivio.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queue", type=Path)
    parser.add_argument("export", type=Path)
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[2] / "slabwise-data")
    args = parser.parse_args()
    preview(args.data, args.queue, args.export)
