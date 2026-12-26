"""Build prototype/v7/slabwise.html from src/ (app.html + base.css + comic.css + slabby.js), the Slabby
character package (prototype/character/slabby/character.json) and data/demo.json."""
import json
import os
import sys
import base64
import shutil

here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "src", "app.html"), encoding="utf-8").read()
css = open(os.path.join(here, "src", "base.css"), encoding="utf-8").read() + "\n" + open(os.path.join(here, "src", "comic.css"), encoding="utf-8").read()
js = open(os.path.join(here, "src", "slabby.js"), encoding="utf-8").read()
# D344: GSAP (vendor/gsap, unchanged files with their notices), inlined before the app and Slabby
GSAP_FILES = ("gsap", "ScrollTrigger", "Flip")   # 23 Nov: Slabby stays on his own animations (Oscar), only the catalogue and the SlabRange use GSAP
gsap_js = "".join("<script>" + open(os.path.join(here, "vendor", "gsap", f + ".min.js"), encoding="utf-8").read() + "</script>\n" for f in GSAP_FILES)
sys.path.insert(0, os.path.join(here, "..", "character"))
from load import load  # noqa: E402
char = load(os.path.join(here, "..", "character", "slabby"))      # character.json is the only source of Slabby
which = sys.argv[1] if len(sys.argv) > 1 else "real"          # "real" (default since D34) or "demo"
data = json.load(open(os.path.join(here, "..", "data", "real.json" if which == "real" else "demo.json"), encoding="utf-8"))
data.pop("reel_ideas", None)                                  # spec 2026-12-reel-storie: the ideas go to the studio, not the site
data.pop("rwnd", None)                                        # D356: RWND goes to the studio (/studio/rwnd)
certs = os.path.join(here, "..", "data", "certs.json")       # D63: history of each copy by PSA cert
if which == "real" and os.path.exists(certs):
    data["certs"] = json.load(open(certs, encoding="utf-8"))
pag = os.path.join(here, "..", "data", "pagella.json")      # D105: public scorecard
if which == "real" and os.path.exists(pag):                     # D108: only the list of seals goes to the page
    data["pagella"] = {"seals": json.load(open(pag, encoding="utf-8")).get("seals", [])}
reqs = os.path.join(here, "..", "data", "requests_status.json")   # D97: daily check of the card requests
if which == "real" and os.path.exists(reqs):
    # 20 Nov 2026: the page only shows the status and its note; the whole file was 770 KB of each page load
    data["requests_status"] = {k: {x: v[x] for x in ("status", "detail") if v.get(x)}
                               for k, v in json.load(open(reqs, encoding="utf-8")).items()}
cur = os.path.join(here, "..", "data", "curiosita.json")          # D182: curiosities for the weekly scripts, in our own words
if which == "real" and os.path.exists(cur):
    data["curiosita"] = {k: v for k, v in json.load(open(cur, encoding="utf-8")).items() if not k.startswith("_")}
tcd = os.path.join(here, "..", "..", "data", "raw", "tcgcharts")    # D115: last known sale of a grade with no sales of its own
if which == "real" and os.path.exists(os.path.join(tcd, "sales.json")):
    import gzip
    from itertools import chain
    import sys
    sys.path.insert(0, os.path.join(here, "..", ".."))
    from slabwise.sources import tc_history                     # 27 Nov 2026: year shards (D345)
    def sale_batches():
        with open(os.path.join(tcd, "sales.json"), encoding="utf-8") as recent:
            yield json.load(recent)
        for shard in tc_history.paths(tcd):
            with gzip.open(shard, "rt", encoding="utf-8") as history:
                yield json.load(history)

    # Preserve the priority of recent sales on equal dates. Release each shard before the next.
    allsales = chain.from_iterable(sale_batches())
    last = {}
    for s in allsales:
        if s.get("is_excluded") or (s.get("grading_service") or "").upper() != "PSA" or not s.get("price_cents"):
            continue
        k = (s["card"], s["tc_grade"])
        if k not in last or s["sold_date"] > last[k][0]:
            last[k] = (s["sold_date"], round(s["price_cents"] / 100), {"ebay": "eBay"}.get((s.get("platform") or "").lower(), s.get("platform") or ""))
    for c in data["cards"]:
        for g in c["grades"]:
            if not g.get("sales_all") and (c["id"], g["grade"]) in last:
                g["last"] = list(last[(c["id"], g["grade"])])
font_link = (f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={char["font"].replace(" ", "+")}&display=swap">'
             if char["font"] else "")
