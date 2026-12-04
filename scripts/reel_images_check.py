"""Reel Studio: every scene of every reel shows its cards, loaded and inside the frame (Oscar, 4 Dec 2026: "ogni reel abbia
immagini delle carte, e le mostri correttamente SEMPRE nelle sequenze in cui sono inserite").

Usage: build the studio into a folder (python social/reel-studio/build.py <folder>), copy studio.html there as index.html,
serve it on localhost:8765 (python -m http.server 8765), then: python scripts/reel_images_check.py studio,poster,slabwise,retro,notizia 4
Opens N ideas per format and every story of the week in each style, plays every scene and reports the scenes with no
picture, a broken picture or a picture outside the frame. Card images come from the published site (/img/).
"""
import asyncio, json, sys, collections
from playwright.async_api import async_playwright
STYLES = sys.argv[1].split(",")
PER = int(sys.argv[2])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width":1300,"height":1000})
        errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        cache={}
        async def img(route):
            u=route.request.url; path=u.split("8765",1)[1]
            try:
                if path not in cache:
                    r = await pg.request.get("https://slabwise.pages.dev"+path); cache[path]=(r.status, await r.body(), r.headers.get("content-type","image/webp"))
                st,body,ct=cache[path]
                await route.fulfill(status=st, body=body, headers={"content-type": ct})
            except Exception:
                await route.abort()
        await pg.route("**/img/**", img)
        await pg.goto("http://localhost:8765/index.html"); await pg.wait_for_timeout(2500)
        ideas = await pg.evaluate("IDEAS.ideas.map(i=>({id:i.id,f:i.format}))")
        byf = collections.defaultdict(list)
        for i in ideas: byf[i["f"]].append(i["id"])
        pick = [x for f in byf for x in byf[f][:PER]]
        stories = await pg.evaluate("(REELS.stories||[]).length")
        bad = []
        n_sc = 0
        for style in STYLES:
            await pg.evaluate(f"ISTYLE='{style}'")
            targets = [("idea", x) for x in pick] + [("story", k) for k in range(stories)]
            for kind, x in targets:
                if kind == "idea":
                    await pg.evaluate("id=>{const i=IDEAS.ideas.find(j=>j.id===id);i.check=false;iOpen(id)}", x)
                else:
                    await pg.evaluate("k=>{REELS.stories[k].check=false;sOpen(k)}", x)
                await pg.evaluate("clearTimeout(STM)")
                n = await pg.evaluate("document.querySelectorAll('#story .sx').length")
                for s_i in range(n):
                    await pg.evaluate(f"sPlay({s_i});clearTimeout(STM)")
                    await pg.wait_for_timeout(120)
                    info = await pg.evaluate("""async()=>{const sx=document.querySelectorAll('#story .sx')[SI];
                      const ims=[...sx.querySelectorAll('img')];
                      await Promise.all(ims.map(im=>im.complete?1:new Promise(r=>{im.onload=im.onerror=r;setTimeout(r,8000)})));
                      const sc=SCUR.scenes[SI];
                      const refs=[sc.card,...(sc.items||[]).map(x=>x.card),sc.a&&sc.a.card,sc.b&&sc.b.card].filter(Boolean);
                      const broken=ims.filter(im=>!im.naturalWidth||im.style.visibility==='hidden').map(im=>im.getAttribute('src'));
                      const outside=ims.filter(im=>{const r=im.getBoundingClientRect(),v=document.querySelector('#vp').getBoundingClientRect();return r.bottom<v.top||r.top>v.bottom||r.right<v.left||r.left>v.right}).length;
                      return {t:sc.t, n:ims.length, refs:refs.length, broken, outside}}""")
                    n_sc += 1
                    if info["n"] == 0 or info["broken"] or info["outside"] or (info["refs"] and info["n"] == 0):
                        bad.append((style, kind, x, s_i, info))
        print("scene controllate:", n_sc, "problemi:", len(bad))
        c = collections.Counter((b_[1], b_[4]["t"], "senza img" if b_[4]["n"]==0 else "rotta" if b_[4]["broken"] else "fuori") for b_ in bad)
        print(c.most_common(20))
        for x in bad[:12]: print(x)
        print("errori pagina:", errs[:5])
        await b.close()
asyncio.run(main())
