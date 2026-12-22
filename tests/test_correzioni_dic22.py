"""D408 (studio passes), D409 (Slab-Meter volume), D410 (photo note), D411 (few own sales), D412 (one seal a week)."""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

from slabwise.meter import rescore, settled_week, volume

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")


def run_node(tmp_path, code):
    p = tmp_path / "t.mjs"
    p.write_text(code)
    r = subprocess.run(["node", str(p)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@node
def test_studio_needs_a_signed_pass(tmp_path):
    shutil.copytree(os.path.join(ROOT, "functions"), tmp_path / "functions")
    (tmp_path / "package.json").write_text('{"type": "module"}')
    out = run_node(tmp_path, """
import {CREATOR_HASHES, sha256, signPass, readPass, studioAccess} from "./functions/_creators.js";
import {onRequest} from "./functions/studio.js";
const S = "x".repeat(40), h = CREATOR_HASHES[0], H = await sha256("prova");
const env = {CREATOR_SECRET: S, STUDIO_PASSWORD: "pw", CREATOR_CODES: H, ASSETS: {fetch: async () => new Response("studio")}};
const req = (c, a) => new Request("https://s/studio", {headers: {...(c ? {cookie: "sw_creator=" + c} : {}), ...(a ? {authorization: "Basic " + btoa(a)} : {})}});
const p = await signPass(env, h), inv = (c, e) => onRequest({request: new Request("https://s/studio?invito=" + c), env: e});
const ok = await inv("prova", env), ck = ok.headers.getSetCookie()[0].split(";")[0].split("=")[1];
console.log(JSON.stringify({
  bare: await studioAccess(req(h), env), good: await studioAccess(req(p), env), cookie: await studioAccess(req(ck), env),
  other: await readPass({...env, CREATOR_SECRET: "y".repeat(40)}, p), late: await readPass(env, p, Date.now() + 366 * 864e5),
  forged: await readPass(env, p.replace(/^[^.]+/, H)), removed: await readPass({CREATOR_SECRET: S}, ck),
  nosecret: await readPass({}, p), shortsecret: await signPass({CREATOR_SECRET: "abc"}, h),
  owner: await studioAccess(req(null, "slabwise:pw"), env), wrong: await studioAccess(req(null, "slabwise:no"), env),
  nopw: await studioAccess(req(), {CREATOR_SECRET: S}), invite: ok.status, bad: (await inv("no", env)).status, off: (await inv("prova", {...env, CREATOR_SECRET: ""})).status,
  page: (await onRequest({request: req(h), env})).status}));
""")
    assert out == dict(bare=None, good="creator", cookie="creator", other=False, late=False, forged=False, removed=False, nosecret=False,
                       shortsecret=None, owner="owner", wrong=None, nopw=None, invite=302, bad=403, off=503, page=401)


def test_volume_waits_for_the_collection():
    # a flat market of 100 sales a week; the last two weeks are still being collected
    counts = {w: 100 for w in range(20)}
    for last_day in range(7 * 19, 7 * 20):                    # any day of week 19
        c = dict(counts)
        c[19], c[18], c[17] = 5, 40, 80
        w, now, base, ratio = volume(c, last_day)
        assert w * 7 + 6 <= last_day - 14 and last_day - 14 < (w + 1) * 7 + 6
        if w <= 16:
            assert (now, base, ratio) == (100, 100, 1.0)
    assert settled_week(7 * 19 + 6) == 17                     # week 17 ended exactly 14 days before
    assert settled_week(7 * 19 + 5) == 16


def test_volume_still_sees_a_real_fall():
    c = {w: 100 for w in range(20)}
    c[16] = 50
    assert volume(c, 7 * 19)[3] == 0.5
    assert volume({}, 7 * 19)[3] == 1.0


def test_rescore_touches_only_the_volume():
    m = {"score": 16.2, "degrees": 34.5, "state": "gelo", "parts": {"breadth": 23.8, "volume": 14.5, "highs": 23.2, "index": 3.2}, "up": 404, "sales_week": 18018, "sales_avg8": 27917.9}
    r = rescore(m, 100, 100, 1.0, "2026-11-27", "2026-12-03")
    assert r["parts"] == dict(m["parts"], volume=50.0) and r["up"] == 404
    assert abs(r["score"] - 25.05) < 0.06 and r["degrees"] == 35.3 and r["state"] == "freddo" and r["sales_week"] == 100


def test_slabmeter_script(tmp_path):
    days = [f"2026-{m:02d}-{d:02d}" for m in (9, 10, 11, 12) for d in range(1, 31)][:110]
    csv = tmp_path / "s.csv"
    rows = ["item_id,date,card,grade,price_usd,venue"] + [f"ebay:{i}-{k},{x},base1-4,{9 + k % 2},{100 + i + k},ebay" for i, x in enumerate(days) for k in range(4)]
    csv.write_text("\n".join(rows) + "\n")
    real = tmp_path / "real.json"
    real.write_text(json.dumps({"cards": [], "slabmeter": {"score": 0, "degrees": 33, "state": "gelo", "parts": {"breadth": 50, "volume": 0, "highs": 50, "index": 50}}}))
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "slabmeter.py"), str(real), str(csv)], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=ROOT))
    assert r.returncode == 0, r.stderr
    m = json.loads(real.read_text())["slabmeter"]
    assert m["state"] == "tiepido" and m["week_to"] < days[-1] and m["sales_week"] > 0


