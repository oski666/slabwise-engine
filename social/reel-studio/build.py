"""Build social/reel-studio/studio.html (Slabwise Reels) with the high-res TCGdex card images."""
import base64
import json
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
data = os.path.join(here, "..", "..", "prototype", "data")
src = open(os.path.join(here, "src", "reel3.html")).read()
img = {}
for _f in sorted(__import__("glob").glob(os.path.join(data, "hires_*.json"))) + [os.path.join(data, "hires.json")]:   # 18 Dec 2026: frozen shards plus hires.json
    img.update(json.load(open(_f)))
_meta_p = os.path.join(data, "cards_meta.json")                  # D369: bases kept only for their variants
cards = {c["id"]: c for c in (json.load(open(_meta_p)) if os.path.exists(_meta_p) else [])}
cards.update({c["id"]: c for c in json.load(open(os.path.join(data, "cards.json")))})
meta = {k: {"n": cards[k]["n"], "set": cards[k]["set"],
            "no": f'{cards[k]["no"]}/{cards[k]["tot"]}' if cards[k].get("tot") else cards[k]["no"]} for k in img if k in cards}
# real values of the site (P14: the reels say they are real only when they come from here), in euros
real = {}
try:
    r = json.load(open(os.path.join(data, "real.json")))
    eur = r["eur_rate"]
    for c in r["cards"]:
        if c["id"] not in img:
            continue
        gs = {}
        for g in c["grades"]:
            if not g.get("value") or not g.get("sales_all") or g.get("off"):      # D66, D98
                continue
            hist = []                       # D104: the weekly history comes from /api/card when the studio loads a card
            gs[str(g["grade"])] = dict(v=round(g["value"] * eur, 2), ch90=g.get("ch90"), s90=g.get("sales90"), pop=g.get("pop"), hist=hist, tier=g.get("tier"))
        if gs:
            real[c["id"]] = dict(asof=r.get("asof") or r.get("date"), grades=gs, eur=eur)
except (OSError, KeyError, ValueError):
    pass
# D347: the stories of the week for the reels, with the site image of every card they show
reels, reel_img = [], {}
try:
    r = json.load(open(os.path.join(data, "real.json")))
    reels = (r.get("pulse") or {}).get("reels") or []
    by = {c["id"]: c for c in r["cards"]}

    def _v10(c):
        g = next((g for g in c["grades"] if g["grade"] == 10), None)
        return g["value"] if g and g.get("value") and g.get("sales_all") and not g.get("off") and not g.get("alert") else 0
    for st in reels:                    # a story with no card of its own (the PSA 10 share of an era) shows the era's top PSA 10
        if not st.get("cards") and st.get("era"):
            face = max((c for c in r["cards"] if c.get("series") == st["era"] and c.get("lang") == "en" and c.get("img")), key=_v10, default=None)
            if face and _v10(face):
                st["cards"] = [face["id"]]
    for st in reels:
        for sc in st.get("scenes", []):
            for k in [x.get("card") for x in [sc, sc.get("a") or {}, sc.get("b") or {}] + list(sc.get("items") or [])] + list(st.get("cards") or []):
                if k and k in by and by[k].get("img"):
                    im = by[k]["img"]           # 4 Dec 2026: the site's own image file, as prototype/v7/build.py --split writes it
                    fid = k.replace(":", "_").replace("/", "_")
                    ext = im[11:im.index(";")] if im.startswith("data:image/") else im.rsplit(".", 1)[1] if im.startswith(("file:", "img/")) else None
                    reel_img[k] = f"/img/{fid}.{ext}" if ext else im
    reels = dict(asof=r.get("asof"), eur_date=r.get("eur_rate_date"), stories=reels)
except (OSError, KeyError, ValueError):
    reels = dict(stories=[])
