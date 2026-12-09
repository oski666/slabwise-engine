"""Visitors' reports ("Segnala un problema", D374) from the requests KV to the review of the private repository.

Reads the keys "seg:*" of the KV through the Cloudflare API (CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID), opens one
issue in oski666/slabwise-data with label "segnalazioni" listing them (card, grade, kind, text, the sale pointed at and
the link to the card), then deletes the keys it wrote. If the issue cannot be opened, nothing is deleted: the next run
tries again. A report removes nothing from the values (P8): what to exclude goes through the suspects review (D275).

  python scripts/segnalazioni.py [--dry]
"""
import datetime
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

REPO = "oski666/slabwise-data"
LABEL = "segnalazioni"
SITE = "https://slabwise.pages.dev"
KIND = {"altra_carta": "vendita di un'altra carta o di un altro voto", "prezzo": "prezzo strano",
        "immagine": "immagine o nome sbagliato", "altro": "altro"}


def cf(path, method="GET", raw=False):
    acc, tok = os.environ["CLOUDFLARE_ACCOUNT_ID"], os.environ["CLOUDFLARE_API_TOKEN"]
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/storage/kv/namespaces{path}",
                                 method=method, headers={"Authorization": f"Bearer {tok}"})
    body = urllib.request.urlopen(req, timeout=30).read()
    return body.decode() if raw else json.loads(body)


def reports():
    """(namespace id, key, report) for every "seg:" key, in every namespace the token can read."""
    out = []
    for ns in cf("?per_page=100")["result"]:
        cursor = ""
        while True:
            r = cf(f"/{ns['id']}/keys?prefix=seg:&limit=1000" + (f"&cursor={cursor}" if cursor else ""))
            for k in r["result"]:
                try:
                    out.append((ns["id"], k["name"], json.loads(cf(f"/{ns['id']}/values/{urllib.parse.quote(k['name'], safe='')}", raw=True))))
                except (ValueError, OSError):
                    continue
            cursor = (r.get("result_info") or {}).get("cursor")
            if not cursor:
                break
    return out


def body(items):
    L = [f"{len(items)} segnalazioni dei visitatori dalla pagina della carta (D374). Una segnalazione non toglie niente dal "
         "calcolo: le vendite da escludere passano dalla revisione delle sospette (D275). Chiudi la issue quando le hai viste.", ""]
    for k, (_, _, r) in enumerate(sorted(items, key=lambda x: x[2].get("at", "")), 1):
        sale = ""
        if r.get("sale"):
            p = (r["sale"].split("|") + [""] * 5)[:5]
            sale = f"\n- Vendita indicata: {p[0][:10]} · PSA {p[1]} · ${p[2]} · {p[3] or '—'}" + (f" · cert {p[4]}" if p[4] else "")
        L += [f"### {k}. `{r.get('card')}` · PSA {r.get('grade') or '—'} · {KIND.get(r.get('kind'), r.get('kind'))}",
              f"- {r.get('at', '')[:16].replace('T', ' ')} UTC · [scheda]({SITE}/#c-{r.get('card')})" + sale,
              f"- Testo: {r['text']}" if r.get("text") else "- Testo: —", ""]
    return "\n".join(L)


def main():
    if not os.environ.get("CLOUDFLARE_API_TOKEN"):
        print("segnalazioni: manca il token di Cloudflare")
        return
    try:
        items = reports()
    except Exception as e:                                  # the token may not read KV: say so, never fail the job
        print("segnalazioni: KV non leggibile con questo token:", str(e)[:160])
        return
    print(f"segnalazioni nella KV: {len(items)}")
    if not items or "--dry" in sys.argv:
        for _, _, r in items:
            print(" ", r)
        return
    gh = lambda *a, inp=None: subprocess.run(["gh", *a], check=True, capture_output=True, text=True, input=inp).stdout  # noqa: E731
    try:
        try:
            gh("api", f"repos/{REPO}/labels", "-f", f"name={LABEL}", "-f", "color=FBCA04", "-f", "description=Segnalazioni dei visitatori (D374)")
        except subprocess.CalledProcessError:
            pass                                              # the label exists already
        req = dict(title=f"Segnalazioni dei visitatori · {datetime.date.today().isoformat()} · {len(items)}", body=body(items), labels=[LABEL])
        print(json.loads(gh("api", f"repos/{REPO}/issues", "--input", "-", inp=json.dumps(req)))["html_url"])
    except subprocess.CalledProcessError as e:
        print("segnalazioni: issue non aperta, le lascio nella KV:", (e.stderr or "")[:200])
        return
    for ns, key, _ in items:
        try:
            cf(f"/{ns}/values/{urllib.parse.quote(key, safe='')}", method="DELETE")
        except OSError as e:
            print("  non cancellata", key, str(e)[:80])
    print(f"segnalazioni portate nella revisione e cancellate dalla KV: {len(items)}")


if __name__ == "__main__":
    main()
