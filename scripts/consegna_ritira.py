"""Fetch a browser export delivered through the site (D368) and write it as a file.

Usage: python scripts/consegna_ritira.py <sha256> <pieces> <out.json> [--base URL] [--keep]

<sha256> and <pieces> are what swConsegna (scripts/browser/consegna.js) returned in the reading tab. The pieces are
fetched from <base>/api/consegna/<sha>/<n>, joined and checked against the hash read in the page: on a mismatch or a
missing piece nothing is written and the exit code is 1. The gzip is then expanded into <out.json> and, unless
--keep, the pieces are deleted from the site.
"""
import argparse
import gzip
import hashlib
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "https://slabwise.pages.dev"


def _call(method, url, timeout=120):
    """(status, body) of one request; network errors give status 0."""
    req = urllib.request.Request(url, method=method, headers={"user-agent": "slabwise-consegna"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except (urllib.error.URLError, OSError) as e:
        return 0, str(e).encode()


def fetch(base, sha, total, tries=4):
    parts = []
    for n in range(total):
        url = f"{base}/api/consegna/{sha}/{n}"
        for attempt in range(tries):
            status, body = _call("GET", url)
            if status == 200:
                parts.append(body)
                break
            if status == 404:
                raise SystemExit(f"piece {n} missing ({url})")
            if attempt == tries - 1:
                raise SystemExit(f"piece {n}: {status or body.decode(errors='replace')}")
            time.sleep(5 * (attempt + 1))
    return b"".join(parts)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sha")
    ap.add_argument("total", type=int)
    ap.add_argument("out")
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args(argv)
    sha = a.sha.lower()
    if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha) or not 1 <= a.total <= 60:
        print("bad hash or number of pieces", file=sys.stderr)
        return 1
    try:
        gz = fetch(a.base.rstrip("/"), sha, a.total)
    except SystemExit as e:
        print(e, file=sys.stderr)
        return 1
    got = hashlib.sha256(gz).hexdigest()
    if got != sha:
        print(f"hash mismatch: page {sha}, received {got}; nothing written", file=sys.stderr)
        return 1
    data = gzip.decompress(gz)
    tmp = a.out + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, a.out)
    if not a.keep:
        for n in range(a.total):
            _call("DELETE", f"{a.base.rstrip('/')}/api/consegna/{sha}/{n}", timeout=60)
    print(f"{a.total} pieces, {len(gz):,} bytes gzip, {len(data):,} bytes -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