# spec 2026-12-reel-storie: the ideas of the day, with the site's own image of every card they show (the same files
# prototype/v7/build.py --split writes to img/). Written next to the studio only in the site build.
ideas = None
try:
    r = json.load(open(os.path.join(data, "real.json")))
    ideas = r.get("reel_ideas")
    if ideas:
        by = {c["id"]: c for c in r["cards"]}
        pics = {}
        for i in ideas["ideas"]:
            for k in i["cards"] + [it.get("card") for sc in i["scenes"] for it in (sc.get("items") or []) + [sc.get("a") or {}, sc.get("b") or {}, sc]]:
                c = by.get(k) if k else None
                if not c or k in pics:
                    continue
                fid = k.replace(":", "_").replace("/", "_")
                for key, suf in (("img", ""), ("thumb", "_t")):
                    v = c.get(key) or (c.get("img") if key == "thumb" else "") or ""
                    ext = v[11:v.index(";")] if v.startswith("data:image/") else v.rsplit(".", 1)[1] if v.startswith("file:") else None
                    if ext:
                        pics.setdefault(k, {})[key] = f"/img/{fid}{suf if key == 'img' or c.get('thumb') else ''}.{ext}"
                if k in pics:
                    pics[k]["name"] = c["name"] + (" giapponese" if c.get("lang") == "ja" else "")
                    pics[k]["set"] = c.get("set")
        ideas["pics"] = pics
        ideas["eur_date"] = r.get("eur_rate_date")
        # Oscar, 4 Dec 2026: every reel shows its cards. An idea with a card that has no picture is dropped here.
        from_engine = len(ideas["ideas"])

        def _shown(i):
            out = set(i["cards"])
            for sc in i["scenes"]:
                for x in [sc] + list(sc.get("items") or []) + [sc.get("a") or {}, sc.get("b") or {}]:
                    if isinstance(x, dict) and x.get("card"):
                        out.add(x["card"])
            return out
        ideas["ideas"] = [i for i in ideas["ideas"] if _shown(i) and all((pics.get(k) or {}).get("img") for k in _shown(i))]
        ideas["n"] = len(ideas["ideas"])
        print(f"idee senza immagini tolte: {from_engine - ideas['n']}")
except Exception as e:                      # the ideas never stop the studio's build
    print("idee per i reel non lette:", e)
    ideas = None
# With an output folder (the site build), the images become separate files next to the page:
# Cloudflare Pages refuses files over 25 MiB and the inlined images passed that on 8 Nov 2026.
if len(sys.argv) > 1:
    folder = os.path.join(sys.argv[1], "studio-img")
    os.makedirs(folder, exist_ok=True)
    urls = {}
    for k, uri in img.items():
        head, b64 = uri.split(",", 1)
        ext = head.split("/")[1].split(";")[0]
        name = "".join(ch if ch.isalnum() or ch in "-." else "_" for ch in k) + "." + ext
        open(os.path.join(folder, name), "wb").write(base64.b64decode(b64))
        urls[k] = "/studio-img/" + name        # the page is served at /studio, and /x/ is closed (functions/x)
    img = urls
    if ideas:
        json.dump(ideas, open(os.path.join(folder, "ideas.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        print("idee per i reel:", ideas["n"], "→ /studio-img/ideas.json")
    # RWND (D356): the year's numbers (slabwise/rwnd.py, in real.json) and Slabby's poses, for /studio/rwnd
    try:
        rw = json.load(open(os.path.join(data, "real.json"))).get("rwnd")
        if rw:
            json.dump(rw, open(os.path.join(folder, "rwnd.json"), "w"), ensure_ascii=False, separators=(",", ":"))
            from PIL import Image
            for pose in ("bliss", "shock", "smug", "laugh", "run", "drool", "teacher", "peek"):
                im = Image.open(os.path.join(here, "..", "..", "prototype", "character", "slabby", pose + ".png"))
                im.thumbnail((600, 600))
                im.save(os.path.join(folder, f"slabby-{pose}.png"), optimize=True)
            print("RWND:", len(rw), "voci → /studio-img/rwnd.json")
    except Exception as e:                  # RWND never stops the studio's build
        print("RWND non scritto:", e)
out = (src.replace("__IMG__", json.dumps(img)).replace("__META__", json.dumps(meta, ensure_ascii=False))
       .replace("__REAL__", json.dumps(real, ensure_ascii=False))
       .replace("__REELS__", json.dumps(reels, ensure_ascii=False)).replace("__REELIMG__", json.dumps(reel_img)))
open(os.path.join(here, "studio.html"), "w").write(out)
print("studio.html", len(out))
