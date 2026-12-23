"""Candidate cards for the catalogue (D118): the most valuable English cards we do not follow yet, checked with the
same admission rule as the visitors' requests (D97), proposed to the owner, added only after his ok.

Usage: PYTHONPATH=. python scripts/candidates.py <out dir> [--top 400] [--checks 25]

1. The market-cap ranking of tcgcharts (English, base printing; 1st edition and shadowless are variants of a
   catalogue card, so they are not candidates of their own).
2. Each card is mapped to its TCGdex id by set name and number and kept in one queue
   (prototype/data/candidates_queue.json, D122) with its state: ready, waiting (and why), added.
3. Up to --checks checks per run: half for the waiting cards checked more than RECHECK_DAYS ago, the rest for new
   cards from the ranking. Check = card_requests.check (recognised eBay sales in 90 days, grades with sales, share
   of titles recognised) plus an era known to the engine.
Writes <out>/issue.md: the queue for the owner, one checkbox per ready card (and one for all of them). The workflow
"Candidate" keeps it in a single open issue; "Approva candidate" adds the ticked cards with the engine gate
(scripts/add_batch.py) and the site rebuilds itself.
"""
import json
import os
import re
import sys
import urllib.parse
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card_requests as cr  # noqa: E402

from slabwise.sources.csv_sales import era_of  # noqa: E402
from slabwise.print_match import same_print  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(ROOT, "prototype", "data")
from slabwise.hires import load_hires  # noqa: E402
HIRES = load_hires(DATA)
out_dir = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else os.path.join(ROOT, "candidates_out")  # D299: also imported
TOP = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 400
# D365: the perimeter counts the first PERIM positions that can enter; a position the rules keep out (too few sales,
# rejected, no possible id) is written down with its reason and the next position takes its place
PERIM = int(sys.argv[sys.argv.index("--perimeter") + 1]) if "--perimeter" in sys.argv else TOP
NO_ID = {}                                          # position -> why it has no id (filled while the queue is built)
CHECKS = int(sys.argv[sys.argv.index("--checks") + 1]) if "--checks" in sys.argv else 40
FILL = int(sys.argv[sys.argv.index("--fill") + 1]) if "--fill" in sys.argv else 0      # D139, off since D154: no filling of eras
FILL_TOP, FILL_TARGET = 3000, 12                 # D139: ranking read for the thin eras; cards wanted per era
today = datetime.now(timezone.utc).strftime("%Y-%m-%d")


def norm(s):
    s = (s or "").lower().replace("&", "and")
    s = re.sub(r"\b(pokemon|pokémon|tcg|the|set)\b", " ", s)
    return re.sub(r"[^a-z0-9]", "", s)


ALIASES = {norm("Scarlet & Violet Black Star Promos"): "svp", norm("Sword & Shield Black Star Promos"): "swshp",
           norm("Sun & Moon Black Star Promos"): "smp", norm("XY Black Star Promos"): "xyp",
           norm("Wizards Black Star Promos"): "basep", norm("Base"): "base1",
           # D150: tcgcharts writes the HGSS sets with an "HS—" prefix
           norm("HS—Unleashed"): "hgss2", norm("HS—Undaunted"): "hgss3", norm("HS—Triumphant"): "hgss4",
           norm("HeartGold & SoulSilver"): "hgss1", norm("HGSS Black Star Promos"): "hgssp",
           norm("Mega Evolution Black Star Promos"): "mep",     # D320: these promos never entered the queue
           # D366: sets tcgcharts names differently from TCGdex
           norm("Celebrations: Classic Collection"): "cel25cc", norm("30th Celebration: Classic Collection"): "30th-c",
           norm("Pokémon Futsal Collection"): "fut2020", norm("Miscellaneous"): "miscp"}
BY_NAME = {"cel25cc", "30th-c"}     # D366: tcgcharts keeps the reprint's original number (Umbreon ☆ #17), TCGdex its own (CC015)
sets = {norm(s["name"]): s["id"] for s in cr.get(f"{cr.TCGDEX}/en/sets")}
sets.update(ALIASES)
set_cards = {}


def tcgdex_id(card):
    sid = sets.get(norm(card["set"]["name"]))
    if not sid:
        return None
    if sid not in set_cards:
        try:
            set_cards[sid] = cr.get(f"{cr.TCGDEX}/en/sets/{urllib.parse.quote(sid)}").get("cards", [])
        except Exception:
            set_cards[sid] = []
    num = cr.num_key(card.get("cardNumber"))
    if sid == "30th-c" and str(card.get("id")) == "230470":
        return "30th-c-004"
    hits = [c["id"] for c in set_cards[sid] if cr.num_key(c.get("localId")) == num]
    if not hits and (sid in BY_NAME or (not num and len(set_cards[sid]) == 1)):     # D366: same name, only one in the set
        nm = re.sub(r"[^a-z0-9]", "", re.sub(r"\s*#\S+$", "", card.get("name") or "").lower())
        hits = [c["id"] for c in set_cards[sid] if re.sub(r"[^a-z0-9]", "", (c.get("name") or "").lower()) == nm]
    return hits[0] if len(hits) == 1 else None


def tc_item(c):
    """D366: the tcgcharts card of a ranking position, for the sales check (a base card only: a variant's base has
    another id)."""
    try:
        if c.get("via_variant") or c.get("variantType") or int(c["id"]) <= 0:
            return None
        return dict(id=int(c["id"]), cardType="base", url=f"/pokemon/{(c.get('set') or {}).get('slug')}/{c.get('slug')}",
                    set=(c.get("set") or {}).get("name"), cardNumber=c.get("cardNumber"),
                    img=c.get("imageUrlHires") or c.get("imageUrl"))
    except (KeyError, TypeError, ValueError):
        return None


RANK_JA = []                                          # D231: Japanese cards met in the ranking, in market-cap order
RANK_ALL = []                                         # D336: every position read, for the perimeter coverage
RANK_ZH = []                                          # D336: Chinese (simplified) cards met in the ranking; their catalogue is still to be built
JA_PROMO_CODE = {"XY": "xy-p", "Sun & Moon": "sm-p", "Sword & Shield": "s-p", "Scarlet & Violet": "sv-p", "Mega Evolution": "m-p",
                 "Black & White": "bw-p", "Diamond & Pearl": "dp-p", "LEGEND": "l-p"}   # D361: LEGEND Promos (L-P; tcgcharts series "LEGEND")
