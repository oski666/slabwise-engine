"""Daily check of the cards requested by visitors (D97).

Usage: PYTHONPATH=. python scripts/card_requests.py [prototype/data/requests_status.json]

For each requested card (most requested first, at most MAX_CHECKS per run, cards on hold checked again after
7 days): the card on TCGdex (name, set, number, release year), the same card on tcgcharts (same number,
language and set, base printing), its PSA 7-10 sales of the last 365 days on every platform (D232), and how many of
their titles our own title matcher assigns to that card with the right grade. Admission rule of D97 and D232:
  unique card on tcgcharts; >= 27 recognised sales (90% of 30); >= 5 sales in at least 2 grades (1 for a Japanese
  card, D231); >= 60% recognised.
Writes {"<lang>:<id>": {status, detail, checked, n, recognised, share, tc_id}}. Adding an admitted card to the
catalogue is a separate step (status "pronta" -> "aggiunta").
"""
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

from slabwise.sources import auction_titles as at
ASSIGN = os.environ.get("SLABWISE_ASSIGN", "1") == "1"   # D258 (protocol §56): the providers' card unless the title contradicts it

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://slabwise.pages.dev/api/richieste"
TCGDEX = "https://api.tcgdex.net/v2"
TCG = "https://tcgcharts.com"
UA = "Mozilla/5.0 (Slabwise research; permission from tcgcharts, 27 Oct 2026)"
PAUSE_S = 1.75  # D333 (20 Nov): back to 2 s at the first 429/5xx; D321: 2.0; before 3.0
MAX_CHECKS = 15
RADAR_MIN_SALES, RADAR_ADOPTED = 20, True              # D382, D387, D398: a card found by the radar needs 20 sales; adopted after §86 (with D397)
MIN_SALES, MIN_GRADE_SALES, MIN_GRADES, MAX_CONTRA = 10, 5, 1, 0.40   # D266: 10 sales in a year, 5 in one grade; D281: at most 40% contradicting titles
GRAIL_RANK, GRAIL_MIN_SALES = 100, 10          # D150, D266: same threshold for every card now


def get(url, raw=False):
    global PAUSE_S
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(5):               # 7 Nov: tcgcharts answers 503 after a long run; wait and slow down, never hammer
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                body = r.read().decode("utf-8")
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or attempt == 4 or not url.startswith((TCG, TCGDEX)):   # 7 Dec: TCGdex
                raise                                       # answered 503 to 24 cards of one batch at once, with no retry
            PAUSE_S = max(PAUSE_S, 2.0)                    # D333
            time.sleep(60 * (attempt + 1))
        except (TimeoutError, urllib.error.URLError, ConnectionError):   # 14 Nov: slow answers and 500s from tcgcharts
            if attempt == 4 or not url.startswith(TCG):
                raise
            time.sleep(60 * (attempt + 1))
    if url.startswith(TCG):
        time.sleep(PAUSE_S)
    return body if raw else json.loads(body)


def num_key(no):
    """D150: "H09" and "H9", "SL10" and "sl10", "065" and "65" are the same card number."""
    return re.sub(r"^([a-z]*)0*(?=\d)", r"\1", str(no or "").strip().lower())


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def card_details(lang, cid):
    c = get(f"{TCGDEX}/{lang}/cards/{urllib.parse.quote(cid)}")
    # D366: printed number 4, verified against tcgcharts 230470 and both scans.
    if lang == "en" and cid == "30th-c-004":
        c = dict(c, name="Charizard", illustrator="Mitsuhiro Arita", hp=120, types=["Fire"])
        c.pop("image", None)  # use the ranking scan, not a different card
    return c


def tcgdex(lang, cid):
    c = card_details(lang, cid)
    s = c.get("set") or {}
    year = None
    try:
        year = int(get(f"{TCGDEX}/{lang}/sets/{urllib.parse.quote(s.get('id', ''))}").get("releaseDate", "")[:4])
    except Exception:
        pass
    return dict(name=c.get("name", ""), set=s.get("name", ""), no=str(c.get("localId", "")),
                total=(s.get("cardCount") or {}).get("official"), year=year)


_CORE_DROP = re.compile(r"\b(?:ex|gx|v|vmax|vstar|v-union|break|lv\.?\s*x|prime|legend|star|δ|☆|mega|m|alolan|galarian|hisuian|paldean|dark|light|shining|radiant)\b|[-'’]")


