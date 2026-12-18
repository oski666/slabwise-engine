"""Card images at 440 px (webp data URIs), keyed by card id.

18 Dec 2026: prototype/data/hires.json passed GitHub's 100 MB limit for one file and Approva could not push. The
images up to then are frozen in prototype/data/hires_<n>.json (about 50 MB each, never written again); new images
go to hires.json as before. Readers take them all through load_hires(); writers keep writing hires.json only.
When hires.json nears 50 MB, move it to the next hires_<n>.json and start an empty one."""
import glob
import json
import os


def load_hires(data_dir):
    out = {}
    for p in sorted(glob.glob(os.path.join(data_dir, "hires_*.json"))):
        out.update(json.load(open(p)))
    live = os.path.join(data_dir, "hires.json")
    if os.path.exists(live):
        out.update(json.load(open(live)))
    return out
