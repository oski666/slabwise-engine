"""Sales CSV for the automatic site build (GitHub Actions, D75): the committed base CSV (sales before Alt, built
from the raw archives with scripts/apify_to_csv.py) plus the Alt sales collected so far (data/raw/alt).

Usage: PYTHONPATH=. python scripts/build_sales.py data/raw/sales_base.csv data/raw/alt data/raw/sales_all.csv [data/raw/tcgcharts]
"""
import csv
import os
import sys
from time import perf_counter

_started = _last = perf_counter()


def elapsed(stage):
    global _last
    now = perf_counter()
    print(f"build_sales {stage} {now - _last:.3f}s total {now - _started:.3f}s", file=sys.stderr, flush=True)
    _last = now


from slabwise.sources.alt_merge import alt_rows
from slabwise.sources.tcgcharts_merge import tcgcharts_rows

base, alt_dir, out = sys.argv[1], sys.argv[2], sys.argv[3]
elapsed("imports")
rows = list(csv.DictReader(open(base, newline="")))
elapsed("base")
got, why, _ = alt_rows(alt_dir, {r["item_id"] for r in rows if r["venue"] == "ebay"})
elapsed("alt")
if len(sys.argv) > 4:                                 # D77: eBay sales read from tcgcharts
    tc, w2 = tcgcharts_rows(sys.argv[4], {r["item_id"] for r in rows + got if str(r["item_id"]).startswith("ebay:")},
                            [(r["card"], r["grade"], r["date"], r["price_usd"]) for r in rows + got if r["venue"] != "ebay"],
                            ja=os.environ.get("SLABWISE_JA_MARKETS") == "1")
    got += tc
    why += w2
elapsed("tcgcharts")
from slabwise.sources.auction_titles import refine_variant
n_amb = 0
for r in rows + got:                                  # D81: printings PSA keeps apart, also in sales collected before
    if r["card"] in ("base1-58/1st", "base1-58/shadowless", "base1-8/1st") and not r.get("excluded"):
        cid, bad = refine_variant(r["card"], r.get("title"))
        if bad:
            r["excluded"], n_amb = bad, n_amb + 1
        else:
            r["card"] = cid
why["variante ambigua"] += n_amb
elapsed("variants")
import json
import os
_reg = os.path.join(os.path.dirname(os.path.abspath(base)), "eccezioni", "registro.json")   # D275: Oscar's decisions
reg = {}
if os.path.exists(_reg):
    reg = json.load(open(_reg))


def apply_registry(batch):
    n_exc = 0
    for r in batch:
        d = reg.get(str(r["item_id"]))
        if d and str(r["card"]) in os.environ.get("SLABWISE_REG_IGNORE", "").split(","):   # §73 D1: the case before the hand exclusion
            continue
        if d and d.get("stato") == "esclusa" and not r.get("excluded"):
            r["excluded"], n_exc = "esclusa da Oscar: " + (d.get("motivo") or "prezzo di un'altra stampa"), n_exc + 1
        elif d and d.get("stato") == "confermata" and not r.get("excluded") and os.environ.get("SLABWISE_CONFIRMED") == "1":
            # D355: real, it counts in full; on the site only once the protocol §75 has passed
            r["confirmed"] = True
            why["vendita confermata da Oscar (D355)"] += 1
    why["eccezione confermata da Oscar"] += n_exc


if reg:
    apply_registry(rows + got)
elapsed("registry")
if os.environ.get("SLABWISE_JA_MARKETS") == "1":     # D280: SNKRDUNK and Cardova, preview branch only
    from slabwise.sources.ja_markets import ja_market_rows
    _jr, _jw = ja_market_rows(os.path.dirname(os.path.abspath(base)), os.path.join("data", "fx_jpy.json"))
    import datetime as _dt                            # D302: SNKRDUNK from tcgcharts and ours, no double counting:
    _wk = lambda r: (r["card"], int(r["grade"]), _dt.date.fromisoformat(r["date"][:10]).isocalendar()[:2])
    _n_tc, _n_own = {}, {}                            # per card x grade x week the source with more trades is kept
    for r in got:
        if str(r["item_id"]).startswith("tc-snkrdunk:"):
            _n_tc[_wk(r)] = _n_tc.get(_wk(r), 0) + 1
    for r in _jr:
        if r["venue"] == "snkrdunk_fixed":
            _n_own[_wk(r)] = _n_own.get(_wk(r), 0) + 1
    _drop_own = {k for k, n in _n_own.items() if _n_tc.get(k, 0) >= n}
    _drop_tc = {k for k, n in _n_tc.items() if _n_own.get(k, 0) > n}
    _jw["SNKRDUNK: nostri scambi lasciati a tcgcharts"] += sum(n for k, n in _n_own.items() if k in _drop_own)
    _jw["SNKRDUNK: scambi di tcgcharts lasciati ai nostri"] += sum(n for k, n in _n_tc.items() if k in _drop_tc)
    got = [r for r in got if not (str(r["item_id"]).startswith("tc-snkrdunk:") and _wk(r) in _drop_tc)]
    _jr = [r for r in _jr if not (r["venue"] == "snkrdunk_fixed" and _wk(r) in _drop_own)]
    if reg:
        apply_registry(_jr)
    got += _jr
    why += _jw
elapsed("ja")
if os.environ.get("SLABWISE_S73") == "1":           # protocol §73 A and D(2) (D350): measured first, then adopted
    from slabwise.sources.suspects73 import apply73
    why += apply73(rows + got)
elapsed("s73")
if os.environ.get("SLABWISE_D407_QUARANTINE") == "1":
    from slabwise.sources.print_conflicts import quarantine
    why += quarantine(rows, reg)
    why += quarantine(got, reg)
elapsed("quarantine")
fields = ["item_id", "date", "card", "grade", "price_usd", "venue", "cert", "best_offer_hidden", "title", "excluded", "confirmed"]
with open(out, "w", newline="") as fh:
    wr = csv.DictWriter(fh, fieldnames=fields)
    wr.writeheader()
    wr.writerows(rows + got)
elapsed("csv")
print(f"{len(rows)} vendite di base + {len(got)} da Alt e tcgcharts -> {out}")
for k, v in why.most_common():
    print(f"  {k}: {v}")
from slabwise import radar                            # D384: the sales that name no card of the catalogue, for the radar
_rp = os.environ.get("SLABWISE_RADAR_OUT", "data/raw/radar/non_assegnate.csv.gz")
print(f"radar: {radar.write(_rp)} vendite PSA 7-10 senza carta del catalogo -> {_rp}", dict(radar.counts()))

elapsed("radar")