def _core(name):
    """The Pokémon of a card name, for D397: 'Mega Feraligatr ex' and 'Feraligatr' are the same Pokémon."""
    n = _CORE_DROP.sub(" ", str(name or "").lower().replace("é", "e").replace("-gx", " gx").replace("-ex", " ex"))
    return " ".join(n.split())


def needs_number(lang, cid, name):
    """D397 (protocol §86): a radar card whose set (per TCGdex) holds another card of the same Pokémon is counted only on
    titles that write its number. Unknown to TCGdex: the number is always needed."""
    if lang != "en":
        return True
    try:
        c = get(f"{TCGDEX}/{lang}/cards/{urllib.parse.quote(cid)}")
        S = get(f"{TCGDEX}/{lang}/sets/{urllib.parse.quote((c.get('set') or {}).get('id', ''))}")
    except Exception:
        return True
    me = _core(name or c.get("name"))
    return any(x.get("id") != cid and _core(x.get("name")) == me for x in S.get("cards", []))


def num_in_title(title, no):
    """D397: the printed number in a title ("212/236", "#212", "SV72", "GG48/GG70", "AR9", "XY174", "020/ADV-P")."""
    m = re.match(r"^([a-z]*)0*(\d+)$", num_key(no) if re.match(r"^[a-z]*0*\d+$", num_key(no)) else "")
    if not m:
        return re.search(re.escape(str(no).lower()), str(title).lower()) is not None
    pre, n = m.groups()
    title = re.sub(r"\b(?:psa|bgs|cgc|gem\W*mi?n?t|mint|nm\W*mt|grade[d]?)\W*\d+(?:\.\d)?\b", " ", str(title).lower())  # "PSA 10" is not #10
    pat = (rf"(?<![a-z0-9]){pre}\W?0*{n}(?!\d)" if pre else rf"(?<![\d.$€£¥,]){'0*' + n}(?!\d|\.\d|,\d)")
    return re.search(pat, str(title).lower()) is not None


def tc_find(card, lang, en_name=None, en_set=None):
    no = int(card['no']) if card['no'].isdigit() else re.sub(r"^([A-Za-z]+)0+(\d)", r"\1\2", card['no'])   # D219: "H09" is "H9" there
    q = f"{en_name or card['name']} {no}" + (" japanese" if lang == "ja" else "")
    items = []
    for line in get(f"{TCG}/api/search?" + urllib.parse.urlencode({"q": q}), raw=True).splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("phase") == "cards":
            items += d.get("items", [])
    num = num_key(card["no"])
    want = "JA" if lang == "ja" else "EN"
    cands = [it for it in items if it.get("type") == "card" and it.get("cardType") == "base" and not it.get("variantType")
             and (it.get("languageCode") or "").upper() == want and num_key(it.get("cardNumber")) == num]
    hint = norm(SET_ALIAS.get(en_set or card["set"], en_set or card["set"]))
    exact = [it for it in cands if hint and norm(it.get("set")) == hint]          # D219: "Dragon" is not "Dragon Frontiers"
    if len(exact) == 1:
        return exact[0]
    same_set = [it for it in cands if hint and (hint in norm(it.get("set")) or norm(it.get("set")) in hint)]
    return same_set[0] if len(same_set) == 1 else None


SET_ALIAS = {"SVP Black Star Promos": "Scarlet & Violet Black Star Promos"}   # D219: TCGdex and tcgcharts names of the same set


