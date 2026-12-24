"""Read-only rehearsal on a fixed snapshot. Print aggregates only."""
import csv
import gzip
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import traceback

import numpy as np
from slabwise.sources.history_cache import digest, refresh
from slabwise.sources.tc_history import paths


def require(ok):
    if not ok:
        raise ValueError("check failed")


def write(path, rows):
    with gzip.open(path, 'wt', encoding='utf-8') as fp:
        json.dump(rows, fp)


def measure(src, cache):
    t = time.perf_counter()
    parts, rebuilt = refresh(src, cache)
    print("INC24 refresh", len(parts), sum(x['rows'] for x in parts), len(rebuilt),
          round(time.perf_counter()-t, 3), flush=True)
    return parts, rebuilt


def calculate(rows, file):
    from slabwise.sources.csv_sales import load_sales_csv
    from slabwise.identity import identity_layer
    from slabwise.model import LatentValueModel
    from slabwise.index import EraIndex
    with file.open('w', newline='', encoding='utf-8') as fp:
        writer = csv.DictWriter(fp, fieldnames=sorted(set().union(*(r.keys() for r in rows))))
        writer.writeheader()
        writer.writerows(rows)
    sales, cards = load_sales_csv(file)
    clean, removed = identity_layer(sales, None, verify_certs=False)
    ids = clean.card.value_counts().index[:48]
    s = clean[clean.card.isin(ids)].copy()
    s.card = s.card.map(dict(zip(ids,range(len(ids)))))
    era = np.zeros(len(ids), dtype=int)
    model = LatentValueModel(len(ids), era, 1)
    index = EraIndex(era, 1)
    groups = dict(iter(s.groupby('week')))
    series = []
    for w in range(int(s.week.max())+1):
        model.ingest(w, groups.get(w,s.iloc[:0]))
        est, sd = model.estimates_with_sd(w)
        index.update(w,model,est)
        series.append(np.stack((est,sd)))
    require(len(index.level[0]) > 0 and any(b for _,_,b in index.history))
    print("INC24 model", len(clean), len(removed), len(s), len(ids), len(series), len(index.level[0]),flush=True)
    return np.stack(series), index.level, index.history


def main(src, tmp):
    cache = tmp/'full'
    parts, built = measure(src, cache)
    require(len(built)==len(paths(src)) and len(parts)>=4)
    manifest = cache/'history-v1.json'
    stamp = manifest.stat().st_mtime_ns
    require(measure(src,cache)==(parts,[]) and manifest.stat().st_mtime_ns==stamp)
    sample, trial = tmp/'sample', tmp/'trial'
    sample.mkdir()
    (sample/'sales.json').write_text('[]')
    for f in paths(src):
        with gzip.open(f, 'rt', encoding='utf-8') as fp:
            batch = json.load(fp)[::80]
        write(sample/Path(f).name,batch)
    os.environ['SLABWISE_TC_HISTORY']='1'
    os.environ.pop('SLABWISE_HISTORY_PARQUET',None)
    from slabwise.sources.tcgcharts_merge import tcgcharts_rows
    a, ca = tcgcharts_rows(str(sample), set())
    os.environ['SLABWISE_HISTORY_PARQUET']=str(trial)
    b, cb = tcgcharts_rows(str(sample), set())
    require(a==b and ca==cb and len(a)>0)
    print('INC24 merge exact',len(a),flush=True)
    before, level, history = calculate(a,tmp/'a.csv')
    after, level2, history2 = calculate(b,tmp/'b.csv')
    np.testing.assert_array_equal(before,after)
    require(level==level2 and history==history2)
    print('INC24 model & basket parity OK',flush=True)
    prior, changes = measure(sample,trial)
    require(not changes)
    last = Path(paths(sample)[-1])
    batch[0]['title']='trial correction'
    write(last,batch)
    updated, changes = measure(sample,trial)
    require(changes==[last.name] and prior[:-1]==updated[:-1])
    from slabwise.sources.tc_history import load
    require(load(sample)[-len(batch)]==batch[0])
    state = trial/'history-v1.json'
    saved = digest(state)
    (trial/updated[0]['file']).write_bytes(b'corrupted trial')
    fixed, changes = measure(sample,trial)
    require(changes==[prior[0]['source']])
    saved = digest(state)
    last.write_bytes(b'not gzip')
    try:
        refresh(sample,trial)
    except Exception:
        require(digest(state)==saved)
    else:
        raise ValueError('bad source accepted')
    last.unlink()
    try:
        refresh(sample,trial)
    except ValueError:
        require(digest(state)==saved)
    else:
        raise ValueError('missing year accepted')
    print('INC24 correction, repair, bad input, missing year OK',flush=True)


if __name__ == '__main__':
    try:
        with tempfile.TemporaryDirectory() as work:
            main(Path(sys.argv[1]),Path(work))
    except Exception as exc:
        print('INC24 failed',type(exc).__name__,[(Path(x.filename).name,x.lineno) for x in traceback.extract_tb(exc.__traceback__)[-5:]])
        raise SystemExit(1)
