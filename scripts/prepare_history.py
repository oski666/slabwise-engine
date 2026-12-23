"""Prepare the local weekly queue. No writes to either checkout."""
import json
from pathlib import Path
import subprocess
import tempfile

import hist_todo


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def remote(root):
    line = git(root, "ls-remote", "--exit-code", "origin", "refs/heads/main")
    return line.split()[0]


def prepare(engine, data):
    refs = remote(engine), remote(data)
    if git(data, "rev-parse", "HEAD") != refs[1]:
        raise ValueError("Aggiornare la copia privata prima del giro")
    # Allow a development branch only if the catalogue matches the remote main.
    paths = ["prototype/data/" + n + ".json" for n in
             ("cards", "cards_ja", "candidates_queue", "requests_status")]
    for root, ref, files in [(engine, refs[0], paths), (data, refs[1], ["data/raw/tcgcharts/cards.json"])]:
        for path in files:
            if git(root, "rev-parse", ref + ":" + path) != git(root, "hash-object", "--", path):
                raise ValueError("File locale diverso da main: " + path)
    with tempfile.TemporaryDirectory() as tmp:
        queue = Path(tmp) / "todo.json"
        hist_todo.main(data, queue)
        if refs != (remote(engine), remote(data)):
            raise ValueError("Aggiornamento durante il controllo. Ripetere il giro")
        items = json.loads(queue.read_text(encoding="utf-8"))
        if items:
            dest = Path(tempfile.mkdtemp(prefix="slabwise-")) / "todo.json"
            dest.write_bytes(queue.read_bytes())
            print(f"Lista privata pronta per il browser locale: {dest}")
            return dest
        print("Nessuna raccolta necessaria per il catalogo D402.")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    try:
        prepare(root, root.parent / "slabwise-data")
    except (OSError, ValueError, EOFError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Controllo non completato. Non riutilizzare liste precedenti. {error}")
