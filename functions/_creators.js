// D256, D408: invite codes of the creators, as SHA-256 fingerprints (never the codes). A fingerprint only checks a code
// typed in: what opens the studio afterwards is a pass signed with the Cloudflare Pages secret CREATOR_SECRET, so
// nothing written in this repository opens it. Without that secret the invites stay closed. More can be added without a commit in the
// Cloudflare Pages secret CREATOR_CODES (fingerprints separated by commas). Make one: printf %s CODE | sha256sum
export const CREATOR_HASHES = [
  "62d4537ca3a564875762d048ba22bb32a489d4849c0699f62f698e805084df4a",   // beta code 1 of 9 Dec 2026 (given to Oscar in chat, 12 random characters)
  "eb068f7f67a861a3250692b119da07ba5a0da5653951b7c161774ed948400e26",   // beta code 2 of 9 Dec 2026 (given to Oscar in chat, 12 random characters)
  "e0496432bad99d2a78f3df1a52773a19a4159133382a3cc4162db4745a36be73",   // beta code 3 of 9 Dec 2026 (given to Oscar in chat, 12 random characters)
  "c7048751d79cb238dbe3e427577c284c70e1a15fd289d033378ad88d8d74d3aa",   // beta code 4 of 9 Dec 2026 (given to Oscar in chat, 12 random characters)
  "1d31f277801ab21e25ce8cad61fd409c083303db5fc11e7381675c6576c6c067",   // beta code 5 of 9 Dec 2026 (given to Oscar in chat, 12 random characters)
];

export async function sha256(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
}

export function knownHashes(env) {
  return new Set([...CREATOR_HASHES, ...String(env.CREATOR_CODES || "").split(",").map(s => s.trim().toLowerCase()).filter(Boolean)]);
}

const cookie = (request, name) => (request.headers.get("cookie") || "").split(/;\s*/).map(c => c.split("=")).find(([k]) => k === name)?.[1];

const PASS_DAYS = 365;
const hex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
const key = (secret, use) => crypto.subtle.importKey("raw", new TextEncoder().encode(secret), {name: "HMAC", hash: "SHA-256"}, false, [use]);
export const canInvite = env => String(env.CREATOR_SECRET || "").length >= 32;

// the pass of a creator: <fingerprint>.<expiry, seconds>.<signature>
export async function signPass(env, hash, now = Date.now()) {
  if (!canInvite(env)) return null;
  const body = `${hash}.${Math.floor(now / 1000) + PASS_DAYS * 86400}`;
  return `${body}.${hex(await crypto.subtle.sign("HMAC", await key(env.CREATOR_SECRET, "sign"), new TextEncoder().encode(body)))}`;
}

export async function readPass(env, pass, now = Date.now()) {
  const m = /^([0-9a-f]{64})\.(\d{1,12})\.([0-9a-f]{64})$/.exec(pass || "");
  if (!m || !canInvite(env)) return false;
  const sig = new Uint8Array(m[3].match(/../g).map(x => parseInt(x, 16)));
  const ok = await crypto.subtle.verify("HMAC", await key(env.CREATOR_SECRET, "verify"), sig, new TextEncoder().encode(`${m[1]}.${m[2]}`));
  return ok && +m[2] * 1000 > now && knownHashes(env).has(m[1]);         // a code taken off the list closes its passes too
}

// who may use the studio: a creator with a valid pass (cookie) or the owner (STUDIO_PASSWORD, D126); no password set = closed
export async function studioAccess(request, env) {
  if (await readPass(env, cookie(request, "sw_creator"))) return "creator";
  const want = env.STUDIO_PASSWORD;
  if (!want) return null;
  const auth = request.headers.get("authorization") || "";
  try { if (auth.startsWith("Basic ") && atob(auth.slice(6)) === `slabwise:${want}`) return "owner"; } catch { /* no */ }
  return null;
}

export const ASK = () => new Response("Studio riservato", {status: 401, headers: {"www-authenticate": 'Basic realm="Slabwise studio", charset="UTF-8"', "cache-control": "no-store"}});
