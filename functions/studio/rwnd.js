// RWND (D356, docs/specs/2026-12-rwnd.md): the year of the market in screens, for the creators with an invite code and
// the owner (same access as the studio, functions/_creators.js). The page lives under /x/ (closed, functions/x).
import {studioAccess, ASK} from "../_creators.js";

export async function onRequest({request, env}) {
  if (!await studioAccess(request, env)) return ASK();
  const page = await env.ASSETS.fetch(new URL("/x/rwnd", request.url));
  return new Response(page.body, {status: page.status, headers: {"content-type": "text/html; charset=utf-8", "cache-control": "no-store"}});
}
