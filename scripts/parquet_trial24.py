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
        fields = """json::VARCHAR as payload, json->>'card' as card,
                    json->>'grade' as grade, json->>'sold_date' as sold_date,
                    json->>'price_cents' as price_cents, json->>'is_excluded' as is_excluded"""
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
            if row[0] != n or original != json.loads(row[1]):
                raise ValueError("JSON mismatch")
            for key, value in zip(fields_out[1:], row[2:], strict=True):
                x = original.get(key)
                expected = str(x).lower() if isinstance(x, bool) else None if x is None else str(x)
                if value != expected:
                    raise ValueError("projection mismatch")
    if n == 0:
        raise ValueError("empty input")
    sizes = source.stat().st_size, dest.stat().st_size
    sql = "SELECT card, grade, count(*) FROM {} GROUP BY card,grade ORDER BY card,grade"
    ref = None
    times = [[], []]
    for i in [0,1,1,0,0,1]:
        t = time.perf_counter()
        if i:
            result = con.execute(sql.format("read_parquet('trial.parquet')")).fetchall()
        else:
            src = scan if is_csv else "(SELECT json->>'card' AS card, json->>'grade' AS grade FROM " + scan + ")"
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