split = sys.argv[sys.argv.index("--split") + 1] if "--split" in sys.argv else None
if split and which == "real":                                # D104: the page keeps the lists, the API serves the rest
    import base64
    os.makedirs(os.path.join(split, "x", "cards"), exist_ok=True)
    os.makedirs(os.path.join(split, "x", "certs"), exist_ok=True)
    os.makedirs(os.path.join(split, "img"), exist_ok=True)
    _badge = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "character", "creator", "creator-badge.png")
    if os.path.exists(_badge):                                  # D256: the creator badge drawn by Oscar (PICK_IMG in app.html)
        import shutil
        shutil.copyfile(_badge, os.path.join(split, "img", "creator-badge.png"))
    json.dump({c_["id"]: f'{c_["name"]} · {c_.get("set", "")} #{c_.get("no", "")}' for c_ in data["cards"]},   # D133: names for the studio
              open(os.path.join(split, "x", "names.json"), "w"), ensure_ascii=False)
    certs_all = (data.pop("certs", None) or {})
    by_card = {}
    for n_, l_ in (certs_all.get("certs") or {}).items():
        for cid_ in {s_[1].split("/")[0] for s_ in l_}:
            by_card.setdefault(cid_, {})[n_] = l_
    buckets = {}
    for n_, l_ in (certs_all.get("certs") or {}).items():
        buckets.setdefault(n_[-2:], {})[n_] = l_
    for b_, d_ in buckets.items():
        json.dump(d_, open(os.path.join(split, "x", "certs", f"{b_}.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    seals_dir = os.path.join(here, "..", "..", "data", "seals")       # D105: the sealed snapshots are public
    if os.path.isdir(seals_dir):
        import shutil
        os.makedirs(os.path.join(split, "sigilli"), exist_ok=True)
        for f_ in os.listdir(seals_dir):
            shutil.copy(os.path.join(seals_dir, f_), os.path.join(split, "sigilli", f_))
    data["certs_meta"] = {"names": certs_all.get("names", {}), "asof": certs_all.get("asof"), "count": len(certs_all.get("certs") or {})}
    # piano Wizard F: what the home's transparency line counts. "counted" is the engine's own number (D.n_sales, the same as
    # the footer), never a third count; excluded and fresh are summed from the cards before they move to x/cards/
    data["tally"] = dict(counted=data.get("n_sales"), excluded=sum(len(c.get("excluded") or []) for c in data["cards"]),
                         fresh=sum(len(c.get("fresh") or []) for c in data["cards"]))
    for c in data["cards"]:
        fid = c["id"].replace(":", "_").replace("/", "_")
        full = {"grades": {str(g["grade"]): g.pop("history", []) for g in c["grades"]}, "sales": c.pop("sales", []),
                "excluded": c.pop("excluded", []), "certs": by_card.get(c["id"], {}),
                "fresh": c.pop("fresh", [])}                   # D323: collected after the engine's run
        json.dump(full, open(os.path.join(split, "x", "cards", f"{fid}.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        c["lazy"] = True
        if not c.get("thumb") and c.get("img"):              # Japanese printings have one image: it serves as thumbnail too
            c["thumb"] = c["img"]
        for k, suf in (("img", ""), ("thumb", "_t")):
            v = c.get(k) or ""
            if v.startswith("data:image/"):
                ext = v[11:v.index(";")]
                open(os.path.join(split, "img", f"{fid}{suf}.{ext}"), "wb").write(base64.b64decode(v.split(",", 1)[1]))
                c[k] = f"img/{fid}{suf}.{ext}"
            elif v.startswith("file:"):                      # scripts/ja_img_out.py: the image is a file next to the catalogue
                ext = v.rsplit(".", 1)[1]
                src_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", v[5:])
                if os.path.exists(src_):
                    shutil.copyfile(src_, os.path.join(split, "img", f"{fid}{suf}.{ext}"))
                    c[k] = f"img/{fid}{suf}.{ext}"
                else:
                    c[k] = None
    for c in data.get("ja_pending") or []:                  # 21 Nov: Japanese printings still waiting for a price, same images
        v = c.get("img") or ""
        if v.startswith("file:"):
            fid = c["id"].replace(":", "_").replace("/", "_")
            ext = v.rsplit(".", 1)[1]
            src_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", v[5:])
            if os.path.exists(src_):
                shutil.copyfile(src_, os.path.join(split, "img", f"{fid}.{ext}"))
                c["img"] = f"img/{fid}.{ext}"
            else:
                c["img"] = None


def self_host_fonts(html, extra_link, folder):
    """D129: the Google Fonts stylesheets are downloaded at build time and served from our own site, so a visitor's
    browser never contacts Google (privacy). On any network error the page keeps the Google links."""
    import re as _re
    import urllib.request as _ur
    links = _re.findall(r'<link rel="stylesheet" href="(https://fonts\.googleapis\.com/css2\?[^"]+)">', html + extra_link)
    if not links:
        return html, extra_link
    ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
    try:
        css_all = ""
        os.makedirs(os.path.join(folder, "fonts"), exist_ok=True)
        for url in links:
            css = _ur.urlopen(_ur.Request(url.replace("&amp;", "&"), headers=ua), timeout=30).read().decode()
            for f in sorted(set(_re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+)\)", css))):
                name = f.split("/")[-1]
                open(os.path.join(folder, "fonts", name), "wb").write(_ur.urlopen(_ur.Request(f, headers=ua), timeout=30).read())
                css = css.replace(f, "fonts/" + name)
            css_all += css
    except Exception as e:                                        # offline build: keep Google's links
        print("font locali non disponibili:", str(e)[:80])
        return html, extra_link
    html = _re.sub(r'<link rel="preconnect" href="https://fonts\.googleapis\.com">\n?', "", html)
    html = _re.sub(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com/css2\?[^"]+">', "", html)
    open(os.path.join(folder, "fonts", "fonts.css"), "w").write(css_all.replace("url(fonts/", "url("))
    # 20 Nov 2026: the fonts swap in late ("font-display: swap"), and for a moment the page shows in the fallback fonts,
    # which looked like an old version of the site under the new one. The basic-Latin files of the fonts used on every
    # page are preloaded, so they arrive while the 7 MB page is still downloading.
    pre = []
    for block in _re.findall(r"@font-face\s*{[^}]*}", css_all):
        fam = _re.search(r"font-family:\s*'([^']+)'", block)
        src_ = _re.search(r"url\((fonts/[^)]+\.woff2)\)", block)
        if fam and src_ and fam.group(1) in PRELOAD_FONTS and "U+0000-00FF" in block and src_.group(1) not in pre:
            pre.append(src_.group(1))
    tags = "".join(f'<link rel="preload" href="{u}" as="font" type="font/woff2" crossorigin>\n' for u in pre)
    return html.replace("<style>", tags + '<link rel="stylesheet" href="fonts/fonts.css">\n<style>', 1), ""


PRELOAD_FONTS = {"Luckiest Guy", "Bricolage Grotesque", "DM Serif Display", "Anton", "Dela Gothic One"}


if split:
    src, font_link = self_host_fonts(src, font_link, split)
# D191: the three reliability stickers (prototype/character/stickers/<fresche|stimato|poco_sicuro>.png), when present
STICKERS = {}
_sd = os.path.join(here, "..", "character", "stickers")
for _k, _f in (("hi", "fresche.png"), ("mid", "stimato.png"), ("lo", "poco_sicuro.png")):
    _p = os.path.join(_sd, _f)
    if os.path.exists(_p):
        try:
            from PIL import Image
            import io as _io
            _im = Image.open(_p).convert("RGBA")
            _bb = _im.getbbox()
            if _bb:
                _im = _im.crop(_bb)
            _im.thumbnail((192, 192))
            _buf = _io.BytesIO()
            _im.save(_buf, "WEBP", quality=90)
            STICKERS[_k] = "data:image/webp;base64," + base64.b64encode(_buf.getvalue()).decode()
        except ImportError:
            STICKERS[_k] = "data:image/png;base64," + base64.b64encode(open(_p, "rb").read()).decode()
data["stickers"] = STICKERS
# D197: the Slab-Meter poses (prototype/character/slabmeter/<state>.png), when present: they replace the drawn thermometer
METER_POSES = {}
_md = os.path.join(here, "..", "character", "slabmeter")
# D203: three characters (hot, warm, cold) serve the five states; a file named after a state still wins
_FILE = {"esplode": ("esplode", "hot"), "caldo": ("caldo", "hot"), "tiepido": ("tiepido", "warm"), "freddo": ("freddo", "cold"), "gelo": ("gelo", "cold")}
for _st in ("esplode", "caldo", "tiepido", "freddo", "gelo"):
    _p = next((os.path.join(_md, f + ".png") for f in _FILE[_st] if os.path.exists(os.path.join(_md, f + ".png"))), "")
    if os.path.exists(_p):
        try:
            from PIL import Image
            import io as _io
            _im = Image.open(_p).convert("RGBA")
            _bb = _im.getbbox()
            if _bb:
                _im = _im.crop(_bb)
            if _im.height > 900:
                _im = _im.resize((round(_im.width * 900 / _im.height), 900))
            _buf = _io.BytesIO()
            _im.save(_buf, "WEBP", quality=88)
            METER_POSES[_st] = "data:image/webp;base64," + base64.b64encode(_buf.getvalue()).decode()
        except ImportError:
            METER_POSES[_st] = "data:image/png;base64," + base64.b64encode(open(_p, "rb").read()).decode()
data["meter_poses"] = METER_POSES

# Keep standalone previews self-contained. In the deployed build the browser can
# reuse identical artwork even when the daily values in index.html change.
if split and which == "real":
    import hashlib
    import re
    from pathlib import Path

    def artwork(uri):
        header, encoded = uri.split(",", 1)
        payload = base64.b64decode(encoded, validate=True)
        suffix = header.split(";")[0].split("/")[1]
        name = f"img/art-{hashlib.sha256(payload).hexdigest()[:24]}.{suffix}"
        (Path(split) / name).write_bytes(payload)
        return name

    char["svg"] = re.sub(r'data:image/(?:webp|png|jpeg);base64,[A-Za-z0-9+/=]+',
                         lambda match: artwork(match.group()), char["svg"])
    for images in (STICKERS, METER_POSES):
        for state, uri in images.items():
            images[state] = artwork(uri)
out = (src.replace("__CHAR_FONT__", font_link).replace("__STYLE__", css + "\n" + char["css"]).replace("__SLABBY_SVG__", char["svg"]).replace("__SLABBY__", js).replace("__GSAP__", gsap_js)
       .replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")))
open(os.path.join(split, "index.html") if split else os.path.join(here, "slabwise.html"), "w", encoding="utf-8").write(out)
print("slabwise.html", len(out))
