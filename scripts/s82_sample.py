"""Protocol §82 (registered 14 Dec 2026) and §86 (16 Dec 2026, D397): sample for the hand reading of the radar cards.
§86: --s86 first measures again every radar card "pronta_radar" or "in_valutazione" with the number rule (D397), then samples
with seed 86 among those still "pronta_radar", reading the sales with the same rule.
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
S86 = "--s86" in sys.argv
SEED = 86 if S86 else 82
if S86:                                                   # measure again with D397
    have = {c["id"] for c in json.load(open(real))["cards"]}
    for k, e in sorted(Q.items()):
        if not (e.get("radar") and e.get("status") in ("pronta_radar", "in_valutazione")):
            continue
        try:
            if e.get("lang") in ("ja", "zh"):
                st = cr.check_ja(k, {"id": e["tc_id"], "cardType": e["tc_type"], "set": e.get("tc_set"), "url": e["tc_url"]}, e["entry"], radar=True)
            else:
                it = dict(id=e["tc_id"], cardType="base", url=e.get("tc_url"), set=e.get("tc_set"), cardNumber=e.get("tc_no"), img=e.get("tc_img")) \
                    if e.get("tc_id") and e.get("tc_url") and (e.get("tc_type") or "base") == "base" else None
                st = cr.check({"lang": "en", "id": k, "rank": e.get("rank"), "radar": True}, have, it)
        except Exception as x:
            st = dict(status="errore", detail=str(x)[:80])
        print("misura", k, e.get("status"), "->", st.get("status"), st.get("recognised"), flush=True)
        e.update(s86_status=st.get("status"), s86_recognised=st.get("recognised"), s86_n=st.get("n"))
    ready = sorted(k for k, e in Q.items() if e.get("s86_status") == "pronta_radar")
else:
    ready = sorted(k for k, e in Q.items() if e.get("status") == "pronta_radar")
rng = random.Random(SEED)
pick = rng.sample(ready, min(50, len(ready)))
res = []
for k in pick:
    e = Q[k]
    lang = "ja" if (e.get("lang") in ("ja", "zh") or k.startswith(("ja:", "zh:"))) else "en"
    cid = k.split(":", 1)[1] if lang == "ja" else k
    try:
        card = cr.tcgdex(lang, cid)
    except Exception:                                    # not in TCGdex: the queue's own name, set and number
        card = dict(name=e["name"], set=e["set"], no=str(e.get("tc_no") or e.get("no")), total=None, year=None)
    if e.get("tc_no"):
        card = dict(card, no=str(e["tc_no"]))
    need_no = None
    if S86:
        need_no = (str(e["entry"][1]) if int(e["entry"][1]) >= 0 else e.get("tc_no")) if lang == "ja" else \
            (card["no"] if cr.needs_number(lang, cid, card["name"]) else None)
    if lang == "ja":
        at.JA_CATALOGUE[k] = tuple(e["entry"])
    else:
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
            if ok and need_no is not None and not cr.num_in_title(t, need_no):
                ok = False
            if ok and at.grade_from_title(t) == g:
                rec.append(dict(g=g, title=t, platform=s.get("platform"), date=(s.get("sold_date") or "")[:10], price=s.get("price")))
    at.CATALOGUE.pop(k, None)
    at.JA_CATALOGUE.pop(k, None)
    five = random.Random(SEED + len(res)).sample(rec, min(5, len(rec)))
    res.append(dict(id=k, name=e["name"], set=e["set"], no=e.get("tc_no") or e.get("no"), need_no=need_no, recognised=len(rec), sales=five))
    print(k, e["name"], "|", e["set"], "#", e.get("tc_no"), len(rec), flush=True)
# R2: same name, set and number already in the catalogue under another id
D = json.load(open(real))
norm = lambda x: str(x or "").lower().replace("é", "e").strip()  # noqa: E731
have = {(norm(c.get("name")), norm(c.get("set")), norm(c.get("no")).lstrip("0")): c["id"] for c in D["cards"]}
dups = [(k, have[(norm(Q[k]["name"]), norm(Q[k]["set"]), norm(Q[k].get("tc_no") or Q[k].get("no")).lstrip("0"))])
        for k in ready if (norm(Q[k]["name"]), norm(Q[k]["set"]), norm(Q[k].get("tc_no") or Q[k].get("no")).lstrip("0")) in have]
json.dump(dict(cards=res, ready=len(ready), dups=dups, measured={k: dict(status=e.get("status"), s86=e.get("s86_status"), rec=e.get("s86_recognised")) for k, e in Q.items() if "s86_status" in e}), open(out, "w"), ensure_ascii=False, indent=1)
print("R2 doppioni:", dups)
