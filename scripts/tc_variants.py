"""D320: the 1st Edition and Shadowless printings of tcgcharts' ranking whose base card is in the catalogue get their own
entry in the tcgcharts mapping, so the daily collection reads their sales (cardType "variant") and the long history can
be downloaded for them. Until now only the base printing was read from tcgcharts: the 1st Edition sales that tcgcharts
keeps on the variant page never reached us (e.g. Shining Charizard 1st Edition, Neo Destiny).

Usage: PYTHONPATH=. python scripts/tc_variants.py <ranking.json> [data/raw/tcgcharts/cards.json] [--top 3000]
The ranking is the export of tcgcharts' market cap ranking (id = -internal id for a variant, url, v = variant type).
No request to tcgcharts: the base page is the variant's address without the variant word; populations come later
from the weekly refresh (D77) or, meanwhile, from GemRate (D257).
"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
rank = json.load(open(args[0]))
map_p = args[1] if len(args) > 1 else os.path.join(ROOT, "data", "raw", "tcgcharts", "cards.json")
top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 3000
mapping = json.load(open(map_p))
DATA = os.path.join(ROOT, "prototype", "data")
_meta_p = os.path.join(DATA, "cards_meta.json")                  # D369: bases kept only for their variants' pages
catalogue = {c["id"] for c in json.load(open(os.path.join(DATA, "cards.json")))} | \
            {c["id"] for c in json.load(open(os.path.join(DATA, "cards_ja.json"))) if not c.get("pending")} | \
            {c["id"] for c in (json.load(open(_meta_p)) if os.path.exists(_meta_p) else [])}
ALONE = int(sys.argv[sys.argv.index("--alone") + 1]) if "--alone" in sys.argv else 0
PERIM = int(sys.argv[sys.argv.index("--perimeter") + 1]) if "--perimeter" in sys.argv else 2000
status = json.load(open(os.path.join(DATA, "requests_status.json"))) if os.path.exists(os.path.join(DATA, "requests_status.json")) else {}
# D376: the last measure of every variant measured alone, by its tcgcharts id: one whose own sales stay under D97 goes
# to the "fuori" list of the perimeter like a base card (D365), and is measured again only after a week
import datetime as _dt
_vs_p = os.path.join(DATA, "variants_status.json")
vstatus = json.load(open(_vs_p)) if os.path.exists(_vs_p) else {}


def _fresh(x):
    v = vstatus.get(str(abs(int(x["id"]))))
    return bool(v) and v.get("status") != "pronta" and (_dt.date.today() - _dt.date.fromisoformat(v["checked"])).days < 7


def _note(x, vid, st):
    vstatus[str(abs(int(x["id"])))] = dict(vid=vid, status=st.get("status"), detail=(st.get("detail") or "")[:120],
                                           checked=_dt.date.today().isoformat(), r=x.get("r"))
    json.dump(vstatus, open(_vs_p, "w"), ensure_ascii=False, indent=1)
queue = json.load(open(os.path.join(DATA, "candidates_queue.json")))
queue_url = {v["tc_url"]: k for k, v in queue.items() if v.get("tc_url") and not k.startswith(("ja:", "zh:"))}
_nk = lambda n: re.sub(r"^0+(?=\d)", "", str(n or "").strip().lower())                    # noqa: E731
queue_sn = {((v.get("set") or "").lower(), _nk(v.get("no"))): k for k, v in queue.items()
            if not k.startswith(("ja:", "zh:")) and v.get("set") and v.get("no")}
url2our = {m["url"]: k for k, m in mapping.items() if "/" not in k}
for k, v in queue.items():
    if v.get("tc_url") and k in catalogue:
        url2our.setdefault(v["tc_url"], k)

SUFFIX = {"1st Edition": "1st", "Shadowless": "shadowless",
          "Reverse Foil": "reverse", "No Rarity Symbol": "norarity", "Master Ball Reverse Holo": "masterball"}   # D337
added, no_base, have, alone, alone_ja, new_ja = [], [], 0, [], [], []
_cj = json.load(open(os.path.join(DATA, "cards_ja.json")))
ja_pending = {c["id"] for c in _cj if c.get("pending")}
_ja_by_set = {}
for _c in _cj:
    for _k in ("set", "set_en"):
        if _c.get(_k):
            _ja_by_set.setdefault(_c[_k].lower(), {})[str(_c.get("no") or "").lstrip("0").lower()] = _c["id"]


def ja_base_id(x, base_url):
    """D376: our id for the Japanese base of a ranking variant whose base page we do not have: the card of the same set
    and number if we have one under another address; else, for a set whose cards all share one prefix, that prefix with
    the number padded the same way ("ja:sv2a-025"; a set of more than 80% one prefix counts); else the set's tcgcharts name and the number, like the vintage sets
    (D158: "ja:base-expansion-pack-10")."""
    no = str(x.get("no") or "").split("/")[0].strip().lower()
    if not no:
        m = re.search(r"-([0-9a-z]+)$", base_url.rstrip("/"))
        no = m.group(1) if m else ""
    if not no:
        return None
    have_set = _ja_by_set.get((x.get("sn") or "").lower(), {})
    if no.lstrip("0") in have_set:
        return have_set[no.lstrip("0")]
    pre = [re.sub(r"[0-9a-z]+$", "", i) for i in set(have_set.values())]
    top = max(set(pre), key=pre.count) if pre else None
    if top and pre.count(top) >= 0.8 * len(pre):
        nums = [i.rsplit("-", 1)[1] for i in set(have_set.values()) if i.startswith(top)]
        padded = [n for n in nums if n.isdigit() and n.startswith("0")]
        width = len(padded[0]) if padded and len({len(n) for n in padded}) == 1 else 0
        return top + (no.lstrip("0").zfill(width) if no.isdigit() else no)
    parts = base_url.rstrip("/").split("/")
    return f"ja:{parts[-2].replace('-japanese', '')}-{no.lstrip('0') or no}" if len(parts) >= 2 else None
for x in rank:
    if x.get("r", 1e9) > top or x.get("v") not in SUFFIX or not x.get("url"):
        continue
    slug = x["v"].lower().replace(" ", "-")
    base_url = re.sub(rf"-{re.escape(slug)}(?=-[^-/]+$)", "", x["url"])
    base = url2our.get(base_url)
    if base and base in ja_pending and ALONE and x.get("r", 1e9) <= PERIM and len(alone_ja) < ALONE \
            and f"{base}/{SUFFIX[x['v']]}" not in mapping and not _fresh(x):
        alone_ja.append((x, base))  # D369: a Japanese base waiting for sales (pending) gives its page to the variant alone
        continue
    if not base and (x.get("lang") or "").lower() == "ja" and ALONE and x.get("r", 1e9) <= PERIM \
            and len(alone_ja) + len(new_ja) < ALONE and not _fresh(x):
        nb = ja_base_id(x, base_url)                 # D376: the base is not in our catalogue at all (Base Expansion Pack,
        if nb and nb in catalogue:                   # Pokémon Web, decks): our id from its set and number
            base = nb
            url2our[base_url] = nb
        elif nb and nb in ja_pending:
            if f"{nb}/{SUFFIX[x['v']]}" not in mapping:
                alone_ja.append((x, nb))
            continue
        elif nb:
            if f"{nb}/{SUFFIX[x['v']]}" not in mapping:
                new_ja.append((x, nb))
            continue
    if not base or base not in catalogue:
        no_base.append((x["r"], x["n"], x.get("sn"), x.get("lang")))
        # D369: the base stays out for too few sales; the variant enters alone when its own sales pass D97
        qb = queue_url.get(base_url) or queue_sn.get(((x.get("sn") or "").lower(), _nk(x.get("no") or x["url"].rsplit("-", 1)[-1])))
        st_b = ((status.get(qb) or {}).get("status") or (queue.get(qb) or {}).get("status")) if qb else None
        # D376: also when the base is out for another reason than its sales (the engine's checks, D157; titles that
        # contradict it, D258; still to be measured): the variant is measured on its own sales and titles all the same
        if ALONE and qb and st_b not in (None, "aggiunta", "scartata") and x.get("r", 1e9) <= PERIM and len(alone) < ALONE \
                and f"{qb}/{SUFFIX.get(x['v'], '')}" not in mapping and not _fresh(x):   # already entered alone in an earlier run
            alone.append((x, qb))
        continue
    vid = f"{base}/{SUFFIX[x['v']]}"
    if vid in mapping:
        have += 1
        continue
    mapping[vid] = dict(tc_id=-int(x["id"]), card_type="variant", url=x["url"], set=x.get("sn"), name=f"{x['n']} ({x['v']})",
                        psa_population=None, pop={}, graded_supply=x.get("gs"), pop_at=0, variant_of=base)
    added.append((x["r"], vid, x["n"], x.get("sn")))
json.dump(mapping, open(map_p, "w"), ensure_ascii=False, indent=1)
if alone_ja:                                # D369: Japanese variants whose base is pending; the base's record is already there
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import add_cards as ac
    import card_requests as cr
    for x, base in alone_ja:
        vid = f"{base}/{SUFFIX[x['v']]}"
        try:
            st = cr.measure(dict(id=abs(int(x["id"])), cardType="variant"), vid)
        except Exception as e:
            print(f"  da sola {vid}: errore {str(e)[:80]}")
            continue
        print(f"  da sola #{x.get('r')} {vid} ({x['n']}, {x.get('sn')}): {st.get('status')} {st.get('detail', '')[:90]}", flush=True)
        _note(x, vid, st)
        if st.get("status") == "pronta":
            mapping = json.load(open(map_p))
            mapping[vid] = dict(tc_id=-int(x["id"]), card_type="variant", url=x["url"], set=x.get("sn"), name=f"{x['n']} ({x['v']})",
                                psa_population=None, pop={}, graded_supply=x.get("gs"), pop_at=0, variant_of=base, added="D369")
            json.dump(mapping, open(map_p, "w"), ensure_ascii=False, indent=1)
            tcs_p = os.path.join(ROOT, "data", "raw", "tcgcharts", "sales.json")
            try:
                sales = json.load(open(tcs_p))
            except (OSError, ValueError):
                sales = []
            sales += ac.tc_sales(abs(int(x["id"])), "variant", vid)
            json.dump(sales, open(tcs_p, "w"), ensure_ascii=False)
            print(f"  + {vid} entrata da sola (D369)", flush=True)
if new_ja:                                  # D376: Japanese variants whose base is not in the catalogue at all
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import add_cards as ac
    import card_requests as cr
    from slabwise.sources.csv_sales import era_of
    era_map = json.load(open(os.path.join(ROOT, "data", "raw", "era_map.json"))) if os.path.exists(os.path.join(ROOT, "data", "raw", "era_map.json")) else {}
    for x, nb in new_ja:
        vid = f"{nb}/{SUFFIX[x['v']]}"
        try:
            era_of(nb, era_map)
        except KeyError:
            print(f"  da sola #{x.get('r')} {vid}: epoca del set non coperta dal motore, resta fuori")
            _note(x, vid, dict(status="attesa_era", detail="epoca del set non coperta dal motore"))
            continue
        no = nb.rsplit("-", 1)[1]
        cr.temp_entry(dict(name=x["n"], set=x.get("sn") or "", no=no.lstrip("0") or no, total=None, year=None), "ja", nb)
        try:
            st = cr.measure(dict(id=abs(int(x["id"])), cardType="variant"), vid)
        except Exception as e:
            print(f"  da sola {vid}: errore {str(e)[:80]}")
            continue
        print(f"  da sola (base nuova) #{x.get('r')} {vid} ({x['n']}, {x.get('sn')}): {st.get('status')} {st.get('detail', '')[:90]}", flush=True)
        _note(x, vid, st)
        if st.get("status") != "pronta":
            continue
        cj = json.load(open(os.path.join(DATA, "cards_ja.json")))
        if not any(c["id"] == nb for c in cj):        # the base's page, "prezzo in arrivo" (D158), as twin_pending.py writes it
            e = dict(id=nb, lang="ja", n=f"{x['n']} (giapponese)", no=no.lstrip("0") or no, set=x.get("sn"), set_en=x.get("sn"),
                     source="classifica (D376)", added="D158", pending=True)
            if x.get("img"):
                try:
                    e.update(img=ac.webp(x["img"], 360), img_url=x["img"])
                except Exception:
                    pass
            cj.append(e)
            json.dump(cj, open(os.path.join(DATA, "cards_ja.json"), "w"), ensure_ascii=False, indent=1)
        mapping = json.load(open(map_p))
        mapping[vid] = dict(tc_id=-int(x["id"]), card_type="variant", url=x["url"], set=x.get("sn"), name=f"{x['n']} ({x['v']})",
                            psa_population=None, pop={}, graded_supply=x.get("gs"), pop_at=0, variant_of=nb, added="D376")
        json.dump(mapping, open(map_p, "w"), ensure_ascii=False, indent=1)
        tcs_p = os.path.join(ROOT, "data", "raw", "tcgcharts", "sales.json")
        try:
            sales = json.load(open(tcs_p))
        except (OSError, ValueError):
            sales = []
        sales += ac.tc_sales(abs(int(x["id"])), "variant", vid)
        json.dump(sales, open(tcs_p, "w"), ensure_ascii=False)
        print(f"  + {vid} entrata da sola con la sua base nuova (D376)", flush=True)
if alone:                                   # D369: after the mapping is saved, so add_variant_alone reads it
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import add_cards as ac
    import card_requests as cr
    for x, qb in alone:
        vid = f"{qb}/{SUFFIX[x['v']]}"
        it = dict(id=abs(int(x["id"])), cardType="variant", url=x["url"], set=x.get("sn"), img=x.get("img"))
        try:                                # the variant's own sales, read with its base's title entry and the printing's words
            cr.temp_entry(cr.tcgdex("en", qb), "en", qb)
            st = cr.measure(it, vid)
        except Exception as e:
            print(f"  da sola {vid}: errore {str(e)[:80]}")
            continue
        print(f"  da sola #{x.get('r')} {vid} ({x['n']}, {x.get('sn')}): {st.get('status')} {st.get('detail', '')[:90]}", flush=True)
        _note(x, vid, st)
        if st.get("status") == "pronta":
            try:
                ac.add_variant_alone(qb, vid, dict(x, tc_id=abs(int(x["id"]))), st)
                print(f"  + {vid} entrata da sola (D369)", flush=True)
            except Exception as e:
                print(f"  {vid}: non aggiunta, {str(e)[:80]}")
print(f"varianti aggiunte alla mappa: {len(added)}; già presenti: {have}; senza la carta base nel catalogo: {len(no_base)}")
for a in added[:20]:
    print("  +", a)
for b in sorted(no_base)[:15]:
    print("  base mancante:", b)
