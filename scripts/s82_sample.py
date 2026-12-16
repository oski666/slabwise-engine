"""Protocol §82 (registered 14 Dec 2026): sample for the hand reading of the radar cards.
R1: 50 "pronta_radar" cards at random (seed 82) and, for each, 5 of its recognised sales at random; the titles are then
read by hand and judged in data/raw/eccezioni/s82_lettura.json (private repo). R2: duplicates by name, set and number.

  PYTHONPATH=. python scripts/s82_sample.py prototype/data/candidates_queue.json prototype/data/real.json out.json
"""
import json
import random
import sys

sys.path.insert(0, "scripts")
import card_requests as cr  # noqa: E402
from slabwise.sources import auction_titles as at  # noqa: E402

qpath, real, out = sys.argv[1:4]
Q = json.load(open(qpath))
ready = sorted(k for k, e in Q.items() if e.get("status") == "pronta_radar")
rng = random.Random(82)
pick = rng.sample(ready, min(50, len(ready)))
res = []
for k in pick:
    e = Q[k]
    lang = "ja" if k.startswith("ja:") else "en"
    cid = k[3:] if lang == "ja" else k
    try:
        card = cr.tcgdex(lang, cid)
    except Exception:                                    # not in TCGdex: the queue's own name, set and number
        card = dict(name=e["name"], set=e["set"], no=str(e.get("tc_no") or e.get("no")), total=None, year=None)
    if e.get("tc_no"):
        card = dict(card, no=str(e["tc_no"]))
    cr.temp_entry(card, lang, k)
    rec = []
    for g in (10, 9, 8, 7):
        d = cr.get(f"{cr.TCG}/api/card-sales?company=PSA&grade={g}&sort=sold_date&order=DESC&limit=100&page=1&cardId={e['tc_id']}&cardType={e['tc_type']}")["data"]
        for s in d["sales"]:
            if s.get("is_excluded"):
                continue
            t = s.get("title") or ""
            if k.startswith("ja:") and "snkr" in (s.get("platform") or s.get("source") or "").lower():
                if str(s.get("grade") or "") == str(g):
                    rec.append(dict(g=g, title=t, platform=s.get("platform"), date=s.get("sold_date"), price=s.get("price")))
                continue
            ok, _ = at.accept_assigned(t, k)
            if ok and at.grade_from_title(t) == g:
                rec.append(dict(g=g, title=t, platform=s.get("platform"), date=(s.get("sold_date") or "")[:10], price=s.get("price")))
    at.CATALOGUE.pop(k, None)
    at.JA_CATALOGUE.pop(k, None)
    five = random.Random(82 + len(res)).sample(rec, min(5, len(rec)))
    res.append(dict(id=k, name=e["name"], set=e["set"], no=e.get("tc_no") or e.get("no"), recognised=len(rec), sales=five))
    print(k, e["name"], "|", e["set"], "#", e.get("tc_no"), len(rec), flush=True)
# R2: same name, set and number already in the catalogue under another id
D = json.load(open(real))
norm = lambda x: str(x or "").lower().replace("é", "e").strip()  # noqa: E731
have = {(norm(c.get("name")), norm(c.get("set")), norm(c.get("no")).lstrip("0")): c["id"] for c in D["cards"]}
dups = [(k, have[(norm(Q[k]["name"]), norm(Q[k]["set"]), norm(Q[k].get("tc_no") or Q[k].get("no")).lstrip("0"))])
        for k in ready if (norm(Q[k]["name"]), norm(Q[k]["set"]), norm(Q[k].get("tc_no") or Q[k].get("no")).lstrip("0")) in have]
json.dump(dict(cards=res, ready=len(ready), dups=dups), open(out, "w"), ensure_ascii=False, indent=1)
print("R2 doppioni:", dups)
