"""Optional immutable yearly history cache. Never edits the gzip sources."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def columns(con, src):
    scan = "read_json_objects(?, format='array', maximum_object_size=536870912)"
    keys = [r[0] for r in con.execute(
        f"SELECT DISTINCT unnest(json_keys(json)) AS k FROM {scan} ORDER BY k",
        [str(src)]).fetchall()]
    if not keys or not all(re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", k) for k in keys):
        raise ValueError("unsupported schema")
    paths = ",".join("'$." + k + "'" for k in keys)
    fields = ", ".join(f'v[{i}]::VARCHAR AS "{k}"' for i,k in enumerate(keys, 1))
    return f"SELECT row_number() OVER () AS seq, {fields} FROM (SELECT json_extract(json, [{paths}]) AS v FROM {scan})"


def read_rows(con, path):
    cur = con.execute("SELECT * FROM read_parquet(?) ORDER BY seq", [str(path)])
    keys = [col[0] for col in cur.description][1:]
    seq = 0
    while batch := cur.fetchmany(8192):
        for row in batch:
            seq += 1
            if row[0] != seq:
                raise ValueError("out of order")
            yield {k: json.loads(v) for k, v in zip(keys, row[1:], strict=True) if v is not None}


def build(con, src, target):
    con.execute("CREATE OR REPLACE TEMP TABLE part AS " + columns(con, src), [str(src)])
    try:
        # COPY accepts a quoted file literal. Escape the local temporary path.
        name = str(target).replace("'", "''")
        con.execute(f"COPY part TO '{name}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    finally:
        con.execute("DROP TABLE part")
    with gzip.open(src, "rt", encoding="utf-8") as f:
        original = json.load(f)
    for a, b in zip(original, read_rows(con, target), strict=True):
        if a != b or any(type(v) is not type(b[k]) for k, v in a.items()):
            raise ValueError("record mismatch")
    return len(original)


def refresh(tc_dir, root):
    import duckdb
    from .tc_history import paths
    root = Path(root)
    root.mkdir(exist_ok=True, parents=True)
    manifest = root / "history-v1.json"
    try:
        previous = json.loads(manifest.read_text("utf-8"))
        old = {p["source"]: p for p in previous["parts"] if previous["version"] == 1}
    except (OSError, ValueError, KeyError, TypeError):
        old = {}
    files = [Path(p) for p in paths(tc_dir)]
    if not files or set(old) - {p.name for p in files}:
        raise ValueError("missing source partition")
    parts, rebuilt = [], []
    with tempfile.TemporaryDirectory(dir=root) as work, duckdb.connect() as con:
        con.execute("SET threads=1")
        con.execute("SET memory_limit='4GB'")
        for src in files:
            key = digest(src)
            dest = root / ("v1-" + key + ".parquet")
            entry = old.get(src.name, {})
            if (entry.get("key") != key or entry.get("file") != dest.name or not dest.is_file()
                    or digest(dest) != entry.get("checksum")):
                staged = Path(work) / "new.parquet"
                n = build(con, src, staged)
                entry = dict(source=src.name, key=key, file=dest.name, rows=n, checksum=digest(staged))
                os.replace(staged, dest)
                rebuilt.append(src.name)
            parts.append(entry)
        if files != [Path(p) for p in paths(tc_dir)] or any(
                digest(src) != e["key"] for src, e in zip(files, parts, strict=True)):
            raise ValueError("source changed during refresh")
        if rebuilt:
            tmp = Path(work) / "next.json"
            tmp.write_text(json.dumps(dict(version=1, parts=parts)), encoding="utf-8")
            os.replace(tmp, manifest)
    return parts, rebuilt


def stream(tc_dir, root):
    import duckdb
    parts, _ = refresh(tc_dir, root)
    with duckdb.connect() as con:
        con.execute("SET threads=1")
        for entry in parts:
            yield from read_rows(con, Path(root) / entry["file"])
