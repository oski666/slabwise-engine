"""Offline trial. Input files are read-only. Parquet outputs live in a temporary directory."""
import csv
import gzip
import json
from pathlib import Path
import statistics
import sys
import tempfile
import time

import duckdb


def validate(con, source, dest):
    start = time.perf_counter()
    is_csv = source.suffix == ".csv"
    if is_csv:
        scan = """read_csv(?, header=true, all_varchar=true, delim=',',
                    quote='"', escape='"', nullstr='__SLABWISE_NO_NULL_24__', parallel=false)"""
        fields = "*"
    else:
        scan = "read_json_objects(?, format='array', maximum_object_size=536870912)"
        # Discover every source key. Preserve the difference between absent keys
        # (SQL NULL) and explicit JSON null (the literal string "null").
        import re
        keys = [r[0] for r in con.execute(
            f"SELECT DISTINCT unnest(json_keys(json)) AS k FROM {scan} ORDER BY k",
            [str(source)]).fetchall()]
        if not all(re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", k) for k in keys):
            raise ValueError("unexpected key")
        paths = ",".join("'$." + k + "'" for k in keys)
        scan = f"(SELECT json_extract(json, [{paths}]) AS v FROM {scan})"
        fields = ", ".join(f'v[{i}]::VARCHAR AS "{k}"' for i,k in enumerate(keys, 1))
    con.execute(f"CREATE OR REPLACE TEMP TABLE trial AS SELECT row_number() over () AS seq, {fields} FROM {scan}", [str(source)])
    con.execute("COPY trial TO 'trial.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)")
    con.execute("DROP TABLE trial")
    elapsed = time.perf_counter() - start
    cur = con.execute("SELECT * FROM read_parquet('trial.parquet') ORDER BY seq")
    fields_out = [x[0] for x in cur.description][1:]
    def records():
        while batch := cur.fetchmany(8192):
            yield from batch
    rows = records()
    n = 0
    if is_csv:
        with source.open(encoding="utf-8-sig", newline="") as fp:
            reader = csv.reader(fp)
            if next(reader) != fields_out:
                raise ValueError("header mismatch")
            for n, (original, row) in enumerate(zip(reader, rows, strict=True), 1):
                if row[0] != n or tuple(original) != row[1:]:
                    raise ValueError("CSV mismatch")
    else:
        with gzip.open(source, "rt", encoding="utf-8") as fp:
            data = json.load(fp)
        for n, (original, row) in enumerate(zip(data, rows, strict=True), 1):
            restored = {k: json.loads(v) for k,v in zip(fields_out, row[1:], strict=True)
                        if v is not None}
            if row[0] != n or original != restored or any(
                    type(v) is not type(restored[k]) for k,v in original.items()):
                raise ValueError("JSON mismatch")
        del data
    if n == 0:
        raise ValueError("empty input")
    sizes = source.stat().st_size, dest.stat().st_size
    sql = "SELECT card, grade, count(*) FROM {} GROUP BY card,grade ORDER BY card,grade"
    if not is_csv:
        sql = ("SELECT card,grade,is_excluded,count(*),sum(try_cast(price_cents AS BIGINT)) "
               "FROM {} GROUP BY card,grade,is_excluded ORDER BY card,grade,is_excluded")
    ref = None
    times = [[], []]
    for i in [0,1,1,0,0,1]:
        t = time.perf_counter()
        if i:
            result = con.execute(sql.format("read_parquet('trial.parquet')")).fetchall()
        else:
            src = scan if is_csv else """(SELECT (json->'card')::VARCHAR AS card,
                (json->'grade')::VARCHAR AS grade, (json->'is_excluded')::VARCHAR AS is_excluded,
                (json->'price_cents')::VARCHAR AS price_cents
                FROM read_json_objects(?, format='array', maximum_object_size=536870912))"""
            result = con.execute(sql.format(src), [str(source)]).fetchall()
        times[i].append(time.perf_counter()-t)
        if ref is None:
            ref = result
        if result != ref:
            raise ValueError("aggregation mismatch")
    dest.unlink()
    print("TRIAL24", "CSV" if is_csv else "JSON", n, *sizes, round(elapsed,3),
          *(round(statistics.median(t),3) for t in times), flush=True)


def main():
    import os
    sources = [Path(s).resolve(strict=True) for s in sys.argv[1:]]
    if not sources:
        raise ValueError("missing sources")
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path.cwd()
        try:
            os.chdir(tmp)
            with duckdb.connect() as con:
                con.execute("SET threads=1")
                con.execute("SET memory_limit='4GB'")
                for src in sources:
                    validate(con, src, Path("trial.parquet"))
        finally:
            os.chdir(cwd)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # No source records or potentially sensitive exception text in CI logs.
        import traceback
        print("TRIAL24 failed", type(exc).__name__, traceback.extract_tb(exc.__traceback__)[-1].lineno)
        raise SystemExit(1)
