"""D158: Japanese printings in the queue that wait for their sales check (found by scripts/ja_complete.py).

Usage: python scripts/ja_due.py   prints their ids (with a tcgcharts page), one batch of 8 per line.
"""
import json
import sys
import os

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "prototype", "data")
q = json.load(open(os.path.join(DATA, "candidates_queue.json")))
have = {c["id"] for c in json.load(open(os.path.join(DATA, "cards_ja.json"))) if not c.get("pending")}
ids = [k for k, r in q.items() if r.get("lang") == "ja" and r.get("tc_id") and k not in have
       and r.get("status") in (("in_valutazione", "pronta", "attesa_vendite", "attesa_coerenza") if "--recheck" in sys.argv
                               else ("in_valutazione", "pronta")) and r.get("en_same") is not False]   # D232: --recheck after a rule change
# D284: a card checked in the last 7 days and still waiting is not checked again (else the chained runs loop on the same 60)
import datetime  # noqa: E402
st = json.load(open(os.path.join(DATA, "requests_status.json"))) if os.path.exists(os.path.join(DATA, "requests_status.json")) else {}
week = str(datetime.date.today() - datetime.timedelta(days=7))
_en0 = {c["id"] for c in json.load(open(os.path.join(DATA, "cards.json")))}
_tw0 = {c.get("en") for c in json.load(open(os.path.join(DATA, "cards_ja.json"))) if not c.get("pending") and c.get("en")}
if "--recheck" not in sys.argv:   # 22 Nov: the twin of an English card still without one is never held back by the 7 days
    # 25 Nov: the twin exception waits one day: with nothing new to price, the chain looped every 15 minutes on the same 44 twins
    # (all short of sales in the 90 days an anonymous request sees, D345), spending requests for nothing
    day = str(datetime.date.today() - datetime.timedelta(days=1))
    ids = [k for k in ids if not ((st.get(k) or {}).get("checked", "") >= week) or
           (q[k].get("en") in _en0 and q[k].get("en") not in _tw0 and not ((st.get(k) or {}).get("checked", "") >= day))]
# 18 Nov 2026: the twins of English cards already on the site first (they complete a card page and the Japanese
# index), then by tcgcharts rank; before, queue order left the twins behind 1.500 Japanese-only cards
_en = {c["id"] for c in json.load(open(os.path.join(DATA, "cards.json")))}
# 20 Nov (Oscar: "dobbiamo tirare dentro carte che ancora non ne hanno di gemelle in modo prioritario assolutamente"):
# first the twins of English cards with no Japanese twin on the site yet, then the other twins, then the rest
_twinned = {c.get("en") for c in json.load(open(os.path.join(DATA, "cards_ja.json"))) if not c.get("pending") and c.get("en")}
# 4 Dec 2026 (D358, Oscar: "procediamo con tutto"): right after those twins, the cards of the perimeter (first 2.000
# positions of the ranking), so the coverage reaches 100% before the rest of the Japanese queue
ids.sort(key=lambda k: (0 if q[k].get("en") in _en and q[k].get("en") not in _twinned else
                        1 if (q[k].get("rank") or 1e9) <= 2000 else 2 if q[k].get("en") in _en else 3,
                        q[k].get("rank") or 1e9))
for i in range(0, len(ids), 8):
    print(" ".join(ids[i:i + 8]))