def name_re(name):
    """Title regex for a card name. Sellers mostly leave out the δ of delta species cards ("Rayquaza 16/110 Holon
    Phantoms"): the set and the number already tell them apart, so the name keeps only the Pokémon."""
    n = re.sub(r"\s*(?:[δ☆★]|\bstar\b)\s*", " ", name.lower()).strip()            # gold star: "Charizard ☆"
    if at.NEW_EN_RULES:                                   # D216: "Charizard-GX" is "Charizard GX"
        n = re.sub(r"-(gx|ex|vmax|vstar|v)\b", r" \1", n)
    m3 = re.match(r"(.+?)\s*&\s*(.+?)\s*&\s*(.+?)(\s+(?:gx|ex|v|vmax|legend))?$", n) if at.NEW_EN_RULES else None
    m = re.match(r"(.+?)\s*&\s*(.+?)(\s+(?:gx|ex|v|vmax|legend))?$", n)
    if m3:                                                # D216: three names, in the printed order, "&" or "and" or nothing
        parts = [re.escape(x) for x in m3.groups()[:3]]
        r = (r"\s*(?:&|and)?\s*".join(parts) + re.escape(m3.group(4) or "")).replace(r"\ ", " ")
    elif m:                                                 # D168: tag teams are written in both orders ("Latios & Latias")
        a, b, suf = re.escape(m.group(1)), re.escape(m.group(2)), re.escape(m.group(3) or "")
        r = rf"(?:{a}\s*(?:&|and)\s*{b}|{b}\s*(?:&|and)\s*{a}){suf}".replace(r"\ ", " ")
    else:
        r = re.escape(n).replace(r"\ ", " ")
    return r.replace("é", "[eé]")


def temp_entry(card, lang, key):
    """A matcher entry for the requested card, built only from its name, set, number and year."""
    name = name_re(card["name"])
    setre = at.set_re(card["set"])                        # D153: "Call of Legends", "FireRed & LeafGreen", promos
    if lang == "ja":
        at.JA_CATALOGUE[key] = (name, int(card["no"]) if card["no"].isdigit() else -1, card["total"] or -1, setre)
    else:
        yrs = (card["year"], card["year"] + 1) if card["year"] else tuple(range(1999, date.today().year + 1))
        at.CATALOGUE[key] = (name, setre, at.card_no(card["no"]), yrs)


def check(req, catalogue_ids, it=None):
    lang, cid = req["lang"], req["id"]
    ours = ("ja:" + cid.lower()) if lang == "ja" else cid
    if ours in catalogue_ids:
        return dict(status="aggiunta", detail="")
    card = tcgdex(lang, cid)
    en = None
    if lang == "ja":                                      # English name and set for the search, when TCGdex has the same id
        try:
            en = tcgdex("en", cid)
        except Exception:
            en = None
    # D366: a card of the ranking comes with its tcgcharts id; the search by name and number is only for the others
    # (it missed promos written "SWSH075", the Trainer Gallery, the gold stars, the Classic Collection)
    it = it or tc_find(card, lang, en and en.get("name"), en and en.get("set"))
    if not it:
        return dict(status="non_trovata", detail="")
    if it.get("cardNumber") and lang == "en" and num_key(it["cardNumber"]) != num_key(card["no"]) and re.fullmatch(r"\d+", str(it["cardNumber"])):
        card = dict(card, no=str(it["cardNumber"]))      # D366: titles write the printed number (Classic Collection: #17, not CC015)
    key = ours                                            # WOTC 1st edition / shadowless titles get a suffix and do not count
    temp_entry(card, lang, key)
    grail = bool(req.get("rank")) and req["rank"] <= GRAIL_RANK            # D150
    need_no = card["no"] if req.get("radar") and needs_number(lang, cid, card["name"]) else None    # D397
    return radar_gate(dict(measure(it, key, RADAR_MIN_SALES if req.get("radar") else GRAIL_MIN_SALES if grail else MIN_SALES, need_no),
                           tc_no=card["no"], tc_img=it.get("img")), req.get("radar"))   # D366: the number titles carry


JA_SET_ALIAS = {"expansion pack": r"base\W*set|basic|拡張パック", "jungle": r"jungle|ジャングル", "mystery fossils": r"fossil|化石の秘密",
                "rocket gang": r"rocket|ロケット団", "gold silver to a new world": r"neo\W*genesis|neo\W*1|gold\W*silver|金、?・?銀、?・?新世界へ",
                "crossing ruins": r"neo\W*discovery|neo\W*2|crossing\W*the\W*ruins|遺跡をこえて", "awakening legends": r"neo\W*revelation|neo\W*3|めざめる伝説",
                "darkness to light": r"neo\W*destiny|neo\W*4|闇、?そして光へ", "challenge from darkness": r"gym\W*challenge|gym\W*2|challenge\W*from|闇からの挑戦",
                "leaders stadium": r"gym\W*heroes|gym\W*1|leaders?\W*stadium|リーダーズスタジアム",
                "miracle crystal": r"miracle\W*crystal|きせきの結晶", "golden sky silvery ocean": r"golden\W*sky|金の空、?銀の海",
                "offense defense furthest ends": r"dragon\W*frontiers|furthest\W*ends|さいはての攻防",
                "rulers heavens": r"rulers\W*of\W*the\W*heavens|天空の覇者", "holon phantom": r"holon\W*phantoms?|ホロンの幻影",
                "wind from sea": r"wind\W*from\W*the\W*sea|海からの風", "advent arceus": r"advent\W*of\W*arceus|アルセウス光臨",
                "mega dream ex": r"mega\W*dream|m2a", "tag bolt": r"tag\W*bolt|sm9\b",
                "to have seen battle rainbow": r"battle\W*rainbow|sm3h", "shining legends": r"shining\W*legends|sm3\+"}


