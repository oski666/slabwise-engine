"""RWND (spec 2026-12-rwnd): the page at 7 widths, in Italian and English. Every text drawn on the 1080x1920 canvas must
stay inside it, no button may be cut, no page error. Serve a folder with rwnd.html and studio-img/rwnd.json on :8766 first.

  python scripts/check_rwnd_widths.py
"""
import asyncio, json
from playwright.async_api import async_playwright
PATCH = """
window.__ov = []; window.__n = 0;
const of = CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText = function(t, x, y, mw) {
  window.__n++;
  const m = this.measureText(t); const tr = this.getTransform();
  let w = (mw && m.width > mw) ? mw : m.width;
  let l = this.textAlign === 'center' ? x - w/2 : (this.textAlign === 'right' || this.textAlign === 'end') ? x - w : x;
  const L = tr.a * l + tr.e, R = tr.a * (l + w) + tr.e;
  if (this.canvas.width === 1080 && (L < 2 || R > 1078)) window.__ov.push([String(t).slice(0,60), Math.round(L), Math.round(R)]);
  return of.call(this, t, x, y, mw);
};
"""
WIDTHS=[320,360,390,414,768,1024,1440]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        out={}
        for lang in ("it","en"):
            for w in WIDTHS:
                ctx=await b.new_context(viewport={"width":w,"height":max(640,int(w*1.9)) if w<800 else 900})
                await ctx.add_init_script(PATCH); pg=await ctx.new_page()
                errs=[]; pg.on("pageerror",lambda e: errs.append(str(e)))
                await pg.goto(f"http://localhost:8766/rwnd.html?lang={lang}",wait_until="load"); await pg.wait_for_timeout(2500)
                n_screens = await pg.evaluate("typeof S!=='undefined' ? S.length : -1")
                for k in range(max(n_screens,1)):
                    await pg.evaluate(f"show({k})"); await pg.wait_for_timeout(500)
                stage=await pg.evaluate("(()=>{const r=document.getElementById('stage').getBoundingClientRect();return [r.left,r.right,r.top,r.bottom,innerWidth,innerHeight]})()")
                chrome=await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&(b.scrollWidth>b.clientWidth+1||b.getBoundingClientRect().right>innerWidth+1)).map(b=>b.textContent)")
                ov=await pg.evaluate("window.__ov"); n=await pg.evaluate("window.__n")
                out[f"{lang}-{w}"]=dict(screens=n_screens,texts=n,overflow=ov[:6],stage=[round(x) for x in stage],buttons_cut=chrome,errors=errs[:2])
                if w in (390,1440): await pg.screenshot(path=ff"/tmp/rwnd_{lang}{w}.png")
                await ctx.close()
        await b.close()
        for k,v in out.items(): print(k, v)
asyncio.run(main())
