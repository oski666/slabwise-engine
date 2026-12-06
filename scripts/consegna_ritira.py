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

import requests

BASE = "https://slabwise.pages.dev"


def fetch(base, sha, total, session=None, tries=4):
    s = session or requests.Session()
    parts = []
    for n in range(total):
        url = f"{base}/api/consegna/{sha}/{n}"
        for attempt in range(tries):
            try:
                r = s.get(url, timeout=120)
            except requests.RequestException as e:
                r, err = None, str(e)
            if r is not None and r.status_code == 200:
                parts.append(r.content)
                break
            if r is not None and r.status_code == 404:
                raise SystemExit(f"piece {n} missing ({url})")
            if attempt == tries - 1:
                raise SystemExit(f"piece {n}: {r.status_code if r is not None else err}")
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
    s = requests.Session()
    try:
        gz = fetch(a.base.rstrip("/"), sha, a.total, s)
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
            try:
                s.delete(f"{a.base.rstrip('/')}/api/consegna/{sha}/{n}", timeout=60)
            except requests.RequestException:
                pass
    print(f"{a.total} pieces, {len(gz):,} bytes gzip, {len(data):,} bytes -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
