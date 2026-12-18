"""D403 (§87): the calibrated parameters of the site's latest build, for the engine gate of Approva.

Usage: python scripts/engine_params.py prototype/data/real.json results/engine_params.json
Only the values the calibration chooses (GRID of slabwise/calibrate.py); the engine's switches stay those of the
gate's own options (--adopted --v120)."""
import datetime
import json
import sys

from slabwise.calibrate import GRID

src, dst = sys.argv[1], sys.argv[2]
p = json.load(open(src)).get("params") or {}
keep = {k: p[k] for k in GRID if k in p}
if len(keep) != len(GRID):
    sys.exit(f"parametri incompleti in {src}: {sorted(set(GRID) - set(keep))}")
json.dump(dict(asof=datetime.date.today().isoformat(), params=keep), open(dst, "w"), indent=1)
print("parametri del motore:", keep)