def _app_piece(start, end):
    s = open(os.path.join(ROOT, "prototype", "v7", "src", "app.html"), encoding="utf-8").read()
    i = s.index(start)
    return s[i:s.index(end, i)]


@node
def test_few_sales_and_photo_notes(tmp_path):
    code = ('const LANG = "it", tx = (a, b) => a, D = {};\n' + _app_piece("const TIER_KEY", "/* D66:")
            + _app_piece("const tierWhy", "const STK =") + _app_piece("const PHOTO_1ST", "/* D374")
            + """
const g = (n, tier) => ({sales_all: n, tier}), c = (id, variant) => photoNote({id, variant});
console.log(JSON.stringify({t: [tierK(g(1, "Stimato")), tierK(g(2, "Stimato")), tierK(g(3, "Stimato")), tierK(g(9, "Vendite fresche")), tierK({})  || null],
  why: [tierWhy(g(1, "Stimato")), tierWhy(g(2, "Poco sicuro")), tierWhy(g(5, "Stimato"))],
  none: [c("base1-4/1st", "1st"), c("lc-3"), c("swsh7-215"), c("base4-4"), c("ja:base-expansion-pack-103")],
  some: [c("base1-4"), c("neo4-107"), c("base1-4/shadowless", "shadowless"), c("lc-3/reverse", "reverse"), c("base1-58/1st-red", "1st-red")]}));""")
    out = run_node(tmp_path, code)
    assert out["t"] == ["lo", "lo", "mid", "hi", None]
    assert "una sola vendita" in out["why"][0] and "solo 2 vendite" in out["why"][1] and "modello" in out["why"][2]
    assert out["none"] == [""] * 5
    assert all("senza quel timbro" in x for x in out["some"][:3]) and all("condivisa" in x for x in out["some"][3:])


def test_first_seal_of_the_week_stays(tmp_path):
    new, pub = tmp_path / "new", tmp_path / "pub"
    new.mkdir(), pub.mkdir()
    (pub / "2026-12-21.json").write_text("first"), (pub / "2026-12-21.json.ots").write_text("first-stamp")
    (pub / "2026-12-14.json").write_text("old"), (pub / "2026-12-14.json.ots").write_text("pending")
    (new / "2026-12-21.json").write_text("second"), (new / "2026-12-21.json.ots").write_text("second-stamp")
    (new / "2026-12-22.json").write_text("same week, other day")
    (new / "2026-12-14.json").write_text("old"), (new / "2026-12-14.json.ots").write_text("confirmed")
    (new / "2026-12-28.json").write_text("next"), (new / "2026-12-28.json.ots").write_text("next-stamp")
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "seal.py"), "--merge", str(new), str(pub)], check=True, capture_output=True)
    got = {f.name: f.read_text() for f in pub.iterdir()}
    assert got == {"2026-12-21.json": "first", "2026-12-21.json.ots": "first-stamp", "2026-12-14.json": "old", "2026-12-14.json.ots": "confirmed",
                   "2026-12-28.json": "next", "2026-12-28.json.ots": "next-stamp"}


def test_workflow_never_prefers_the_later_seal():
    y = open(os.path.join(ROOT, ".github", "workflows", "sito.yml"), encoding="utf-8").read()
    step = y[y.index("Weekly sealed snapshot"):y.index("Scorecard (D105)")]
    assert "--merge data/seals /tmp/pub/data/seals" in step
    assert not re.search(r"-X theirs &&|cp -a data/seals/\. ", step)
