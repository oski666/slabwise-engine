"""D388: active listings of Yahoo! Auctions (Japan) for the Slabvalve, in trial (protocol §83).

The search page (allowed by robots.txt; /closedsearch is not) carries titles and prices in the page data. For a Japanese
card with a Japanese name in the catalogue we search "PSA<g> <name> <no>/<tot>" and keep the listings whose title the
reader assigns to that card (match_title, the strict reading) in that grade. Only counts are kept, no listing (D225).

  python scripts/yahoo_listings.py prova <out.json>     §83: 30 cards (seed 83), every listing with the reader's verdict
"""
import json
import os
import random
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from slabwise.sources import auction_titles as at  # noqa: E402

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "..", "prototype", "data")
URL = "https://auctions.yahoo.co.jp/search/search?"
PAUSE = 5.0                                              # D388: one request every 5 seconds
UA = "Mozilla/5.0 (compatible; Slabwise/1.0; +https://slabwise.pages.dev)"


def search(query):
    req = urllib.request.Request(URL + urllib.parse.urlencode({"p": query, "n": 50}), headers={"User-Agent": UA})
    html = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return []
    items = json.loads(m.group(1))["props"]["pageProps"]["initialState"]["search"]["items"]["listing"]["items"]
    return [dict(id=x.get("auctionId"), title=x.get("title") or "", price=x.get("price"), buy_now=x.get("buyNowPrice"),
                 bids=x.get("bidCount"), end=x.get("endTime")) for x in items]


def query_of(card, grade=10):
    return f"PSA{grade} {card['n']} {card['no']}/{card['tot']}" if card.get("tot") else f"PSA{grade} {card['n']} {card['no']}"


def read(card_id, listings, grade=10):
    """The reader's verdict on each listing: kept only when match_title gives this card and the title this grade."""
    out, seen = [], set()
    for x in listings:
        cid, why = at.match_title(x["title"])
        g = at.grade_from_title(x["title"])
        keep = cid == card_id and g == grade and x["id"] not in seen
        if keep:
            seen.add(x["id"])
        out.append(dict(x, reader=cid, why=why, grade=g, kept=keep))
    return out


def eligible(min_psa10=5):
    """Japanese catalogue cards with a Japanese name and at least min_psa10 PSA 10 sales in 90 days (from the site)."""
    jp = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")      # a Japanese name, not the English one with "(giapponese)"
    cards = [c for c in json.load(open(os.path.join(DATA, "cards_ja.json"))) if jp.search(c.get("n") or "") and c.get("no") and not c.get("pending")]
    try:
        n90 = json.load(open(os.environ["SLABWISE_JA90"]))      # card -> PSA 10 sales in 90 days, from the site data
    except (OSError, KeyError):
        n90 = None
    return [c for c in cards if n90 is None or n90.get(c["id"], 0) >= min_psa10]


def prova(out):
    pool = sorted(eligible(), key=lambda c: c["id"])
    random.Random(83).shuffle(pool)
    res = []
    for c in pool[:30]:
        q = query_of(c)
        try:
            ls = search(q)
        except Exception as e:
            res.append(dict(card=c["id"], query=q, error=str(e)[:100], listings=[]))
            time.sleep(PAUSE)
            continue
        rd = read(c["id"], ls)
        res.append(dict(card=c["id"], name=c["n"], no=c["no"], set=c.get("set"), query=q, found=len(ls),
                        kept=sum(x["kept"] for x in rd), listings=rd))
        print(f"  {c['id']} {q}: {len(ls)} annunci, {res[-1]['kept']} tenuti", flush=True)
        time.sleep(PAUSE)
    json.dump(dict(seed=83, cards=res), open(out, "w"), ensure_ascii=False, indent=1)
    print(f"§83: {sum(r.get('kept', 0) for r in res)} annunci tenuti su {sum(r.get('found', 0) for r in res)}; "
          f"{sum(1 for r in res if r.get('kept'))} carte su {len(res)} con almeno un annuncio", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "prova":
        prova(sys.argv[2])