# D231: Japanese promo series as titles write them ("XY Promo", "XY-P", "Sun & Moon Promo", "SM-P", "S-P Promo"...)
JA_PROMO_SET = {"xy": r"xy", "sun moon": r"(?:sm|sun\W*(?:&|and)?\W*moon)", "sword shield": r"(?:s|swsh|sword\W*(?:&|and)?\W*shield)",
                "scarlet violet": r"(?:sv|scarlet\W*(?:&|and)?\W*violet)", "mega evolution": r"(?:m|mega(?:\W*evolution)?)",
                "black white": r"(?:bw|black\W*(?:&|and)?\W*white)", "diamond pearl": r"(?:dp|diamond\W*(?:&|and)?\W*pearl)"}


def ja_promo_setre(set_name):
    """D231: set regex of a Japanese promo series ("XY Promos" -> "xy promo" or "xy-p"), None for other sets."""
    low = (set_name or "").lower().replace("black star", " ")
    words = " ".join(w for w in re.findall(r"[a-z0-9]+", low) if w not in ("and", "japanese"))
    m = re.fullmatch(r"(.+?) promos?", words)
    rx = JA_PROMO_SET.get(m.group(1)) if m else None
    return rf"\b{rx}\W*(?:black\W*star\W*)?promo|\b{rx}\W?p\b" if rx else None


def ja_entry(en_name, ja_name, no, tot, set_en):
    """Title matcher entry for a Japanese counterpart (D134): English or Japanese name, number/total or #number + set."""
    alts = [name_re(en_name)]
    if "-wearing" in en_name.lower():                       # D231: "Poncho-wearing Pikachu" is also "Poncho Wearing", "Poncho Pikachu"
        alts.append(re.escape(en_name.lower()).replace(r"\-wearing", r"\W*(?:wearing\W*)?").replace(r"\ ", " ").replace("-wearing", r"\W*(?:wearing\W*)?"))
    if ja_name:                                           # "ルギアV" is written "ルギアv", "ルギア v", "ルギアV"
        m = re.match(r"(.*?)\s*(ex|gx|vmax|vstar|v)$", ja_name.lower())
        alts.append(re.escape(m.group(1)) + r"\s?" + m.group(2) if m else re.escape(ja_name.lower()))
    words = [w for w in re.findall(r"[a-z0-9]+", (set_en or "").lower()) if w not in ("the", "of", "and", "pokemon", "card", "japanese")]
    setre = r"\b" + r"\W*".join(map(re.escape, words)) + r"\b" if words else None
    promo = ja_promo_setre(set_en)                         # D231
    if promo:
        return ["|".join(dict.fromkeys(alts)), int(no) if str(no).isdigit() else -1, -1, promo]
    alias = JA_SET_ALIAS.get(" ".join(words))              # D158: vintage Japanese sets go by their English names in titles
    if alias:                                             # Japanese words have no \b between them: no boundaries there
        asc = [a for a in alias.split("|") if re.match(r"^[\x00-\x7f]+$", a)]
        jp = [a for a in alias.split("|") if a not in asc]
        setre = r"(?:\b(?:" + "|".join(asc + ([setre[2:-2]] if setre else [])) + r")\b" + "".join("|" + a for a in jp) + ")"
    return ["|".join(dict.fromkeys(alts)), int(no) if str(no).isdigit() else -1, int(tot) if str(tot or "").isdigit() else -1, setre]


