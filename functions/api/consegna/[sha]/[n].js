// Delivery of browser exports (D368). The reading page (built-in browser, GemRate or tcgcharts tab) POSTs the gzip
// export in pieces to /api/consegna/<sha256 of the whole gzip>/<piece>?name=<gemcards|gemtrend|hist>&total=<k>;
// the session reads the hash in the page, GETs the pieces, checks the hash and DELETEs them. KV binding REQUESTS,
// keys "cons:<sha>:<n>", 24 hours. No key: without the exact hash nothing can be read and there is no listing.
const NAMES = new Set(["gemcards", "gemsets", "gemtrend", "hist"]);   // gemsets: the set pages (11 Dec 2026)
const ORIGINS = new Set(["https://www.gemrate.com", "https://gemrate.com", "https://tcgcharts.com", "https://www.tcgcharts.com"]);
const MAX_PIECE = 20 * 1024 * 1024 + 1024, MAX_TOTAL = 60, PER_DAY = 80, TTL = 86400;

function cors(request) {
  const o = request.headers.get("origin") || "";
  return ORIGINS.has(o) ? {"access-control-allow-origin": o, "vary": "origin"} : {};
}
const json = (request, body, status = 200) => new Response(JSON.stringify(body), {
  status, headers: {"content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...cors(request)},
});

function parse(params, url) {
  const sha = String(params.sha || "").toLowerCase();
  const n = Number(params.n);
  if (!/^[0-9a-f]{64}$/.test(sha) || !Number.isInteger(n) || n < 0 || n >= MAX_TOTAL) return null;
  return {sha, n, key: `cons:${sha}:${n}`, name: url.searchParams.get("name") || "", total: Number(url.searchParams.get("total"))};
}

export async function onRequestOptions({request}) {
  return new Response(null, {status: 204, headers: {...cors(request), "access-control-allow-methods": "POST",
    "access-control-max-age": "86400"}});
}

export async function onRequestPost({request, env, params}) {
  if (!env.REQUESTS) return json(request, {ok: false, error: "inactive"}, 503);
  const p = parse(params, new URL(request.url));
  if (!p || !NAMES.has(p.name) || !Number.isInteger(p.total) || p.total < 1 || p.total > MAX_TOTAL || p.n >= p.total)
    return json(request, {ok: false, error: "bad_request"}, 400);
  if (await env.REQUESTS.get(p.key, "arrayBuffer")) return json(request, {ok: true, already: true});
  const day = new Date().toISOString().slice(0, 10);
  const ip = request.headers.get("cf-connecting-ip") || "";
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("consegna|" + ip + "|" + day));
  const tag = "consip:" + [...new Uint8Array(digest)].slice(0, 12).map(b => b.toString(16).padStart(2, "0")).join("");
  const used = +(await env.REQUESTS.get(tag) || 0);
  if (used >= PER_DAY) return json(request, {ok: false, error: "limit"}, 429);
  const body = await request.arrayBuffer();
  if (!body.byteLength || body.byteLength > MAX_PIECE) return json(request, {ok: false, error: "size"}, 413);
  await env.REQUESTS.put(tag, String(used + 1), {expirationTtl: TTL});
  await env.REQUESTS.put(p.key, body, {expirationTtl: TTL, metadata: {name: p.name, total: p.total, bytes: body.byteLength}});
  return json(request, {ok: true, bytes: body.byteLength});
}

export async function onRequestGet({request, env, params}) {
  if (!env.REQUESTS) return json(request, {ok: false, error: "inactive"}, 503);
  const p = parse(params, new URL(request.url));
  if (!p) return json(request, {ok: false, error: "bad_request"}, 400);
  const v = await env.REQUESTS.get(p.key, "arrayBuffer");
  if (!v) return json(request, {ok: false, error: "not_found"}, 404);
  return new Response(v, {headers: {"content-type": "application/octet-stream", "cache-control": "no-store"}});
}

export async function onRequestDelete({request, env, params}) {
  if (!env.REQUESTS) return json(request, {ok: false, error: "inactive"}, 503);
  const p = parse(params, new URL(request.url));
  if (!p) return json(request, {ok: false, error: "bad_request"}, 400);
  await env.REQUESTS.delete(p.key);
  return json(request, {ok: true});
}
