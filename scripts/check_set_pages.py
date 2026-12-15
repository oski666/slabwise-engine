# 15 Dec 2026: every set page of the live site at 1280 and 390 px (spec 2026-12-pagine-set): name, card table, no page error, no source name (D108). Needs playwright and Chrome.
import asyncio, json, re, sys, time
from playwright.async_api import async_playwright
SRC = re.compile(r"tcgcharts|pricecharting|ebay|goldin|fanatics|snkrdunk|cardova|gemrate|alt\.xyz|\bpsa ?api", re.I)
async def run(width):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": width, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto("https://slabwise.pages.dev/", timeout=120000)
        await pg.wait_for_function("typeof D !== 'undefined' && D && D.cards && D.cards.length > 100", timeout=120000)
        names = await pg.evaluate("[...new Set(D.cards.map(c => LIST_KIND.set[1](c)))].filter(Boolean)")
        bad, t0 = [], time.time()
        for k_, n in enumerate(names):
            if k_ % 20 == 0: print(width, k_, len(names), round(time.time() - t0), flush=True)
            r = await pg.evaluate("""async (n) => {
                location.hash = '#elenco-set-' + encodeURIComponent(n);
                await new Promise(r => setTimeout(r, 150));
                const m = document.querySelector('main') || document.body, t = m.innerText;
                const list = D.cards.filter(c => LIST_KIND.set[1](c) === n);
                return {ok: t.includes(n), rows: m.querySelectorAll('table.cards tbody tr').length, n_cards: list.length, text: t.slice(0, 20000)};
            }""", n)
            src = SRC.findall(r["text"])
            if not r["ok"] or r["rows"] == 0 or src:
                bad.append(dict(n=n, ok=r["ok"], rows=r["rows"], n_cards=r["n_cards"], src=list(set(src))[:3]))
        await b.close()
        return len(names), bad, errs, round(time.time() - t0)
for w in (1280, 390):
    n, bad, errs, s = asyncio.run(run(w))
    print(w, "set:", n, "secondi:", s, "problemi:", len(bad), bad[:10], "errori pagina:", errs[:5], flush=True)