JA_OLD_SERIES = {"Original", "Neo", "Gym", "E-Card", "VS", "PCG", "Vending", "Other", "Web"}   # D361: Pokémon Web (2000-01)   # vintage: our ids from the set's name (D158)


def ja_only_key(c):
    """D231: our id for a Japanese card with no English twin: the promo series code ("ja:xy-p-207"), or for the older
    series the set's tcgcharts name without "-japanese" ("ja:awakening-legends-129"), like the vintage twins (D158).
    D269: modern expansions with no English twin (Expansion Pack 20th Anniversary, the CP sets...) get the set's tcgcharts
    name too ("ja:expansion-pack-20th-anniversary-11"); before they got no id and never entered the queue."""
    st, no = c.get("set") or {}, str(c.get("cardNumber") or "").strip()
    if not no:
        return ja_named_key(c)
    if (st.get("name") or "").endswith("Promos") and st.get("series") in JA_PROMO_CODE:
        return f"ja:{JA_PROMO_CODE[st['series']]}-{no.zfill(3) if no.isdigit() else no.lower()}"
    slug = (st.get("slug") or "").replace("-japanese", "")
    if not slug:
        return None
    from slabwise.series import JA_SET_ERAS
    if st.get("series") and st.get("series") not in JA_OLD_SERIES and slug not in JA_SET_ERAS:   # D269: a modern expansion
        from slabwise.series import TC_SERIES_ERA       # D367: a set whose era we already have, or with no series (Southern
        era = TC_SERIES_ERA.get(st.get("series"))       # Islands, the gyms: vintage), needs no series' era
        if not era:
            return None
        path = os.path.join(ROOT, "slabwise", "ja_set_eras.json")
        eras = cr_load(path, {})
        if eras.get(slug) != era:
            eras[slug] = era
            json.dump(eras, open(path, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    return f"ja:{slug}-{no.lower()}"


def ja_named_key(c):
    """D367: a Japanese promo printed without a number gets an id from its tcgcharts name ("ja:xy-promos-pikachu-art-
    academy-y-fujishima") when the name tells it apart: a qualifier in brackets (Art Academy, Battle Festa) or more than one
    word (Shining Mew, Dark Venusaur). A bare Pokémon name (the many unnumbered Pikachu, Mew, Lugia) gets none: sellers'
    titles could not tell those promos apart, and they stay out of the perimeter with the reason (D365)."""
    st, name = c.get("set") or {}, (c.get("name") or "").strip()
    base = re.sub(r"\s*\(.*\)\s*$", "", name)
    qual = re.search(r"\(([^),]+)", name)
    if not (qual or len(base.split()) > 1) or re.search(r"\b(?:1st|2nd) print", name, re.I):   # the two J.League prints: one name
        return None
    slug = JA_PROMO_CODE.get(st.get("series")) if (st.get("name") or "").endswith("Promos") else None   # "ja:xy-p-…", as the numbered
    slug = slug or (st.get("slug") or "").replace("-japanese", "")                                   # ones; else the set's name
    return f"ja:{slug}-{c['slug']}" if slug and c.get("slug") else None


def ja_named_entry(c):
    """D367: title matcher entry of a promo without a number: its Pokémon, and the qualifier's words as the set
    ("art academy", "battle festa"); with no qualifier, the card's name is enough (Shining Mew) and the set is "promo"."""
    name = (c.get("name") or "").strip()
    base = re.sub(r"\s*\(.*\)\s*$", "", name)
    qual = re.search(r"\(([^),]+)", name)
    words = [w for w in re.findall(r"[a-z0-9]+", (qual.group(1) if qual else "").lower().replace("pokémon", "pokemon")) if w != "pokemon"]
    setre = r"\b" + r"\W*".join(map(re.escape, words)) + r"\b" if words else r"promo|\bpromo|unnumbered|no\W*number"
    return [cr.name_re(base), -1, -1, setre]


def ranking(top=None):
    """English cards among the first `top` positions of the full ranking (D336: positions of all languages, not the
    first `top` English cards); the Japanese and Chinese ones of the same positions go to RANK_JA and RANK_ZH."""
    top = top or TOP
    out, page, pos = [], 1, 0
    while pos < top:
        d = cr.get(f"{cr.TCG}/api/pokemon/cards?" + urllib.parse.urlencode(
            {"sort": "market_cap", "order": "desc", "limit": 100, "page": page}))
        for c in d["cards"]:
            pos += 1
            if pos > top:
                break
            c["pos"] = pos
            RANK_ALL.append(c)
            lang = (c.get("languageCode") or "").upper()
            if lang in ("JA", "ZH-CN") and not c.get("variantType"):   # D231: the Japanese cards of the same positions; D336: the Chinese
                lst = RANK_JA if lang == "JA" else RANK_ZH
                if c["id"] not in {x["id"] for x in lst}:
                    lst.append(c)
            elif lang == "JA" and c.get("variantType") in ("1st Edition", "No Rarity Symbol", "Master Ball Reverse Holo"):
                # 4 Dec 2026 (D337, perimeter): a Japanese printing ranks but its base card does not; the base enters the
                # queue like the English ones (via_variant), then scripts/tc_variants.py maps the printing on the base
                if ("v", c["id"]) not in {("v", x.get("via_id")) for x in RANK_JA}:
                    RANK_JA.append(dict(c, variantType=None, via_variant=c["variantType"], via_id=c["id"]))
            if c.get("languageCode") != "EN":
                continue
            if not c.get("variantType"):
                out.append(c)
            elif c["variantType"] in ("1st Edition", "Shadowless", "Reverse Foil"):    # D320, D337: a printing ranks, its base card enters the queue
                out.append(dict(c, variantType=None, via_variant=c["variantType"]))
        if not d["pagination"].get("hasNextPage"):
            break
        page += 1
    return out[:top]


JA_SCANS = 80                                         # D134, D272: catalogue cards searched for Japanese counterparts per run


def strip_no(name):
    return re.sub(r"\s*#\S+$", "", name or "").strip()


def ja_counterparts(c, tc_map, fallback=False):
    """Japanese printings of catalogue card c (D134). Candidates: the cards tcgcharts relates to it and its search
    "<name> japanese"; kept when the name and the illustrator are the same and TCGdex (ja) has exactly one card with
    that number and illustrator (its id, image and set). Returns queue rows, not yet checked; and how many were found
    without a TCGdex card."""
    cands = {}
    if c["id"] in tc_map:
        det = cr.get(cr.TCG + tc_map[c["id"]]["url"].replace("/pokemon/", "/api/pokemon/card-detail/", 1))
        for r in (det.get("relatedCards") or {}).get("relatedCards") or []:
            if (r.get("setSlug") or "").endswith("-japanese") and r.get("slug"):
                cands[f"/pokemon/{r['setSlug']}/{r['slug']}"] = r.get("name")
    for line in cr.get(f"{cr.TCG}/api/search?" + urllib.parse.urlencode({"q": f"{c['n']} japanese"}), raw=True).splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        for it in d.get("items", []) if d.get("phase") == "cards" else []:
            if it.get("type") == "card" and it.get("cardType") == "base" and not it.get("variantType") and (it.get("languageCode") or "").upper() == "JA":
                cands[it["url"]] = strip_no(it.get("name"))
    out, no_tcgdex, en_card = [], 0, None
    for url, name in cands.items():
        if norm(name) != norm(c["n"]):
            continue
        cd = cr.get(cr.TCG + url.replace("/pokemon/", "/api/pokemon/card-detail/", 1)).get("card", {})
        if cd.get("variantType") or not cd.get("id"):
            continue
        art, ill = norm(cd.get("artist")), norm(c.get("ill"))
        if art and ill and art != ill:
            continue
        no = cr.num_key(cd.get("cardNumber")) or "0"
        if art and ill:
            hits = cr.get(f"{cr.TCGDEX}/ja/cards?" + urllib.parse.urlencode({"localId": no, "illustrator": c["ill"]}))
            hits = [h for h in hits if cr.num_key(h.get("localId")) == no] if isinstance(hits, list) else []
        else:            # 22 Nov 2026: tcgcharts often has no illustrator for a Japanese card (279 English cards found
            hits = []    # nothing): without it only the image decides, on the tcgcharts fallback below (same illustration)
        if en_card is None:                                       # D152: same Pokémon and same illustration
            try:
                en_card = cr.get(f"{cr.TCGDEX}/en/cards/{urllib.parse.quote(c['id'])}")
            except Exception:
                en_card = {}
        en_img = HIRES.get(c["id"]) or (en_card.get("image") and en_card["image"] + "/high.webp")
        if len(hits) != 1:                                        # not on TCGdex, or ambiguous: no TCGdex id
            if not fallback:
                no_tcgdex += 1
                continue
            # D299: the twin from tcgcharts alone: our id from its set ("ja:<set>-<number>", as D158/D231), its era
            # the English card's when the set has none yet, the illustration compared on the tcgcharts image (D298)
            slug = (cd.get("setSlug") or "").replace("-japanese", "")
            no_ = str(cd.get("cardNumber") or "").strip()
            if not slug or not no_:
                no_tcgdex += 1
                continue
            from slabwise.series import JA_SET_ERAS, series_of
            if slug not in JA_SET_ERAS:
                path = os.path.join(ROOT, "slabwise", "ja_set_eras.json")
                eras = cr_load(path, {})
                eras[slug] = series_of(c["id"])
                JA_SET_ERAS[slug] = eras[slug]
                json.dump(eras, open(path, "w"), indent=1, ensure_ascii=False, sort_keys=True)
            same, why = same_print({}, en_card, cd.get("imageUrlHires") or cd.get("imageLarge"), en_img)
            import time as _t
            _t.sleep(cr.PAUSE_S)                                  # the image came from tcgcharts too: same pace
            if same is not True:                                  # 14 Nov: without TCGdex only the same illustration counts
                no_tcgdex += 1                                    # (the same artist drew the same Pokémon many times)
                continue
            set_en = re.sub(r"\s*japanese\s*$", "", cd.get("setName") or "", flags=re.I)
            out.append(dict(id=f"ja:{slug}-{no_.lower()}", lang="ja", tcgdex=None, en=c["id"], en_same=same, en_check=why,
                            name=f"{c['n']} (giapponese)", ja_name=cd.get("nativeName"), set=set_en, no=no_, rank=None,
                            pop10=cd.get("psa10Count"), pop9=cd.get("psa9Count"), tc_id=cd["id"], tc_type="base", tc_url=url,
                            tc_set=cd.get("setName"), set_en=set_en, img_url=cd.get("imageUrlHires") or cd.get("imageLarge"),
                            entry=cr.ja_entry(c["n"], cd.get("nativeName"), no_, cd.get("totalCards"), set_en)))
            continue
        tid = hits[0]["id"]
        jc = cr.get(f"{cr.TCGDEX}/ja/cards/{urllib.parse.quote(tid)}")
        same, why = same_print(jc, en_card, jc.get("image") and jc["image"] + "/high.webp", en_img)
        if same is False and why in ("Pokémon diverso", "tipo di carta diverso"):
            continue                                              # TCGdex gave another card for that number
        tot = ((jc.get("set") or {}).get("cardCount") or {}).get("official")
        set_en = re.sub(r"\s*japanese\s*$", "", cd.get("setName") or "", flags=re.I)
        out.append(dict(id="ja:" + tid.lower(), lang="ja", tcgdex=tid, en=c["id"], en_same=same, en_check=why, name=f"{c['n']} (giapponese)", ja_name=jc.get("name"),
                        set=set_en, no=cd.get("cardNumber"), rank=None, pop10=cd.get("psa10Count"), pop9=cd.get("psa9Count"),
                        tc_id=cd["id"], tc_type="base", tc_url=url, tc_set=cd.get("setName"), set_en=set_en,
                        entry=cr.ja_entry(c["n"], jc.get("name"), cd.get("cardNumber"), tot, set_en)))
    return out, no_tcgdex


WAIT_SHOWN = 150          # cards waiting listed in the issue (the queue file has them all)
RADAR_TOP = int(sys.argv[sys.argv.index("--radar-top") + 1]) if "--radar-top" in sys.argv else 10000   # D387
RADAR_NEW = int(sys.argv[sys.argv.index("--radar-new") + 1]) if "--radar-new" in sys.argv else 40
RADAR_MIN30, RADAR_CHECKS = 5, 20                      # D387: sales in 30 days to enter the queue; English radar checks a run
RECHECK_DAYS = 7                                      # D122: a card waiting for sales is checked again after a week


def main():
    os.makedirs(out_dir, exist_ok=True)
    have = {c["id"] for c in json.load(open(os.path.join(DATA, "cards.json")))}
    n_cat = len(have) + len(cr_load(os.path.join(DATA, "cards_ja.json"), []))
    status = cr_load(os.path.join(DATA, "requests_status.json"), {})
    q_p = os.path.join(DATA, "candidates_queue.json")             # D122: one queue, kept between runs
    queue = cr_load(q_p, {})
    era_map = cr_load(os.path.join(ROOT, "data", "raw", "era_map.json"), {})
    have_ja = {c["id"] for c in cr_load(os.path.join(DATA, "cards_ja.json"), []) if not c.get("pending")}   # 23 Nov: a pending page (D158) has no price yet: not "aggiunta"
    for cid, r in queue.items():                                  # what happened since the last run
        st = status.get(cid if cid.startswith("ja:") else f"en:{cid}", {})    # 16 Nov: Japanese ids were looked up as en:ja:...
        if cid in have or cid in have_ja:
            r.update(status="aggiunta", added=r.get("added") or st.get("added") or today)
        elif st.get("status") == "pronta_radar" and r.get("radar"):   # D387: measured with the Japanese ones, waits for §82
            r.update(status="pronta_radar", detail=st.get("detail", ""), checked=st.get("checked", today), n=st.get("n"), recognised=st.get("recognised"))
        elif st.get("status") == "attesa_motore":
            r.update(status="attesa_motore", detail="i controlli del motore non tornano ancora: si riprova ogni settimana (D157)")
        elif r.get("status") == "pronta" and st.get("status") in ("attesa_vendite", "attesa_coerenza") \
                and st.get("checked", "") >= r.get("checked", ""):    # 16 Nov: the check at approval is newer, the queue follows it
            r.update(status=st["status"], detail=st.get("detail", ""), checked=st["checked"])
    checks = 0

    def check(cid, row):
        nonlocal checks
        checks += 1
        try:
            era_of(cid, era_map)
        except KeyError:
            return dict(row, status="attesa_era", detail="epoca non coperta dal motore", checked=today)
        if row.get("lang") in ("ja", "zh"):                 # D338: a Chinese printing is checked like a Japanese one
            st = cr.check_ja(cid, {"id": row["tc_id"], "cardType": row["tc_type"], "set": row.get("tc_set"), "url": row["tc_url"]}, row["entry"],
                             radar=bool(row.get("radar")))   # D387
            return dict(row, **{k: v for k, v in st.items() if k in ("status", "detail", "recognised", "share", "n")}, checked=today)
        it = dict(id=row["tc_id"], cardType="base", url=row.get("tc_url"), set=row.get("tc_set"), cardNumber=row.get("tc_no"), img=row.get("tc_img")) \
            if row.get("tc_id") and row.get("tc_url") and (row.get("tc_type") or "base") == "base" else None
        st = cr.check({"lang": "en", "id": cid, "rank": row.get("rank"), "radar": row.get("radar")}, have, it)   # D366, D387
        return dict(row, **{k: v for k, v in st.items() if k in ("status", "detail", "recognised", "share", "n")}, checked=today)

    for cid, r in sorted(queue.items(), key=lambda kv: kv[1].get("rank") or 9999):     # the waiting ones, once a week
        hist_now = r["status"] == "attesa_vendite" and cid in cr._hist() and r.get("checked_hist") != today   # D345: the year downloaded from the owner's tab
        if checks >= CHECKS // 2 and not hist_now:
            continue
        # 10 Dec 2026 (D376): "in_valutazione" too: rows found by the twin search (gemella) were never measured, and ten of
        # them sit in the perimeter (e.g. Mega Kangaskhan ex, Darkrai-GX of the Shiny Vault)
        if hist_now or r["status"] in ("attesa_vendite", "attesa_coerenza", "non_trovata", "attesa_era", "in_valutazione") and \
                (date.fromisoformat(today) - date.fromisoformat(r.get("checked") or "2000-01-01")).days >= RECHECK_DAYS:
            try:
                queue[cid] = dict(check(cid, r), **({"checked_hist": today} if hist_now else {}))
                if hist_now:
                    checks -= 1                                 # no request to tcgcharts: outside the budget of the run
                print(f"  di nuovo #{r['rank']} {cid}: {queue[cid]['status']} {queue[cid].get('detail', '')}", flush=True)
            except Exception as e:
                print(f"  {cid}: errore {str(e)[:80]}")
    unmapped = 0
    for c in ranking():                                           # new cards, highest market cap first
        rank = c["pos"]
        if checks >= CHECKS:
            break
        cid = tcgdex_id(c)
        if not cid:
            unmapped += 1
            continue
        it = tc_item(c)
        if cid in have or cid in queue:
            if cid in queue and not c.get("via_variant"):
                queue[cid]["rank"] = rank
                if it and not queue[cid].get("tc_img"):
                    queue[cid].update(tc_id=it["id"], tc_type="base", tc_url=it["url"], tc_set=it["set"], tc_no=it["cardNumber"], tc_img=it["img"])
                if it and queue[cid]["status"] == "non_trovata":   # D366: the search missed it, the ranking has its id
                    try:
                        queue[cid] = check(cid, queue[cid])
                        print(f"  #{rank} {cid} con l'id della classifica: {queue[cid]['status']} {queue[cid].get('detail', '')}", flush=True)
                    except Exception as e:
                        print(f"  {cid}: errore {str(e)[:80]}")
            continue
        row = dict(id=cid, name=c["name"], set=c["set"]["name"], no=c.get("cardNumber"), rank=rank,
                   pop10=c.get("psaGrade10"), pop9=c.get("psaGrade9"), **(dict(tc_id=it["id"], tc_type="base", tc_url=it["url"], tc_set=it["set"], tc_no=it["cardNumber"], tc_img=it["img"]) if it else {}))
        if status.get(f"en:{cid}", {}).get("status") == "attesa_motore":      # already stopped by the engine gate
            queue[cid] = dict(row, status="attesa_motore", checked=today,
                              detail="i controlli del motore non tornano ancora: si riprova ogni settimana (D157)")
            continue
        try:
            queue[cid] = check(cid, row)
        except Exception as e:
            print(f"  {cid}: errore {str(e)[:80]}")
            continue
        print(f"  #{rank} {cid} {c['name']}: {queue[cid]['status']} {queue[cid].get('detail', '')}", flush=True)
    # D231: Japanese cards of the ranking with no English twin enter the queue as cards of their own (D28); their
    # sales check and the engine gate run in the Japanese prices workflow, all in one batch
    known_tc = {str(r.get("tc_id")) for r in queue.values() if r.get("tc_id")}
    known_tc |= {str(v.get("tc_id")) for v in cr_load(os.path.join(ROOT, "data", "raw", "tcgcharts", "cards.json"), {}).values()}
    have_all_ja = {c["id"] for c in cr_load(os.path.join(DATA, "cards_ja.json"), [])}
    n_ja, n_base, no_key = 0, 0, []
    for c in RANK_JA:
        if c.get("via_variant"):                          # the base card's own page and id, from the variant's address
            st_, sl, vs = c.get("set") or {}, c.get("slug") or "", c.get("variantSlug") or ""
            if not (st_.get("slug") and sl) or n_base >= 25:
                continue
            base_url = f"/pokemon/{st_['slug']}/{sl.replace('-' + vs, '') if vs else sl}"
            try:
                n_base += 1
                cd = cr.get(cr.TCG + base_url.replace("/pokemon/", "/api/pokemon/card-detail/", 1)).get("card", {})
            except Exception as e:
                print(f"  base della variante {c['name']} ({st_.get('name')}): errore {str(e)[:60]}", flush=True)
                continue
            if cd.get("variantType") or not cd.get("id"):
                continue
            c = dict(c, id=cd["id"], cardNumber=cd.get("cardNumber") or c.get("cardNumber"), slug=base_url.rsplit("/", 1)[1])
        key = ja_only_key(c)
        if not key and c.get("pos"):
            NO_ID[c["pos"]] = "nessun id possibile (promo senza numero con un nome che i titoli non distinguono, D367)"
        if not key and (c.get("pos") or 1e9) <= TOP:
            no_key.append((c.get("pos"), c.get("name"), (c.get("set") or {}).get("name"), (c.get("set") or {}).get("series"), c.get("cardNumber")))
        if not key or str(c["id"]) in known_tc or key in queue or key in have_all_ja:
            continue
        set_name = c["set"].get("name")
        queue[key] = dict(id=key, lang="ja", en=None, name=f"{c['name']} (giapponese)", ja_name=None, set=set_name, no=c.get("cardNumber"),
                          rank=c.get("marketCapRank"), pop10=c.get("psaGrade10"), pop9=c.get("psaGrade9"), tc_id=c["id"], tc_type="base",
                          tc_url=f"/pokemon/{c['set'].get('slug')}/{c.get('slug')}", tc_set=set_name, set_en=set_name, ja_only=True,
                          tcgdex=(key[3:7].upper() + key[7:] if key.startswith(("ja:sv-p-", "ja:m-p-")) else None),   # TCGdex has these two
                          entry=(cr.ja_entry(c["name"], None, c.get("cardNumber"), None, set_name) if c.get("cardNumber") else ja_named_entry(c)),
                          status="in_valutazione", detail="solo giapponese, dalla classifica (D231): si controllano le vendite", checked=today)
        n_ja += 1
    print(f"giapponesi senza gemella inglese messe in coda: {n_ja}", flush=True)
    if no_key:                                             # 4 Dec 2026: perimeter cards that get no id, to be looked at
        print(f"giapponesi del perimetro senza id ({len(no_key)}):", no_key[:40], flush=True)
    n_zh = 0                                               # D338: the Chinese cards of the perimeter, as the Japanese-only ones
    zh_cat = {c["id"]: c for c in cr_load(os.path.join(DATA, "cards_zh.json"), [])}
    for c in RANK_ZH:
        key = zh_key(c)
        if str(c["id"]) in known_tc or key in queue or key in have_all_ja:
            continue
        set_name, z = c["set"].get("name"), zh_cat.get(key, {})
        queue[key] = dict(id=key, lang="zh", en=z.get("en"), en_ext=z.get("en_ext"), en_check=z.get("en_check"), name=f"{c['name']} (cinese)",
                          ja_name=None, set=set_name, no=c.get("cardNumber"), rank=c.get("pos") or c.get("marketCapRank"), tc_id=c["id"], tc_type="base",
                          tc_url=f"/pokemon/{c['set'].get('slug')}/{c.get('slug')}", tc_set=set_name, set_en=set_name, tcgdex=None,
                          img_url=c.get("imageUrlHires") or c.get("imageUrl"), entry=cr.ja_entry(c["name"], None, c.get("cardNumber"), None, set_name),
                          status="in_valutazione", detail="carta cinese delle prime 2.000 (D336): si controllano le vendite", checked=today)
        n_zh += 1
    print(f"cinesi messe in coda: {n_zh}", flush=True)
    # D387: the radar. The ranking beyond TOP (to RADAR_TOP) gives each card's sales of the last 30 days; the base cards
    # in English, Japanese and Chinese that sell (RADAR_MIN30) and that are neither in the catalogue nor in the queue
    # enter the queue, highest market cap first, at most RADAR_NEW a run, marked "radar": measured with the D382
    # threshold and held as "pronta_radar" until §82 passes
    if RADAR_NEW:
        found, pos, page = [], 0, TOP // 100 + 1
        pos = (page - 1) * 100
        while pos < RADAR_TOP:
            try:
                d = cr.get(f"{cr.TCG}/api/pokemon/cards?" + urllib.parse.urlencode(
                    {"sort": "market_cap", "order": "desc", "limit": 100, "page": page}))
            except Exception as e:
                print(f"  radar: pagina {page} non letta ({str(e)[:60]})", flush=True)
                break
            for c in d["cards"]:
                pos += 1
                if pos <= TOP or c.get("variantType") or (c.get("sales30d") or 0) < RADAR_MIN30:
                    continue
                lang = (c.get("languageCode") or "").upper()
                if lang not in ("EN", "JA", "ZH-CN") or str(c["id"]) in known_tc:
                    continue
                c["pos"] = pos
                found.append(c)
            if not d["pagination"].get("hasNextPage"):
                break
            page += 1
        n_rad, n_rad_checks = 0, 0
        for c in sorted(found, key=lambda c: -(c.get("marketCap") or 0)):
            if n_rad >= RADAR_NEW:
                break
            lang = c["languageCode"].upper()
            set_name = c["set"].get("name")
            base = dict(rank=c["pos"], pop10=c.get("psaGrade10"), pop9=c.get("psaGrade9"), tc_id=c["id"], tc_type="base",
                        tc_url=f"/pokemon/{c['set'].get('slug')}/{c.get('slug')}", tc_set=set_name, radar=True, radar_s30=c.get("sales30d"))
            if lang == "EN":
                try:
                    key = tcgdex_id(c)
                except Exception:
                    key = None
                if not key or key in have or key in queue:
                    continue
                it = tc_item(c)
                row = dict(id=key, name=c["name"], set=set_name, no=c.get("cardNumber"), **base,
                           **(dict(tc_no=it["cardNumber"], tc_img=it["img"]) if it else {}))
                if n_rad_checks < RADAR_CHECKS:
                    try:
                        row = check(key, row)
                        n_rad_checks += 1
                    except Exception as e:
                        row = dict(row, status="in_valutazione", detail=f"radar (D387): controllo non riuscito, {str(e)[:50]}", checked=today)
                else:
                    row = dict(row, status="in_valutazione", detail="trovata dal radar (D387): si controllano le vendite", checked="2000-01-01")
            else:
                key = ja_only_key(c) if lang == "JA" else zh_key(c)
                if not key or key in queue or key in have_all_ja:
                    continue
                row = dict(id=key, lang="ja" if lang == "JA" else "zh", en=None, name=f"{c['name']} ({'giapponese' if lang == 'JA' else 'cinese'})",
                           ja_name=None, set=set_name, no=c.get("cardNumber"), set_en=set_name, ja_only=lang == "JA", tcgdex=None,
                           img_url=c.get("imageUrlHires") or c.get("imageUrl"),
                           entry=(cr.ja_entry(c["name"], None, c.get("cardNumber"), None, set_name) if c.get("cardNumber") else ja_named_entry(c)),
                           **base, status="in_valutazione", detail="trovata dal radar (D387): si controllano le vendite", checked=today)
            queue[key] = row
            n_rad += 1
            print(f"  radar #{c['pos']} {key} {c['name']} ({set_name}, {c.get('sales30d')} vendite in 30 giorni): {row['status']} {row.get('detail', '')}", flush=True)
        print(f"radar (D387): {len(found)} carte oltre la posizione {TOP} con almeno {RADAR_MIN30} vendite in 30 giorni; {n_rad} nuove in coda", flush=True)
    # D139: eras whose indices have too few cards get extra checks, deeper in the ranking, before anything else waits
    from slabwise.series import series_of
    cnt = {}
    for cid in have:
        cnt[series_of(cid)] = cnt.get(series_of(cid), 0) + 1
    for r in queue.values():
        if r["status"] == "pronta" and r.get("lang") != "ja" and r["id"] not in have:
            cnt[series_of(r["id"])] = cnt.get(series_of(r["id"]), 0) + 1
    need = {s_: FILL_TARGET - n for s_, n in cnt.items() if n < FILL_TARGET}
    need = {k: v for k, v in need.items() if v > 0 and k != "Altro"}
    print("ere da completare:", need, flush=True)
    fill_checks = 0
    if need and FILL:
        for c in ranking(FILL_TOP):
            rank = c["pos"]
            if fill_checks >= FILL or not need:
                break
            if rank <= TOP:
                continue
            cid = tcgdex_id(c)
            if not cid or cid in have or cid in queue or series_of(cid) not in need:
                continue
            row = dict(id=cid, name=c["name"], set=c["set"]["name"], no=c.get("cardNumber"), rank=rank,
                       pop10=c.get("psaGrade10"), pop9=c.get("psaGrade9"), fill=series_of(cid))
            try:
                queue[cid] = check(cid, row)
            except Exception as e:
                print(f"  {cid}: errore {str(e)[:80]}")
                continue
            fill_checks += 1
            if queue[cid]["status"] == "pronta":
                need[series_of(cid)] -= 1
                need = {k: v for k, v in need.items() if v > 0}
            print(f"  completare {series_of(cid)}: #{rank} {cid} {c['name']}: {queue[cid]['status']} {queue[cid].get('detail', '')}", flush=True)
    have_ja = {c["id"] for c in cr_load(os.path.join(DATA, "cards_ja.json"), []) if not c.get("pending")}
    for cid in [k for k, r in queue.items() if r.get("lang") in ("ja", "zh") and k in have_ja]:
        queue[cid].update(status="aggiunta", added=queue[cid].get("added") or today)
    scan_p = os.path.join(DATA, "ja_scan.json")                  # D134: catalogue cards already searched for Japanese printings
    scanned = cr_load(scan_p, {})
    ja_en = {c.get("en") for c in cr_load(os.path.join(DATA, "cards_ja.json"), [])}
    cat = sorted(json.load(open(os.path.join(DATA, "cards.json"))), key=lambda c: c["id"])
    todo = [c for c in cat if c["id"] not in scanned and c["id"] not in ja_en][:JA_SCANS]
    tc_map = cr_load(os.path.join(ROOT, "data", "raw", "tcgcharts", "cards.json"), {})
    for c in todo:
        try:
            rows, nt = ja_counterparts(c, tc_map)
        except Exception as e:
            print(f"  {c['id']} giapponese: errore {str(e)[:80]}")
            continue
        scanned[c["id"]] = today
        known_ja_tc = {str(v.get("tc_id")) for v in queue.values() if v.get("tc_id")}
        for row in rows:
            if row["id"] in queue or row["id"] in have_ja or str(row.get("tc_id")) in known_ja_tc:   # D307: one tcgcharts card, one id
                continue
            try:
                queue[row["id"]] = check(row["id"], row)
            except Exception as e:
                print(f"  {row['id']}: errore {str(e)[:80]}")
                continue
            print(f"  {row['id']} ({c['id']}): {queue[row['id']]['status']} {queue[row['id']].get('detail', '')}", flush=True)
        if not rows:
            print(f"  {c['id']}: nessuna stampa giapponese con lo stesso illustratore su TCGdex" + (f" ({nt} trovate solo su tcgcharts)" if nt else ""), flush=True)
    json.dump(scanned, open(scan_p, "w"), indent=1)
    json.dump(queue, open(q_p, "w"), ensure_ascii=False, indent=1)
    perimeter_report(os.path.join(DATA, "perimetro.json"))
    if RANK_ZH:                                           # D336: the Chinese cards met, for scripts/zh_catalogue.py
        json.dump(RANK_ZH, open(os.path.join(DATA, "zh_rank.json"), "w"), ensure_ascii=False)
    ready = sorted([r for r in queue.values() if r["status"] == "pronta" and r.get("lang") not in ("ja", "zh")], key=lambda r: r["rank"] or 9999)
    ready_ja = sorted([r for r in queue.values() if r["status"] == "pronta" and r.get("lang") in ("ja", "zh")], key=lambda r: -(r.get("recognised") or 0))
    wait = sorted([r for r in queue.values() if r["status"] not in ("pronta", "aggiunta")], key=lambda r: r.get("rank") or 9999)
    added = [r for r in queue.values() if r["status"] == "aggiunta"]
    from slabwise.ebay_budget import limit                         # D135: the budget limits deals, not cards
    n_en = len(have)
    md = [f"Coda aggiornata il {today}. Le carte inglesi di maggior valore che non seguiamo ancora, controllate con le regole "
          f"delle richieste (D97). **Spunta le carte da aggiungere** (o `TUTTE`): partono subito i controlli del motore e la "
          f"ricostruzione del sito, e l'esito arriva qui come commento. Le carte in attesa si ricontrollano da sole ogni "
          f"{RECHECK_DAYS} giorni e salgono tra le pronte quando hanno abbastanza vendite.", "",
          f"**Catalogo**: {n_cat} carte · aggiunte da questa coda: {len(added)} · offerte eBay controllate per {min(n_en, limit(today))} "
          f"carte (limite di chiamate eBay); le altre entrano lo stesso, con il prezzo ma senza offerte (D135).", "",
          f"### Pronte ({len(ready)})", ""]
    md += ["- [ ] `TUTTE` le pronte qui sotto"] if ready else []
    md += [f"- [ ] `{r['id']}` **{r['name']}** · {r['set']} #{r['no']} · {r['rank']}ª per capitalizzazione · "
           + (f"completa l'indice {r['fill']} · " if r.get("fill") else "")
           + f"{r.get('recognised', 0)} vendite PSA in 90 giorni ({round(r.get('share', 0) * 100)}% riconosciute) · pop 10/9: {r.get('pop10')}/{r.get('pop9')}"
           for r in ready] or ["Nessuna carta pronta in questo momento."]
    md += ["", f"### Versioni giapponesi pronte ({len(ready_ja)})", "",
           "Stampe giapponesi delle carte del catalogo (stesso nome e stesso illustratore), con le stesse regole di ammissione. "
           "Sono carte a sé, con un loro prezzo (D28)." if ready_ja else "Nessuna versione giapponese pronta in questo momento.", ""]
    md += [f"- [ ] `{r['id']}` **{r['name']}** · {r['set']} #{r['no']} · di [`{r['en']}`] · {r.get('recognised', 0)} vendite PSA in 90 giorni "
           f"({round(r.get('share', 0) * 100)}% riconosciute) · pop 10/9: {r.get('pop10')}/{r.get('pop9')}" for r in ready_ja]
    md += ["", f"<details><summary>In attesa ({len(wait)})</summary>", ""]
    md += [f"- `{r['id']}` {r['name']} · {r['set']}: {r.get('detail') or r['status']}"
           + (f" · prossimo controllo {(date.fromisoformat(r['checked']) + timedelta(days=RECHECK_DAYS)).isoformat()}"
              if r["status"] in ("attesa_vendite", "attesa_coerenza", "non_trovata") else "") for r in wait[:WAIT_SHOWN]]
    if len(wait) > WAIT_SHOWN:                                     # 13 Nov: GitHub refuses an issue body over 65,536 characters
        md.append(f"- … e altre {len(wait) - WAIT_SHOWN} (l'elenco completo è in `prototype/data/candidates_queue.json`)")
    md += ["", "</details>", "", f"Classifica letta: prime {TOP} posizioni (tutte le lingue, D336); cinesi incontrate: {len(RANK_ZH)}; {unmapped} non collegate a TCGdex. Controlli in questo giro: {checks}."]
    body = "\n".join(md) + "\n"
    if len(body) > 60000:                                          # never over GitHub's limit, whatever the queue holds
        body = body[:60000].rsplit("\n", 1)[0] + "\n\n_Elenco tagliato: troppo lungo per una issue._\n"
    open(os.path.join(out_dir, "issue.md"), "w").write(body)
    open(os.path.join(out_dir, "new_ready.txt"), "w").write(str(sum(1 for r in ready + ready_ja if r.get("checked") == today)))
    # §77c (D337): the variants of the ranking, in the shape scripts/tc_variants.py reads, so the Reverse Foil, No Rarity,
    # Master Ball and Japanese 1st Edition printings join the mapping as the 1st Edition and Shadowless ones did (D320)
    def _url(c):                                       # the card page: /pokemon/<set slug>/<card slug with the variant word>
        st_ = c.get("set") or {}
        ss = st_.get("slug") or st_.get("id") if isinstance(st_, dict) else None
        sl, vs = c.get("slug"), c.get("variantSlug")
        if not (ss and sl):
            return None
        if vs and vs not in sl:
            sl = re.sub(r"(-[^-]+)$", rf"-{vs}\1", sl)
        return f"/pokemon/{ss}/{sl}"
    var = [dict(r=c.get("pos"), v=c.get("variantType"), id=int(c["id"]) if str(c.get("id", "")).lstrip("-").isdigit() else c.get("id"),
                url=c.get("url") or _url(c), n=c.get("name"), sn=(c.get("set") or {}).get("name"),
                gs=c.get("gradedSupply") or c.get("graded_supply"), lang=c.get("languageCode"),
                img=c.get("imageUrlHires") or c.get("imageUrl"), no=c.get("cardNumber"))
           for c in RANK_ALL if c.get("variantType")]
    json.dump(var, open(os.path.join(out_dir, "ranking_variants.json"), "w"), ensure_ascii=False)
    if RANK_ALL and not any(v["url"] for v in var):
        print("§77c: le varianti della classifica non hanno l'indirizzo; campi:", sorted(RANK_ALL[0]), "set:", RANK_ALL[0].get("set"), flush=True)
    print("§77c: esempi di varianti", [(v["v"], v["url"], v["id"]) for v in var[:4]], flush=True)
    print(f"{len(ready)} pronte, {len(wait)} in attesa, {len(added)} aggiunte")


def zh_key(c):
    """D338: id of a Chinese card of the ranking, as scripts/zh_catalogue.py: zh:<set slug without -chinese>-<number>."""
    no = str(c.get("cardNumber") or "").split("/")[0].strip() or str(c["id"])
    return f"zh:{c['set']['slug'].removesuffix('-chinese')}-{no}"


def perimeter_report(path):
    """D336: market-cap coverage of the perimeter, the first positions of the ranking in English, Japanese and
    simplified Chinese (base cards, 1st Edition and Shadowless). A position is covered when its tcgcharts card is in
    data/raw/tcgcharts/cards.json (the catalogue's links). The live start of the indices waits for 100%.
    D365 (Oscar, 5 Dec: "facciamo entrare altre carte allora e quelle annotiamocele"): a position the rules keep out
    (fewer sales than D97 asks, rejected, no possible id) is listed in "fuori" with its reason and does not count; the
    perimeter is the first PERIM positions that remain. A card that later passes the rules comes back by itself."""
    if not RANK_ALL:
        return
    have = {str(abs(int(v["tc_id"]))) for v in cr_load(os.path.join(ROOT, "data", "raw", "tcgcharts", "cards.json"), {}).values()
            if v.get("tc_id") is not None}
    queue = cr_load(os.path.join(DATA, "candidates_queue.json"), {})
    live = cr_load(os.path.join(DATA, "requests_status.json"), {})
    by_tc = {}                       # the queue row of a position: by its tcgcharts id, else (English) by our TCGdex id
    for k, v in queue.items():
        if v.get("tc_id") and (v.get("tc_type") or "base") == "base":
            by_tc[str(abs(int(v["tc_id"])))] = k

    def row_of(c):
        k = by_tc.get(str(abs(int(c["id"]))))
        if not k and (c.get("languageCode") or "").upper() == "EN":
            try:
                k = tcgdex_id(c)
            except Exception:
                k = None
        v = queue.get(k) if k else None
        return ((live.get(k) or {}).get("status") or v.get("status"), v.get("detail") or "") if v else None
    RULE_OUT = {"attesa_vendite": "poche vendite PSA (D97)", "scartata": "scartata dai controlli"}
    vstat = cr_load(os.path.join(DATA, "variants_status.json"), {})    # D376: variants measured alone (tc_variants.py)
    by, missing, out, counted = {}, [], [], 0
    for c in RANK_ALL:
        if counted >= PERIM:
            break
        lang = (c.get("languageCode") or "").upper()
        if lang not in ("EN", "JA", "ZH-CN"):
            continue
        part = lang if not c.get("variantType") else (f"{lang} variante" if c["variantType"] in ("1st Edition", "Shadowless", "Reverse Foil", "No Rarity Symbol", "Master Ball Reverse Holo") else None)   # D337
        cap = float(c.get("marketCap") or 0)
        inside = str(abs(int(c["id"]))) in have
        why = None
        if not inside and part and not c.get("variantType"):
            r = row_of(c)
            if r and r[0] in RULE_OUT:
                why = RULE_OUT[r[0]] + (f" · {r[1]}" if r[1] else "")
            elif not r and c.get("pos") in NO_ID:
                why = NO_ID[c["pos"]]
        elif not inside and part:                                        # D376: a variant measured on its own sales
            v = vstat.get(str(abs(int(c["id"]))))
            if v and v.get("status") in RULE_OUT:
                why = RULE_OUT[v["status"]] + f" · variante misurata da sola ({v.get('vid')})" + (f" · {v['detail']}" if v.get("detail") else "")
        if why:
            out.append(dict(pos=c["pos"], lingua=lang, nome=c["name"], set=(c.get("set") or {}).get("name"), variante=c.get("variantType"), cap=round(cap), perche=why))
            continue
        if part:
            counted += 1
        k = part or "altre varianti (fuori, da decidere)"
        a = by.setdefault(k, dict(carte=0, dentro=0, cap=0.0, cap_dentro=0.0))
        a["carte"] += 1
        a["cap"] += cap
        if inside:
            a["dentro"] += 1
            a["cap_dentro"] += cap
        elif part:
            r = None if c.get("variantType") else row_of(c)            # D376: why it is still missing
            missing.append(dict(pos=c["pos"], lingua=lang, nome=c["name"], set=(c.get("set") or {}).get("name"), variante=c.get("variantType"), cap=round(cap),
                                tc=abs(int(c["id"])), stato=r[0] if r else None, dettaglio=(r[1] or "")[:120] if r else None))
    inside = [a for k, a in by.items() if not k.startswith("altre")]
    tot, cov = sum(a["cap"] for a in inside), sum(a["cap_dentro"] for a in inside)
    json.dump(dict(data=date.today().isoformat(), posizioni=PERIM, ultima_posizione=c.get("pos"), copertura=round(cov / tot, 4) if tot else None,
                   parti={k: dict(a, copertura=round(a["cap_dentro"] / a["cap"], 4) if a["cap"] else None) for k, a in by.items()},
                   mancanti=missing, fuori=out), open(path, "w"), ensure_ascii=False, indent=1)
    print(f"perimetro (D336, D365): {PERIM} posizioni fino alla {c.get('pos')}, capitalizzazione coperta {cov / tot:.1%}, "
          f"mancano {len(missing)}, fuori per regola {len(out)}", flush=True)


def cr_load(p, default):
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return default


if __name__ == "__main__":
    main()
