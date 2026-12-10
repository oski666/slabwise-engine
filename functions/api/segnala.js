// "Segnala un problema" (D374, scheda 2026-12-segnalazioni-paniere). A visitor's report on a card page goes to the
// requests KV (binding REQUESTS) under "seg:<time>:<rand>": card, grade, sale, kind, text, date. No IP address is
// kept: the per-hour limit (10) counts keys named after a hash of the connection and the hour, which expire with the hour; the
// in-memory limit of lib/cf_limit.js slows bursts first. scripts/segnalazioni.py moves them to the review issue of
// the private repository (D275) every day and deletes them. A report removes nothing from the values (P8).
import {limited} from "../../lib/cf_limit.js";

const KINDS = new Set(["altra_carta", "prezzo", "immagine", "altro"]);
const json = (body, status = 200) => new Response(JSON.stringify(body), {
  status, headers: {"content-type": "application/json; charset=utf-8", "cache-control": "no-store"},
});

export async function onRequestPost({request, env}) {
  if (!env.REQUESTS) return json({ok: false, error: "inactive"}, 503);
  if (await limited(request, 10, 3600000)) return json({ok: false, error: "limit"}, 429);
  let b;
  try { b = await request.json(); } catch { return json({ok: false, error: "bad_json"}, 400); }
  const card = String(b.card || "").trim().slice(0, 80);
  const kind = String(b.kind || "");
  if (!/^[a-z0-9:._\/-]{2,80}$/i.test(card) || !KINDS.has(kind)) return json({ok: false, error: "bad_input"}, 400);
  const grade = b.grade == null || b.grade === "" ? null : Number(b.grade);
  if (grade != null && !(grade >= 1 && grade <= 10)) return json({ok: false, error: "bad_grade"}, 400);
  const sale = b.sale ? String(b.sale).slice(0, 80) : null;
  const text = String(b.text || "").replace(/\s+/g, " ").trim().slice(0, 300);
  const hour = new Date().toISOString().slice(0, 13);
  const ip = request.headers.get("cf-connecting-ip") || "";
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("seg|" + ip + "|" + hour));
  const tag = "segip:" + [...new Uint8Array(d)].slice(0, 12).map(x => x.toString(16).padStart(2, "0")).join("") + ":";
  // one key per report, counted with list(): a read-modify-write counter does not work on KV, whose reads (and
  // missing keys) are cached for up to a minute where they were read (seen on 10/12: 11 of 11 went through)
  const used = (await env.REQUESTS.list({prefix: tag, limit: 20})).keys.length;
  if (used >= 10) return json({ok: false, error: "limit"}, 429);
  const at = new Date().toISOString();
  await env.REQUESTS.put(tag + at, "1", {expirationTtl: 3600});
  await env.REQUESTS.put(`seg:${at}:${Math.random().toString(36).slice(2, 8)}`,
    JSON.stringify({at, card, grade, sale, kind, text}), {expirationTtl: 90 * 86400});
  return json({ok: true});
}
