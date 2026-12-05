"""Bulbapedia pages for the reels' encyclopedia (spec docs/specs/2026-12-enciclopedia-reel.md, DATA_SOURCES).

For every set, Pokémon, illustrator and card of the catalogue, the page's wikitext from Bulbapedia's public MediaWiki
API, 50 titles per request, one request a second. The raw text stays in the private data (its licence, CC BY-NC-SA 2.5,
does not allow commercial use): data/raw/bulbapedia/<kind>.json.gz = {our key: {title, revid, fetched, text}}.
A page already read is read again only if its revision changed (one light request per 50 pages).

Usage: python scripts/bulbapedia.py <real.json> <slabwise-data folder> [--kinds sets,pokemon,illustratori,carte]
"""
import gzip
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import date

TITLES = {}
API = "https://bulbapedia.bulbagarden.net/w/api.php"
UA = "SlabwiseBot/1.0 (https://slabwise.pages.dev; encyclopedia for our own reels, 1 request/s)"


def api(params):
    url = API + "?" + urllib.parse.urlencode(dict(params, format="json", formatversion=2))
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                return json.load(r)
        except Exception as e:
            time.sleep(5 * (k + 1))
            err = e
    raise err


def clean(name):
    return re.sub(r"\s*\([^)]*\)\s*$", "", name or "").strip()


def set_card_titles(folder):
    """(our set key, card number) -> the card's page title, from the set lists ({{TCG ID|Set|Name|number}})."""
    path = os.path.join(folder, "sets.json.gz")
    out = {}
    if not os.path.exists(path):
        return out
    for key, p in json.load(gzip.open(path, "rt", encoding="utf-8")).items():
        for m in re.finditer(r"\{\{TCG ID\|([^|}]+)\|([^|}]+)\|([^|}]+)", p["text"]):
            st, name, no = (x.strip() for x in m.groups())
            out.setdefault((key, no.lstrip("0") or "0"), f"{name} ({st} {no})")
    return out


def targets(cards, folder=None):
    """Our key -> list of candidate page titles, for each kind."""
    sets, mons, ills, crd = {}, {}, {}, {}
    for c in cards:
        lang = c.get("lang") or "en"
        st = c.get("set") or ""
        if st and all(ord(ch) < 0x2E80 for ch in st):
            sets.setdefault(f"{lang}:{st}", [f"{st} (TCG)", st])
        if c.get("pokemon"):
            mons.setdefault(c["pokemon"], [f"{c['pokemon']} (Pokémon)"])
        if c.get("illustrator"):
            ills.setdefault(c["illustrator"], [c["illustrator"]])
        if st and c.get("no"):
            no = str(c["no"]).split("/")[0].lstrip("0") or "0"
            t = TITLES.get((f"{lang}:{st}", no))
            crd.setdefault(c["id"].split("/")[0], ([t] if t else []) + ([f"{clean(c['name'])} ({st} {c['no']})"] if lang == "en" else []))
    return dict(sets=sets, pokemon=mons, illustratori=ills, carte=crd)


def fetch(titles):
    """title -> (resolved title, revid, text) for the pages that exist, following redirects."""
    out = {}
    d = api(dict(action="query", prop="revisions", rvprop="ids|content", rvslots="main", redirects=1, titles="|".join(titles)))
    q = d.get("query", {})
    alias = {}
    for k in ("normalized", "redirects"):
        for x in q.get(k, []):
            alias[x["from"]] = x["to"]
    pages = {p["title"]: p for p in q.get("pages", []) if not p.get("missing") and p.get("revisions")}
    for t in titles:
        r = t
        for _ in range(3):
            r = alias.get(r, r)
        p = pages.get(r)
        if p:
            rev = p["revisions"][0]
            out[t] = (p["title"], rev["revid"], rev["slots"]["main"]["content"])
    return out


def main():
    real, data = sys.argv[1], sys.argv[2]
    kinds = sys.argv[sys.argv.index("--kinds") + 1].split(",") if "--kinds" in sys.argv else ["sets", "pokemon", "illustratori", "carte"]
    folder = os.path.join(data, "data", "raw", "bulbapedia")
    os.makedirs(folder, exist_ok=True)
    TITLES.update(set_card_titles(folder))
    tg = targets(json.load(open(real))["cards"])
    today = str(date.today())
    for kind in kinds:
        path = os.path.join(folder, f"{kind}.json.gz")
        if kind == "pokemon" and os.path.exists(os.path.join(folder, "carte.json.gz")):   # every species named on a card page
            for p in json.load(gzip.open(os.path.join(folder, "carte.json.gz"), "rt", encoding="utf-8")).values():
                for sp in re.findall(r"^\|species=([^\n|]+)", p["text"], re.M):
                    sp = sp.strip()
                    if sp and not sp.startswith("{"):
                        tg["pokemon"].setdefault(sp, [f"{sp} (Pokémon)"])
        have = json.load(gzip.open(path, "rt", encoding="utf-8")) if os.path.exists(path) else {}
        todo = [(k, t) for k, ts in tg[kind].items() if k not in have for t in ts]
        print(f"{kind}: {len(tg[kind])} soggetti, {len(have)} già letti, {len(todo)} titoli da provare", flush=True)
        step = {"pokemon": 5, "carte": 20}.get(kind, 50)          # species pages are long: smaller batches
        for i in range(0, len(todo), step):
            chunk = todo[i:i + step]
            try:
                got = fetch([t for _, t in chunk])
            except Exception as e:
                print(f"  errore: {str(e)[:80]}", flush=True)
                continue
            for k, t in chunk:
                if k not in have and t in got:
                    title, rev, text = got[t]
                    have[k] = dict(title=title, revid=rev, fetched=today, text=text)
            time.sleep(1)
            if (i // step) % 10 == 9:
                json.dump(have, gzip.open(path, "wt", encoding="utf-8"), ensure_ascii=False)
                print(f"  {kind}: {len(have)} pagine", flush=True)
        json.dump(have, gzip.open(path, "wt", encoding="utf-8"), ensure_ascii=False)
        miss = [k for k in tg[kind] if k not in have]
        json.dump(sorted(miss), open(os.path.join(folder, f"{kind}_mancanti.json"), "w"), ensure_ascii=False, indent=0)
        print(f"{kind}: {len(have)} pagine lette, {len(miss)} senza pagina", flush=True)


if __name__ == "__main__":
    main()
