"""D368: browser exports delivered through the site. The Cloudflare function (with a fake KV, under node) and the
session's fetch script (against a local server) both refuse anything that does not match the hash read in the page."""
import gzip
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))
import consegna_ritira  # noqa: E402

FUNC = os.path.join(HERE, "functions", "api", "consegna", "[sha]", "[n].js")

NODE_TEST = r"""
const m = await import(process.argv[2]);
const store = new Map();
const KV = {
  async get(k, type) { const v = store.get(k); if (v === undefined) return null; return type === "arrayBuffer" ? v : (typeof v === "string" ? v : null); },
  async put(k, v) { store.set(k, v); }, async delete(k) { store.delete(k); },
};
const env = {REQUESTS: KV};
const sha = "ab".repeat(32);
const req = (method, path, body, origin) => new Request("https://slabwise.pages.dev" + path,
  {method, body, headers: {"cf-connecting-ip": "1.2.3.4", ...(origin ? {origin} : {})}});
const out = {};
let r = await m.onRequestPost({request: req("POST", `/api/consegna/${sha}/0?name=gemcards&total=2`, new Uint8Array([1, 2, 3]), "https://www.gemrate.com"), env, params: {sha, n: "0"}});
out.post = [r.status, r.headers.get("access-control-allow-origin")];
r = await m.onRequestPost({request: req("POST", `/api/consegna/${sha}/0?name=altro&total=2`, new Uint8Array([1])), env, params: {sha, n: "0"}});
out.bad_name = r.status;
r = await m.onRequestPost({request: req("POST", `/api/consegna/${sha}/2?name=gemcards&total=2`, new Uint8Array([1])), env, params: {sha, n: "2"}});
out.bad_piece = r.status;
r = await m.onRequestPost({request: req("POST", `/api/consegna/xyz/0?name=gemcards&total=1`, new Uint8Array([1])), env, params: {sha: "xyz", n: "0"}});
out.bad_sha = r.status;
r = await m.onRequestPost({request: req("POST", `/api/consegna/${sha}/0?name=gemcards&total=2`, new Uint8Array([9, 9])), env, params: {sha, n: "0"}});
out.again = (await r.json()).already === true;
r = await m.onRequestGet({request: req("GET", `/api/consegna/${sha}/0`), env, params: {sha, n: "0"}});
out.get = [r.status, [...new Uint8Array(await r.arrayBuffer())]];
r = await m.onRequestGet({request: req("GET", `/api/consegna/${sha}/1`), env, params: {sha, n: "1"}});
out.missing = r.status;
await m.onRequestDelete({request: req("DELETE", `/api/consegna/${sha}/0`), env, params: {sha, n: "0"}});
r = await m.onRequestGet({request: req("GET", `/api/consegna/${sha}/0`), env, params: {sha, n: "0"}});
out.deleted = r.status;
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_function_with_fake_kv(tmp_path):
    mod = tmp_path / "consegna.mjs"
    shutil.copy(FUNC, mod)
    runner = tmp_path / "run.mjs"
    runner.write_text(NODE_TEST)
    res = subprocess.run(["node", str(runner), mod.as_uri()], capture_output=True, text=True, timeout=60)
    assert res.returncode == 0, res.stderr
    out = json.loads(res.stdout)
    assert out["post"] == [200, "https://www.gemrate.com"]
    assert out["bad_name"] == 400 and out["bad_piece"] == 400 and out["bad_sha"] == 400
    assert out["again"] is True                       # a piece already stored is not replaced
    assert out["get"] == [200, [1, 2, 3]]
    assert out["missing"] == 404 and out["deleted"] == 404


class _Store(http.server.BaseHTTPRequestHandler):
    pieces = {}
    deleted = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        body = self.pieces.get(self.path)
        self.send_response(200 if body is not None else 404)
        self.end_headers()
        if body is not None:
            self.wfile.write(body)

    def do_DELETE(self):
        self.deleted.append(self.path)
        self.send_response(200)
        self.end_headers()


@pytest.fixture
def server(monkeypatch):
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Store)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _Store.pieces, _Store.deleted = {}, []
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _deliver(data, size):
    gz = gzip.compress(json.dumps(data).encode())
    sha = hashlib.sha256(gz).hexdigest()
    parts = [gz[i:i + size] for i in range(0, len(gz), size)]
    for n, p in enumerate(parts):
        _Store.pieces[f"/api/consegna/{sha}/{n}"] = p
    return sha, len(parts)


def test_fetch_joins_pieces_checks_hash_and_deletes(server, tmp_path):
    data = [{"set": "base1", "rows": list(range(3000))}]
    sha, total = _deliver(data, 500)
    assert total > 1
    out = tmp_path / "x.json"
    assert consegna_ritira.main([sha, str(total), str(out), "--base", server]) == 0
    assert json.load(open(out)) == data
    assert len(_Store.deleted) == total


def test_fetch_refuses_wrong_hash_and_missing_piece(server, tmp_path):
    sha, total = _deliver({"a": 1}, 10_000)
    _Store.pieces[f"/api/consegna/{sha}/0"] = gzip.compress(b'{"a": 2}')       # replaced content
    out = tmp_path / "x.json"
    assert consegna_ritira.main([sha, str(total), str(out), "--base", server]) == 1
    assert not out.exists() and not _Store.deleted
    assert consegna_ritira.main([sha, str(total + 1), str(out), "--base", server]) == 1   # one piece too many
    assert not out.exists()
