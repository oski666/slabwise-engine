// Delivery of a browser export to the session through our site (D368), instead of a download into Oscar's Downloads.
// Load it in the reading tab (built-in browser) and call swConsegna(data, name) with the same array the download
// snippet would save; name is "gemcards", "gemtrend" or "hist". The data are gzip-compressed, hashed (SHA-256 of the
// whole gzip) and sent in pieces of 20 MB at most to /api/consegna/<sha>/<n>. Only the hash, the number of pieces and
// the sizes come back: the session reads them here and fetches the pieces with scripts/consegna_ritira.py.
window.swConsegna = async (data, name, base = "https://slabwise.pages.dev") => {
  const text = typeof data === "string" ? data : JSON.stringify(data);
  const gz = new Uint8Array(await new Response(new Blob([text]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer());
  const sha = [...new Uint8Array(await crypto.subtle.digest("SHA-256", gz))].map(b => b.toString(16).padStart(2, "0")).join("");
  const PIECE = 20 * 1024 * 1024, total = Math.max(1, Math.ceil(gz.length / PIECE));
  const sent = [];
  for (let n = 0; n < total; n++) {
    const body = gz.slice(n * PIECE, (n + 1) * PIECE);
    let last = "";
    for (let attempt = 0; attempt < 4; attempt++) {
      try {
        const r = await fetch(`${base}/api/consegna/${sha}/${n}?name=${encodeURIComponent(name)}&total=${total}`, {method: "POST", body});
        const j = await r.json().catch(() => ({}));
        if (r.ok && j.ok) { sent.push(n); last = ""; break; }
        last = `${r.status} ${j.error || ""}`;
        if (r.status === 400 || r.status === 413 || r.status === 429) break;
      } catch (e) { last = String(e); }
      await new Promise(z => setTimeout(z, 5000 * (attempt + 1)));
    }
    if (last) return {ok: false, sha, total, sent, error: `piece ${n}: ${last}`};
  }
  return {ok: true, name, sha, total, json_chars: text.length, gzip_bytes: gz.length};
};
"consegna ready";
