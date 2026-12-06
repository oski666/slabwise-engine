// Full tcgcharts sale history of some cards (D80, D123), run INSIDE the owner's logged-in tcgcharts tab: the token never
// leaves the page. Usage (by Claude, through the browser pane): set TODO = [[card id, tcgcharts id, card type], ...] (card
// type "base" if left out; "variant" for a 1st Edition or Shadowless page, D320) and DB, run,
// poll window.SWH; then export with the second snippet and merge with scripts/tc_history_merge.py.
// One request every 1.75 seconds (permission from tcgcharts, 27 Oct 2026; faster since 17 Nov, D321, D333). Progress survives a reload (IndexedDB).
const TODO = [];
const DB = "swhist";
const KEYS = ["platform", "sale_id", "title", "grading_service", "grade", "price_cents", "sold_date", "source",
              "is_excluded", "exclusion_reason", "payment_pending", "payment_held"];
const auth = () => ({authorization: "Bearer " + localStorage.getItem("auth_token")});
const db = await new Promise((ok, ko) => { const r = indexedDB.open(DB, 1); r.onupgradeneeded = () => r.result.createObjectStore("done"); r.onsuccess = () => ok(r.result); r.onerror = ko; });
const get = k => new Promise(ok => { const r = db.transaction("done").objectStore("done").get(k); r.onsuccess = () => ok(r.result); });
const put = (k, v) => new Promise(ok => { const t = db.transaction("done", "readwrite"); t.objectStore("done").put(v, k); t.oncomplete = ok; });
window.SWH = {state: "running", done: 0, total: TODO.length * 4, rows: 0, err: [], started: Date.now()};
(async () => {
  for (const [cid, tc, type] of TODO) for (const g of [10, 9, 8, 7]) {
    const k = cid + "|" + g;
    if (await get(k)) { SWH.done++; continue; }
    let ok = false;
    for (let attempt = 0; attempt < 30 && !ok; attempt++) {      // D315: a sleeping PC or a tcgcharts error is retried
      const out = [];
      try {
        for (let page = 1; ; page++) {
          const q = new URLSearchParams({cardId: tc, cardType: type || "base", sort: "sold_date", order: "DESC", page, limit: 100, company: "PSA", grade: g});
          const r = await fetch("/api/card-sales?" + q, {headers: auth()});
          if (!r.ok) throw new Error(r.status);
          const d = (await r.json()).data;
          if (d.gate && d.gate.locked && d.gate.reason === "signup") {   // 27 Nov: the owner's session expired: stop, he signs in again
            SWH.state = "login"; throw new Error("login");
          }
          if (d.gate && d.gate.locked) {             // D345, 24 Nov: daily limit of the account: never store a 90-day view, wait for the reset
            SWH.state = "paused"; SWH.resume = Date.now() + ((d.gate.resets_in_hours || 1) * 3600 + 900) * 1000;
            await new Promise(z => setTimeout(z, SWH.resume - Date.now())); SWH.state = "running"; throw new Error("limit");
          }
          for (const s of d.sales) { const o = {card: cid, tc_grade: g}; for (const x of KEYS) o[x] = s[x] ?? null; out.push(o); }
          await new Promise(z => setTimeout(z, 1750));
          if (!d.pagination.has_next) break;
        }
        await put(k, out); SWH.done++; SWH.rows += out.length; ok = true;
      } catch (e) { SWH.last_err = k + " " + e.message; if (e.message === "login") return; await new Promise(z => setTimeout(z, 60000)); }
    }
    if (!ok) SWH.err.push(k);
  }
  SWH.state = "finished";
})();

/* export (second snippet): every stored card/grade as one JSON file. Through the site (D368; load
   scripts/browser/consegna.js first): build `all` as below, then await swConsegna(all, "hist") and fetch it with
   python scripts/consegna_ritira.py <sha> <total> <out.json>. Fallback, download into the owner's Downloads:
const all = await new Promise(ok => { const out = []; const c = db.transaction("done").objectStore("done").openCursor();
  c.onsuccess = e => { const k = e.target.result; if (k) { out.push(...k.value); k.continue(); } else ok(out); }; });
const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(all)], {type: "application/json"}));
a.download = "slabwise_hist.json"; document.body.appendChild(a); a.click(); a.remove();
*/
