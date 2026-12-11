"""Why a card of the queue stays in "attesa_coerenza" (11 Dec 2026, coverage of the perimeter, D376): its sales of the
last year with the title reader's verdict, and the cards the contradicting titles were read as.

  PYTHONPATH=. python scripts/why_titles.py smp-SM158 basep-34 ja:pokemon-vs-91
"""
import collections
import json
import os
import sys
import urllib.parse
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import card_requests as cr  # noqa: E402
from slabwise.sources import auction_titles as at  # noqa: E402

q = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "prototype", "data", "candidates_queue.json")))
since = (date.today() - timedelta(days=365)).isoformat()
for key in sys.argv[1:]:
    r = q[key]
    it = dict(id=r["tc_id"], cardType=r.get("tc_type") or "base")
    if key.startswith(("ja:", "zh:")):
        at.JA_CATALOGUE[key] = tuple(r["entry"])
    else:
        card = cr.tcgdex("en", key)
        if r.get("tc_no") and cr.num_key(str(r["tc_no"])) != cr.num_key(card["no"]) and str(r["tc_no"]).isdigit():
            card = dict(card, no=str(r["tc_no"]))
        cr.temp_entry(card, "en", key)
        print(f"\n== {key}: voce {at.CATALOGUE.get(key)}")
    verdict, other, ex = collections.Counter(), collections.Counter(), collections.defaultdict(list)
    for g in (10, 9, 8, 7):
        for page in range(1, 7):
            d = cr.get(f"{cr.TCG}/api/card-sales?" + urllib.parse.urlencode({"cardId": it["id"], "cardType": it["cardType"], "sort": "sold_date", "order": "DESC",
                                                                            "page": page, "limit": 100, "company": "PSA", "grade": g}))["data"]
            old = False
            for s in d["sales"]:
                if (s.get("sold_date") or "")[:10] < since:
                    old = True
                    continue
                if s.get("is_excluded"):
                    continue
                t = s.get("title") or ""
                ok, why = at.accept_assigned(t, key)
                verdict[why] += 1
                if not ok:
                    k, w = at.match_title(t)
                    other[k or w] += 1
                    if len(ex[why]) < 6:
                        ex[why].append(t[:110])
            if old or not d["pagination"].get("has_next"):
                break
    print(f"== {key}: {sum(verdict.values())} vendite; esiti {dict(verdict)}")
    print("   lette come:", other.most_common(6))
    for why, ts in ex.items():
        print(f"   [{why}]")
        for t in ts:
            print("     ", t)