def check_ja(key, it, entry, radar=False):
    """Admission check (D97 rules) for a Japanese counterpart already found on tcgcharts (D134); a card of the radar
    with the D382 threshold (D387)."""
    at.JA_CATALOGUE[key] = tuple(entry)
    try:
        need_no = (str(entry[1]) if int(entry[1]) >= 0 else it.get("cardNumber")) if radar else None   # D397: Japanese radar cards
        return radar_gate(measure(it, key, RADAR_MIN_SALES if radar else None, need_no), radar)
    finally:
        at.JA_CATALOGUE.pop(key, None)


def radar_gate(st, radar):
    """D387: until §82 passes, a card of the radar that passes the measure waits as "pronta_radar" (no approval list,
    no prices)."""
    if radar and not RADAR_ADOPTED and st.get("status") == "pronta":
        return dict(st, status="pronta_radar", detail=st.get("detail", "") + " · radar: in attesa della prova §82")
    return st


WINDOW_DAYS, TOLERANCE, MAX_PAGES = 365, 1.0, 6   # D232: a year of sales on every platform; D266: no tolerance below 10


_CARDOVA = None
_HIST = None


def _hist():
    """D345: sales downloaded from the owner's logged-in tcgcharts tab ({card: [sale]}, env SLABWISE_TC_HIST). An anonymous
    request sees only the last 90 days, while the admission rules (D97) count a year."""
    global _HIST
    if _HIST is None:
        p = os.environ.get("SLABWISE_TC_HIST")
        _HIST = json.load(open(p)) if p and os.path.exists(p) else {}
    return _HIST


def _cardova():
    """D327: Cardova's paid closed PSA 7-10 auctions (private data, D280) as (day, grade, title), read once."""
    global _CARDOVA
    if _CARDOVA is None:
        _CARDOVA = []
        p = os.path.join(HERE, "..", "data", "raw", "cardova", "aste_chiuse.json.gz")
        if os.path.exists(p):
            import gzip
            for r in json.load(gzip.open(p, "rt"))["rows"]:
                if r.get("finished") != 1 or r.get("bid_payment_status") != 5 or r.get("authentication_company_code") != "P":
                    continue
                try:
                    g = int(float(r["grade"]))
                except (TypeError, ValueError):
                    continue
                if 7 <= g <= 10 and r.get("bid_price"):
                    m = re.match(r"\D*0*(\d+)", str(r.get("card_number") or ""))
                    _CARDOVA.append((int(m.group(1)) if m else -1, r["end_date"][:10], g, f"{r['year']} Pokemon {r['variety']} {r['card_number']} {r['player']} {r.get('attribute') or ''} PSA {g}"))
    return _CARDOVA


def measure(it, key, min_sales=None, need_no=None):
    """D97 admission rules on the sales of the last WINDOW_DAYS days, on every platform tcgcharts lists (D232)."""
    min_sales = min_sales or MIN_SALES
    need = math.ceil(min_sales * TOLERANCE)
    since = (date.today() - timedelta(days=WINDOW_DAYS)).isoformat()
    n, rec, contra, by_grade = 0, 0, 0, {}
    local = _hist().get(key)                             # D345: the year as the owner's logged-in tab sees it, when downloaded
    for g in (10, 9, 8, 7):
        for page in range(1, MAX_PAGES + 1):
            if local is not None:
                d = {"sales": [s for s in local if s.get("tc_grade") == g], "pagination": {}}
            else:
                d = get(f"{TCG}/api/card-sales?" + urllib.parse.urlencode({"cardId": it["id"], "cardType": it["cardType"], "sort": "sold_date",
                                                                           "order": "DESC", "page": page, "limit": 100, "company": "PSA", "grade": g}))["data"]
            old = False
            for s in d["sales"]:
                if (s.get("sold_date") or "")[:10] < since:
                    old = True
                    continue
                if s.get("is_excluded"):
                    continue
                n += 1
                if str(key).startswith("ja:") and "snkr" in (s.get("platform") or s.get("source") or "").lower():
                    # D327: a SNKRDUNK trade sits on the card's own product page and carries its PSA grade as a field
                    # (its title is the shop's product name, not a seller's): it counts, without the title reader
                    if str(s.get("grade") or "") == str(g):
                        rec += 1
                        by_grade[g] = by_grade.get(g, 0) + 1
                    continue
                ok, why = at.accept_assigned(s.get("title") or "", key)   # D258: the providers' card unless the title contradicts it
                if not ASSIGN:
                    ok = at.match_title(s.get("title") or "")[0] == key
                if not ok and why != "stampa non detta":  # D281: a title that only leaves the printing unsaid does not count against
                    contra += 1
                if ok and need_no is not None and not num_in_title(s.get("title") or "", need_no):
                    ok = False                           # D397: a radar card with a twin print in its set needs its number
                if ok and at.grade_from_title(s.get("title") or "") == g:
                    rec += 1
                    by_grade[g] = by_grade.get(g, 0) + 1
            if old or not d["pagination"].get("has_next"):
                break
    if str(key).startswith("ja:"):                      # D327: Cardova's paid closed auctions read by our title reader
        no = (at.JA_CATALOGUE.get(key) or (None, -1))[1]
        for num, day, cg, title in _cardova():          # the number first: the title reader is slow on 230.000 rows
            if (no < 0 or num == no) and day >= since and at.match_title(title)[0] == key:
                n += 1
                rec += 1
                by_grade[cg] = by_grade.get(cg, 0) + 1
    at.CATALOGUE.pop(key, None)
    at.JA_CATALOGUE.pop(key, None)
    share = rec / n if n else 0.0
    out = dict(n=n, recognised=rec, share=round(share, 3), contradicting=round(contra / n, 3) if n else 0.0, tc_id=it["id"], tc_set=it.get("set"), tc_url=it.get("url"), tc_type=it.get("cardType"))
    min_grades = 1 if str(key).startswith(("ja:", "zh:")) else MIN_GRADES   # D231: a Japanese card may trade in PSA 10 only (D338: a Chinese one too)
    if rec < need or sum(v >= MIN_GRADE_SALES for v in by_grade.values()) < min_grades:
        return dict(out, status="attesa_vendite", detail=f"{rec} vendite PSA riconosciute in un anno (ne servono {need}, con almeno {MIN_GRADE_SALES} in {min_grades} vot{'o' if min_grades == 1 else 'i'})")
    if n and contra / n > MAX_CONTRA:                  # D281: replaces "at least 60% recognised"
        return dict(out, status="attesa_coerenza", detail=f"{round(contra / n * 100)}% dei titoli contraddice la carta (al massimo il {round(MAX_CONTRA * 100)}%)")
    return dict(out, status="pronta", detail=f"{rec} vendite PSA in un anno")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "prototype", "data", "requests_status.json")
    try:
        status = json.load(open(out))
    except (OSError, ValueError):
        status = {}
    live = get(SITE)
    if not live.get("active"):
        print("richieste non attive sul sito")
        return
    data = os.path.join(HERE, "..", "prototype", "data")
    ids = {c["id"] for c in json.load(open(os.path.join(data, "cards.json")))} | {c["id"] for c in json.load(open(os.path.join(data, "cards_ja.json")))}
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    todo = []
    for r in live["requests"]:
        k = f"{r['lang']}:{r['id']}"
        old = status.get(k)
        if old and (old["status"] in ("aggiunta", "pronta") or (date.fromisoformat(today) - date.fromisoformat(old["checked"])).days < 7):
            continue
        todo.append(r)
    for r in todo[:MAX_CHECKS]:
        k = f"{r['lang']}:{r['id']}"
        try:
            res = check(r, ids)
        except Exception as e:                               # one failed check never stops the run
            print(f"  {k}: errore {str(e)[:80]}")
            continue
        status[k] = dict(res, checked=today, requests=r["n"])
        print(f"  {k} ({r['n']} richieste): {res['status']} {res.get('detail', '')}", flush=True)
    json.dump(status, open(out, "w"), ensure_ascii=False, indent=1)
    # D358: the visitors' requests only, read live by /api/richieste (the page no longer waits for a site rebuild)
    keys = {f"{r['lang']}:{r['id']}" for r in live["requests"]}          # same keys as above
    json.dump({k: {x: status[k].get(x) for x in ("status", "detail", "checked") if status[k].get(x) is not None}
               for k in sorted(keys) if k in status},
              open(os.path.join(os.path.dirname(out), "requests_live.json"), "w"), ensure_ascii=False, indent=1)
    print(f"{len(live['requests'])} richieste, {min(len(todo), MAX_CHECKS)} controllate -> {out}")


if __name__ == "__main__":
    main()
