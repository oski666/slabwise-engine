"""Real data for the site (P14): the LVM run on the real sales CSV, in the same shape as demo.json.

Usage: PYTHONPATH=. python prototype/build_real_data.py data/raw/sales_all.csv data/raw/era_map.json
Output: prototype/data/real.json (git-ignored: built from collected sales).
Only catalogue cards (base printing) with at least MIN_SALES real sales are shown. Populations
and listings are not collected yet: those fields are null / empty and the site says so.
"""
import json
import os
import sys
import time as _time_mod
_T_PROC = _time_mod.time()                              # D385: a stage counts its minutes from the start of the process
_phase_started = _time_mod.perf_counter()


def _phase(label):
    """Report wall time and process high-water mark without touching published data."""
    global _phase_started
    end = _time_mod.perf_counter()
    if os.getenv("GITHUB_ACTIONS") or os.getenv("SLABWISE_TIMINGS"):
        try:
            import resource
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            peak = round(peak / (1048576 if sys.platform == "darwin" else 1024))
        except (ImportError, OSError, AttributeError):
            peak = None
        print("site_phase", label, "seconds", round(end - _phase_started, 3), "peak_mib", peak, flush=True)
    _phase_started = end


import urllib.request
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from slabwise.calibrate import calibrate_clean  # noqa: E402
from slabwise.identity import identity_layer  # noqa: E402
from slabwise.chains import distinct_slabs  # noqa: E402
from slabwise.backtest import TIERS, tier_of  # noqa: E402
from slabwise.index import EraIndex  # noqa: E402
from slabwise.model import LatentValueModel  # noqa: E402
from slabwise.schema import GRADES  # noqa: E402
from slabwise.sources.csv_sales import era_of, load_sales_csv  # noqa: E402

MIN_SALES = 5
Z = 1.2816
path, era_path = sys.argv[1], sys.argv[2]
catalog = json.load(open(os.path.join(HERE, "data", "cards.json")))
catalog_ja = json.load(open(os.path.join(HERE, "data", "cards_ja.json")))      # Japanese printings (D28)
catalog += catalog_ja
from slabwise.ja_names import english as _ja_english   # noqa: E402  D291: Japanese printings shown in English
_EN_NAMES = {c["id"]: c["n"] for c in catalog if c.get("lang", "en") not in ("ja", "zh") and not c["id"].startswith(("ja:", "zh:"))}


def _shown(c):
    """D291: name, set and the Japanese caption fields of a card as the site shows it."""
    if c["id"].startswith("zh:"):                           # D338: Chinese printings keep tcgcharts' English name and set
        return dict(name=c["n"], set=c["set"], zh=True)
    if not c["id"].startswith("ja:"):
        return dict(name=c["n"], set=c["set"])
    n, st, n_ja, st_ja, only = _ja_english(c, _EN_NAMES)
    return dict(name=n, set=st, name_ja=n_ja, set_ja=st_ja, ja_only=only)
thumbs = json.load(open(os.path.join(HERE, "data", "images.json")))
from slabwise.hires import load_hires  # noqa: E402
hires = load_hires(os.path.join(HERE, "data"))   # 18 Dec 2026: frozen shards plus hires.json
from slabwise.series import ERAS, SERIES, JA_SERIES, series_of, is_promo, is_asian  # noqa: E402,F401  (D121, D154, D338)

_phase("catalogue")
sales, cards, t0 = load_sales_csv(path, with_origin=True)
era_map = json.load(open(era_path))
eras = sorted((set() if os.environ.get("SLABWISE_MODEL_ERAS") else set(era_map.values())) | {era_of(c, era_map) for c in cards})   # eras known only by prefix too (D117)
era = np.array([eras.index(era_of(c, era_map)) for c in cards])
_phase("sales_csv")
clean, removed = identity_layer(sales, None, verify_certs=False)
_phase("identity")
W = int(clean["week"].max()) + 1
train = max(26, W // 3)
_incr_pre = None                                       # §60 (D270, D277): the state the new cards are added to, read first
if (os.environ.get("SLABWISE_INCREMENTAL") == "1" and os.environ.get("SLABWISE_CKPT")
        and not any(os.environ.get(v) == "1" for v in ("SLABWISE_IX_QUOTA_TEST", "SLABWISE_IX_JA_TEST", "SLABWISE_IX_GRADE_TEST"))):
    import glob as _glob, pickle as _pickle  # noqa: E401
    _cand = []
    for _f in _glob.glob(os.path.join(os.environ["SLABWISE_CKPT"], "state_*.json")):
        try:
            _head = json.load(open(_f))
            _m = _head.get("meta")
            if _m and _m["eras"] == list(eras) and set(_m["cards"]) <= set(cards) and _head["w"] < W:
                _cand.append((_head["w"], _f[:-5] + ".pkl", _m))
            elif _m:                                       # 19 Nov 2026: say why a saved state is not used
                _gone = sorted(set(_m["cards"]) - set(cards))
                print(f"§60: stato della settimana {_head['w']} non usabile:"
                      f"{' ere diverse ' + str(sorted(set(_m['eras']) ^ set(eras))) if _m['eras'] != list(eras) else ''}"
                      f"{' carte sparite ' + str(len(_gone)) + ' ' + str(_gone[:8]) if _gone else ''}"
                      f"{' settimana non prima di ' + str(W) if _head['w'] >= W else ''}", flush=True)
        except Exception as _e:
            print("§60: stato non letto:", _f, _e, flush=True)
    if _cand:
        _ws, _pf, _meta = max(_cand, key=lambda x: x[0])
        try:
            with open(_pf, "rb") as _fh:
                _st = _pickle.load(_fh)
            if len(_st) >= 7:                           # D296: a state without the grade indices is not used: full run
                _incr_pre = (_ws, _meta, _st[:7])
            else:
                print("§60: stato senza indici per voto (D296), calcolo completo", flush=True)
        except Exception as _ex:
            print("§60: stato illeggibile, calcolo completo:", _ex, flush=True)
_phase("state_lookup")
if _incr_pre:                                           # the shared parameters stay those of the full rebuild: no calibration
    params = _incr_pre[2][0].p
    print(f"§60: parametri dello stato della settimana {_incr_pre[0]}, calibrazione saltata", flush=True)
else:
    params, _, _ = calibrate_clean(clean, len(cards), era, len(eras), train, trend=False)   # adopted method: v1.2 until D33 is decided
    if os.environ.get("SLABWISE_CALIB_ONLY") == "1":   # D385: the first stage only calibrates (3-4 hours) and leaves the cache
        print("D385: calibrazione salvata, la tappa successiva parte dal ciclo", flush=True)
        sys.exit(75)
_phase("parameters_reused" if _incr_pre else "calibration")
_v = os.environ.get("SLABWISE_LADDER", "")             # test switch for v1.14 (protocol §20): "steps" or "pops"
params.step_prior = params.step_prior or _v in ("steps", "pops")
params.pop_steps = params.pop_steps or _v == "pops"
params.card_drift = params.card_drift or os.environ.get("SLABWISE_CARD_DRIFT") == "1"   # protocol §36 arm B (D204); off on the site
params.grade_jump = os.environ.get("SLABWISE_GRADE_JUMP", "1") == "1"   # v1.20 (D210): jumps of a single grade; "0" = v1.15 (tests)
params.grade_jump_recent = os.environ.get("SLABWISE_GRADE_JUMP_RECENT", "0") == "1"   # D220 (protocol §40): arm D/E
if os.environ.get("SLABWISE_STEP_T"):                  # D220 (protocol §40): arm E, steps with 2 degrees of freedom
    params.step_t = float(os.environ["SLABWISE_STEP_T"])
REVIEW_RECENT = os.environ.get("SLABWISE_REVIEW_RECENT", "1") == "1"   # v1.20 (D210): review against the recent sales of E2r; "0" = D98 on 13 weeks
lvm = LatentValueModel(len(cards), era, len(eras), params)
lvm.set_parents([cards.index(c.split("/")[0]) if "/" in c and c.split("/")[0] in cards else -1 for c in cards])   # variants (v1.13/v1.15 switches)
_tc_cards = os.path.join(HERE, "..", "data", "raw", "tcgcharts", "cards.json")
if params.pop_steps and os.path.exists(_tc_cards):      # v1.14 (D101): PSA populations from tcgcharts, base printings only
    _tc = json.load(open(_tc_cards))
    lvm.set_pops([[float((_tc.get(c, {}).get("pop") or {}).get(str(g)) or np.nan) for g in (10, 9, 8, 7)] for c in cards])
groups = {w: g for w, g in clean.groupby("week")}
est = np.full((W, len(cards), 4), np.nan)
sd = np.full((W, len(cards), 4), np.nan)
# published index (v1.4, D39), grouped by series since D121: the algorithm is the same, the groups are the ones on the page
# D142: Japanese printings have an index of their own; the English indices hold English cards only
# D154: five eras of the market; promo sets stay out of the era and general indices
ix_group = lambda c: "Giappone" if c.startswith("ja:") else "Cina" if c.startswith("zh:") else (None if is_promo(c) else series_of(c.split("/")[0]))  # noqa: E731  D338: "Cina"
series_names = sorted({ix_group(c) for c in cards} - {None})
ser_id = np.array([series_names.index(ix_group(c)) if ix_group(c) else -1 for c in cards])
_jera = sorted({series_of(c) for c in cards if is_asian(c)})
_eq = np.array([_jera.index(series_of(c)) if is_asian(c) else 100 + int(ser_id[i]) for i, c in enumerate(cards)])   # D252: Japanese eras
eidx = EraIndex(ser_id, len(series_names), k=int(os.environ.get("SLABWISE_IX_K", "40")), quota=_eq)   # §58 (D268): 40 items per era (§31, D169: 20); §53 (D252):
# inside "Giappone" equal seats per Japanese era; an English era is a single sub-group, so its basket is the same as without quota
# D136: the general index (whole catalogue, 30 items) and set indices (sets with at least 8 catalogue cards)
_qg = np.array([-1 if is_asian(c) or is_promo(c) else series_names.index(ix_group(c)) for c in cards])   # D250: the era of each item
aidx = EraIndex(np.where(_qg >= 0, 0, -1), 1, k=int(os.environ.get("SLABWISE_IX_KALL", "60")), quota=_qg)   # D169: 60 items; D250: 12 per era
SET_MIN = 8
_set_of = lambda c: c.split("/")[0].rsplit("-", 1)[0]
_base_cards = [c for c in cards if "/" not in c and not is_asian(c)]
set_names = sorted({_set_of(c) for c in _base_cards if sum(_set_of(x) == _set_of(c) for x in _base_cards) >= SET_MIN})
sidx = EraIndex(np.array([set_names.index(_set_of(c)) if not is_asian(c) and _set_of(c) in set_names else -1 for c in cards]), len(set_names))
# D244: replay from a saved state. The weekly loop only depends on the sales of the weeks it has seen, the catalogue,
# the parameters and the code; a state saved after week w is reused when all of those are unchanged up to w, and the
# run continues from w + 1. Same arithmetic in the same order, so the result is the full run's, bit for bit.
import hashlib, pickle, glob, time  # noqa: E401,E402
QTEST = os.environ.get("SLABWISE_IX_QUOTA_TEST") == "1"  # protocol §51 (D245): a general index with seats per era, alongside
CKPT = None if QTEST else os.environ.get("SLABWISE_CKPT")   # folder of saved states (the build keeps it in the Actions cache)
INCR = os.environ.get("SLABWISE_INCREMENTAL") == "1"   # §60 (D270): add new cards to the last saved state (only once §60 passes)
_save_off = False
JTEST = os.environ.get("SLABWISE_IX_JA_TEST") == "1"   # protocol §53 (D251): the Japanese index with seats per era
if JTEST:
    CKPT = None
    _jnames = sorted({series_of(c) for c in cards if c.startswith("ja:")})
    _jq = np.array([_jnames.index(series_of(c)) if c.startswith("ja:") else -1 for c in cards])
    jqidx = EraIndex(np.where(_jq >= 0, 0, -1), 1, k=20, quota=_jq)
    jmidx = EraIndex(_jq, len(_jnames), k=20)
GTEST = os.environ.get("SLABWISE_IX_GRADE_TEST") == "1"   # §59 (D266): the era indices built with one grade only (report)
# D296: the era indices built with one grade only (PSA 10, 9, 8; §59) are published, so they run on every build
gidx = {g: EraIndex(ser_id, len(series_names), k=40, quota=_eq, grades=[gi]) for gi, g in enumerate((10, 9, 8))}
if GTEST:
    CKPT = None
if QTEST:                                               # §51/§52: A is now the general of D169 (most traded), Q the one in use (D250)
    qidx = EraIndex(np.where(_qg >= 0, 0, -1), 1, k=60)
XTEST = os.environ.get("SLABWISE_IX_GLOBAL_TEST") == "1"   # protocol §69 (D339): the general index with every language
if XTEST:
    CKPT = None                                          # Japanese and Chinese printings join the seats of their era
    _qgx = np.array([-1 if is_promo(c) or series_of(c.split("/")[0]) not in series_names else series_names.index(series_of(c.split("/")[0])) for c in cards])
    xidx = EraIndex(np.where(_qgx >= 0, 0, -1), 1, k=int(os.environ.get("SLABWISE_IX_KALL", "60")), quota=_qgx)
_code = b"".join(open(os.path.join(HERE, "..", f), "rb").read() for f in
                 ("slabwise/model.py", "slabwise/index.py", "slabwise/stats.py", "prototype/build_real_data.py") if os.path.exists(os.path.join(HERE, "..", f)))
_static = hashlib.sha256(repr((np.__version__, pd.__version__, sys.version, cards, eras, era.tolist(), str(t0), repr(params), series_names, set_names, ser_id.tolist(),
                               os.environ.get("SLABWISE_IX_K", "40"), os.environ.get("SLABWISE_IX_KALL", "60"))).encode() + _code).hexdigest()
_chain, _h = [], hashlib.sha256(_static.encode())
for w in range(W):
    g_ = groups.get(w)
    _h.update(b"|" + (pd.util.hash_pandas_object(g_, index=False).values.tobytes() + str(list(g_.columns)).encode() if g_ is not None else b"-"))
    _chain.append(_h.hexdigest())
w0 = 0
if CKPT:
    os.makedirs(CKPT, exist_ok=True)
    best = None
    for f in glob.glob(os.path.join(CKPT, "state_*.pkl")):
        try:
            head = json.load(open(f[:-4] + ".json"))
            if head["w"] < W and head["chain"] == _chain[head["w"]] and (best is None or head["w"] > best[0]):
                best = (head["w"], f)
        except Exception:
            pass
    if best:
        try:
            with open(best[1], "rb") as fh:
                _st = pickle.load(fh)
            if len(_st) < 7:                            # D296: a state without the grade indices: full run
                raise ValueError("stato senza indici per voto (D296)")
            lvm_, eidx_, aidx_, sidx_, e_, s_, gidx_ = _st[:7]
            lvm, eidx, aidx, sidx, gidx = lvm_, eidx_, aidx_, sidx_, gidx_
            est[:best[0] + 1], sd[:best[0] + 1] = e_, s_
            w0 = best[0] + 1
        except Exception as ex:                         # an unreadable state never stops the build: full run
            print("D244: stato illeggibile, calcolo completo:", ex, flush=True)
    if not best and INCR and _incr_pre:                 # §60 (D270): new cards on top of the last full rebuild
        if True:
            _ws, _meta = _incr_pre[0], _incr_pre[1]
            try:
                from slabwise.incremental import transplant_index, transplant_model, transplant_series
                lvm_, eidx_, aidx_, sidx_, e_, s_, gidx_ = _incr_pre[2]
                # §68b (D326): cards that received a long history since the saved state; the merge writes
                # data/raw/tcgcharts/rehist.json as {card: day}; a plain list (the protocol's groups) counts whole
                _rh = json.load(open(os.environ["SLABWISE_REHIST"])) if os.environ.get("SLABWISE_REHIST") and os.path.exists(os.environ["SLABWISE_REHIST"]) else []
                if isinstance(_rh, dict):
                    _sd = str((t0 + pd.Timedelta(weeks=_ws)).date())
                    _rh = [c_ for c_, d_ in _rh.items() if d_ >= _sd]
                _redo = set(_rh)
                if "confirmed" in clean and clean["confirmed"].any():   # D355 (§75): cards with confirmed sales, replayed with them
                    _cc = {cards[int(c_)] for c_ in clean.loc[clean["confirmed"].astype(bool), "card"].unique()}
                    _redo |= _cc
                    print(f"D355: {len(_cc)} carte con vendite confermate ricalcolate dall'inizio", flush=True)
                _redo &= set(_meta["cards"])
                if os.environ.get("SLABWISE_REPLAY_WEEKLY", "1") == "1":     # §68b (D326): printings follow their base card
                    _redo |= {c_ for c_ in _meta["cards"] if "/" in c_ and c_.split("/")[0] in _redo}
                lvm, _sat, _o2n = transplant_model(lvm_, lvm, _meta["cards"], cards, redo=_redo)
                eidx = transplant_index(eidx_, eidx, _o2n, _meta["series_names"], series_names)
                aidx = transplant_index(aidx_, aidx, _o2n)
                sidx = transplant_index(sidx_, sidx, _o2n, _meta["set_names"], set_names)
                gidx = {g_: transplant_index(gidx_[g_], gidx[g_], _o2n, _meta["series_names"], series_names) for g_ in gidx}
                est = transplant_series(e_, _o2n, len(cards), W)
                sd = transplant_series(s_, _o2n, len(cards), W)
                _new = np.flatnonzero(_sat)
                for _c in (cards.index(c_) for c_ in _redo):    # §68: the old weeks of a refitted card are recomputed
                    est[:, _c] = np.nan
                    sd[:, _c] = np.nan
                _past = clean[clean["card"].isin(set(_new.tolist())) & (clean["week"] <= _ws)]
                # §68b: week by week across all the replayed cards, base cards before their printings, as in a full
                # run: a 1st Edition's prior is its base card's ladder of that week (before, each card was replayed
                # whole in id order, and a printing could start from a base card not replayed yet)
                # (adottato con il §68b, D326; SLABWISE_REPLAY_WEEKLY=0 torna alla ripresa di prima)
                _byc = {int(_c): {w_: g_ for w_, g_ in _gc.groupby("week")} for _c, _gc in _past.groupby("card")}
                _order = sorted(_byc, key=lambda c_: (lvm.parent is not None and lvm.parent[c_] >= 0, c_))
                if os.environ.get("SLABWISE_REPLAY_WEEKLY", "1") != "1":  # the old §60 replay: each card whole, in id order
                    _order = sorted(_byc)
                    for c_ in _order:
                        for w_ in range(int(min(_byc[c_])), _ws + 1):
                            if w_ in _byc[c_]:
                                lvm.add_satellite_week(c_, w_, _byc[c_][w_])
                            if lvm.fit[c_] is not None:
                                est[w_, c_], sd[w_, c_] = lvm.estimate_card(c_, w_)
                    _byc = {}
                _start = {c_: int(min(_byc[c_])) for c_ in _order if c_ in _byc}
                for w_ in range(min(_start.values()) if _start else _ws + 1, _ws + 1):
                    for c_ in _start:
                        if w_ < _start[c_]:
                            continue
                        if w_ in _byc[c_]:
                            lvm.add_satellite_week(c_, w_, _byc[c_][w_])
                        if lvm.fit[c_] is not None:
                            est[w_, c_], sd[w_, c_] = lvm.estimate_card(c_, w_)
                for _ix in [eidx, aidx, sidx, *gidx.values()]:   # §68: the next week's change starts from the refitted value
                    if _ix.prev is not None:
                        for _c in (cards.index(c_) for c_ in _redo):
                            _ix.prev[_c] = est[_ws, _c]
                w0 = _ws + 1
                _save_off = True
                print(f"§60: {len(_new) - len(_redo)} carte nuove aggiunte allo stato della settimana {_ws} di {W}, "
                      f"senza ricostruire le altre {len(_o2n)}", flush=True)
                if _redo:
                    print(f"§68: {len(_redo)} carte con storico nuovo ricalcolate dall'inizio, le altre ferme", flush=True)
            except Exception as ex:                     # anything wrong: the full rebuild, as before
                print("§60: aggiunta incrementale non riuscita, calcolo completo:", ex, flush=True)
                os.environ["SLABWISE_INCREMENTAL"] = "0"
                os.execv(sys.executable, [sys.executable] + sys.argv)
    print(f"D244: {'ripartenza dalla settimana ' + str(w0) + ' di ' + str(W) if w0 else 'calcolo completo'} ", flush=True)
_save_at = set() if _save_off else {W - k for k in (2, 5, 9, 14, 27) if W - k >= 0}   # §60: an incremental run saves nothing
_saved = []
_STOP = float(os.environ.get("SLABWISE_STOP_MIN", "0")) * 60   # D385: a full rebuild in stages; each stage stops in time
_T_START = _T_PROC
_phase("prepare_indices_and_restore")
_fit_seconds = _ix_seconds = 0.0
for w in range(w0, W):
    _tick = _time_mod.perf_counter()
    lvm.ingest(w, groups.get(w, clean.iloc[:0]))
    est[w], sd[w] = lvm.estimates_with_sd(w)
    _t_index = _time_mod.perf_counter()
    _fit_seconds += _t_index - _tick
    eidx.update(w, lvm, est[w])
    aidx.update(w, lvm, est[w])
    sidx.update(w, lvm, est[w])
    if QTEST:
        qidx.update(w, lvm, est[w])
    if XTEST:
        xidx.update(w, lvm, est[w])
    for _gx in gidx.values():                            # D296
        _gx.update(w, lvm, est[w])
    if JTEST:
        jqidx.update(w, lvm, est[w])
        jmidx.update(w, lvm, est[w])
    _ix_seconds += _time_mod.perf_counter() - _t_index
    if CKPT and w in _save_at:
        f = os.path.join(CKPT, f"state_new_{w}.pkl")
        with open(f, "wb") as fh:
            pickle.dump((lvm, eidx, aidx, sidx, est[:w + 1], sd[:w + 1], gidx), fh, protocol=5)   # D296: + grade indices
        json.dump({"w": w, "chain": _chain[w], "meta": {"cards": list(cards), "eras": list(eras),   # §60: what the state covers
                   "series_names": list(series_names), "set_names": list(set_names)}}, open(f[:-4] + ".json", "w"))
        _saved.append(f)
    if _STOP and CKPT and not _save_off and w < W - 1 and time.time() - _T_START > _STOP:   # D385: save here, the next stage restarts
        f = os.path.join(CKPT, f"state_{w}.pkl")
        with open(f + ".tmp", "wb") as fh:
            pickle.dump((lvm, eidx, aidx, sidx, est[:w + 1], sd[:w + 1], gidx), fh, protocol=5)
        os.replace(f + ".tmp", f)
        json.dump({"w": w, "chain": _chain[w], "meta": {"cards": list(cards), "eras": list(eras),
                   "series_names": list(series_names), "set_names": list(set_names)}}, open(f[:-4] + ".json", "w"))
        for f_ in _saved:                               # the stage's own save points are kept as well
            w_ = f_.rsplit("_", 1)[1][:-4]
            for ext in (".pkl", ".json"):
                os.replace(f_[:-4] + ext, os.path.join(CKPT, f"state_{w_}{ext}"))
        print(f"D385: tappa finita alla settimana {w} di {W}, la prossima riparte da qui", flush=True)
        sys.exit(75)
if CKPT and _saved:                                     # states before the restart point are still valid (the chain is cumulative)
    for f in glob.glob(os.path.join(CKPT, "state_*.pkl")):
        if f not in _saved and json.load(open(f[:-4] + ".json"))["w"] >= w0:
            for x in (f, f[:-4] + ".json"):
                if os.path.exists(x):
                    os.remove(x)
    for f in _saved:
        w_ = f.rsplit("_", 1)[1][:-4]
        for ext in (".pkl", ".json"):
            os.replace(f[:-4] + ext, os.path.join(CKPT, f"state_{w_}{ext}"))
_phase("weekly_replay_including_checkpoints")
if os.getenv("GITHUB_ACTIONS") or os.getenv("SLABWISE_TIMINGS"):
    print("replay_detail", "weeks", W - w0, "fit_s", round(_fit_seconds, 3),
          "indices_s", round(_ix_seconds, 3), flush=True)

if QTEST:                                               # §51: the series for scripts/ix_quota_test.py
    os.makedirs(os.path.join(HERE, "..", "results", "ix_quota"), exist_ok=True)
    _eras5 = [n for n in series_names if n != "Giappone"]
    json.dump(dict(weeks=[str((t0 + pd.Timedelta(weeks=w + 1)).date()) for w in range(W)],
                   A=[None if not np.isfinite(v) else float(v) for v in qidx.series(0, W)],
                   Q=[None if not np.isfinite(v) else float(v) for v in aidx.series(0, W)],
                   eras={n: [None if not np.isfinite(v) else float(v) for v in eidx.series(series_names.index(n), W)] for n in _eras5},
                   quota_log=[[int(w_), {series_names[g]: list(v) for g, v in d_.items()}] for w_, d_ in aidx.quota_log],
                   A_baskets=[[int(w_), [series_names[_qg[c]] if _qg[c] >= 0 else "?" for c, g in b_]] for w_, e_, b_ in qidx.history]),
              open(os.path.join(HERE, "..", "results", "ix_quota", "series.json"), "w"))
if XTEST:                                               # §69: the series for scripts/ix_quota_test.py (A today's general, Q every language)
    os.makedirs(os.path.join(HERE, "..", "results", "ix_global"), exist_ok=True)
    _f = lambda xs: [None if not np.isfinite(v) else float(v) for v in xs]   # noqa: E731
    _eras6 = [n for n in series_names if n not in ("Giappone", "Cina")]
    _lang = lambda c: "ja" if cards[c].startswith("ja:") else "zh" if cards[c].startswith("zh:") else "en"   # noqa: E731
    json.dump(dict(weeks=[str((t0 + pd.Timedelta(weeks=w + 1)).date()) for w in range(W)],
                   A=_f(aidx.series(0, W)), Q=_f(xidx.series(0, W)),
                   eras={n: _f(eidx.series(series_names.index(n), W)) for n in _eras6},
                   cina=_f(eidx.series(series_names.index("Cina"), W)) if "Cina" in series_names else None,
                   quota_log=[[int(w_), {series_names[g]: list(v) for g, v in d_.items()}] for w_, d_ in xidx.quota_log],
                   A_baskets=[[int(w_), [_lang(c) for c, g in b_]] for w_, e_, b_ in xidx.history],
                   cina_baskets=[[int(w_), len(b_)] for w_, e_, b_ in eidx.history if "Cina" in series_names and e_ == series_names.index("Cina")]),
              open(os.path.join(HERE, "..", "results", "ix_global", "series.json"), "w"))
if JTEST:                                               # §53: the series for scripts/ix_quota_test.py (A, Q, eras, seats)
    os.makedirs(os.path.join(HERE, "..", "results", "ix_ja"), exist_ok=True)
    _gj = series_names.index("Giappone")
    _f = lambda xs: [None if not np.isfinite(v) else float(v) for v in xs]   # noqa: E731
    json.dump(dict(weeks=[str((t0 + pd.Timedelta(weeks=w + 1)).date()) for w in range(W)],
                   A=_f(eidx.series(_gj, W)), Q=_f(jqidx.series(0, W)),
                   eras={n: _f(jmidx.series(i, W)) for i, n in enumerate(_jnames)},
                   quota_log=[[int(w_), {_jnames[g]: list(v) for g, v in d_.items()}] for w_, d_ in jqidx.quota_log],
                   A_baskets=[[int(w_), [series_of(cards[c]) for c, g in b_]] for w_, e_, b_ in eidx.history if e_ == _gj]),
              open(os.path.join(HERE, "..", "results", "ix_ja", "series.json"), "w"))
if GTEST:                                               # §59: the series for scripts/ix_grade_test.py
    os.makedirs(os.path.join(HERE, "..", "results", "ix_grade"), exist_ok=True)
    _f = lambda xs: [None if not np.isfinite(v) else float(v) for v in xs]   # noqa: E731
    json.dump(dict(weeks=[str((t0 + pd.Timedelta(weeks=w + 1)).date()) for w in range(W)],
                   eras={n: dict(all=_f(eidx.series(i, W)), **{f"psa{g}": _f(gx.series(i, W)) for g, gx in gidx.items()},
                                 seats={f"psa{g}": len(gx.basket[i]) for g, gx in gidx.items()})
                         for i, n in enumerate(series_names)}),
              open(os.path.join(HERE, "..", "results", "ix_grade", "series.json"), "w"))
if CKPT:                                                # at most 6 states, the most recent ones
    _all = sorted(glob.glob(os.path.join(CKPT, "state_*.pkl")), key=lambda f: json.load(open(f[:-4] + ".json"))["w"])
    for f in _all[:-6]:
        for x in (f, f[:-4] + ".json"):
            os.remove(x)

try:                                                  # ECB reference rate, USD per EUR
    u = "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A?lastNObservations=1&format=jsondata"
    d = json.load(urllib.request.urlopen(u, timeout=20))
    s_ = d["dataSets"][0]["series"]
    usd_per_eur = list(s_[list(s_)[0]]["observations"].values())[0][0]
    rate_date = d["structure"]["dimensions"]["observation"][0]["values"][-1]["id"]
except Exception:
    usd_per_eur, rate_date = None, None
EUR = round(1 / usd_per_eur, 4) if usd_per_eur else 0.9
_susp = os.environ.get("SLABWISE_SUSPECTS")            # D275: weight and pull of each suspect sale on today's value
if _susp and os.path.exists(_susp) and not QTEST:
    try:
        import copy as _copy
        from slabwise.model import GRADE_INDEX as _GI
        _flagged = {k: v for k, v in json.load(open(_susp)).items() if not k.startswith("__")}
        _keep = ("F", "V", "obs", "fit", "era", "p")
        _rows = clean[clean["item_id"].isin(set(_flagged))]
        _imp = {}
        _base_est = est[W - 1]
        for _iid, _r in zip(_rows["item_id"], _rows.itertuples()):
            _c, _gi = int(_r.card), _GI[int(_r.grade)]
            _ob = lvm.obs[_c]
            _hit = [k for k, o in enumerate(_ob) if o["g"] == _gi and abs(o["t"] - _r.day / 7.0) < 1e-6
                    and abs(o["y"] - np.log(_r.price)) < 1e-9]
            _pg = lvm.fit[_c]["pgen"] if lvm.fit[_c] is not None else None
            if not _hit:                                    # outside the card's window: it no longer counts
                _imp[_iid] = dict(in_use=False, pgen=None, pull=0.0)
                continue
            _k = _hit[0]
            _pgk = float(_pg[_k]) if _pg is not None and _k < len(_pg) else None
            _snap = {a: _copy.deepcopy(v) for a, v in lvm.__dict__.items() if a not in _keep}
            _so, _sf = list(_ob), lvm.fit[_c]
            lvm.obs[_c] = [o for k, o in enumerate(_ob) if k != _k]
            try:
                lvm._refit(_c, W - 1)
                _new = lvm.estimates_with_sd(W - 1)[0]
                _pull = {str(GRADES[g]): round(float(np.exp(_base_est[_c, g] - _new[_c, g]) - 1), 4)
                         for g in range(4) if np.isfinite(_base_est[_c, g]) and np.isfinite(_new[_c, g])}
            except Exception as ex:                         # a failed refit never stops the build
                _pull = {"errore": str(ex)}
            lvm.obs[_c], lvm.fit[_c] = _so, _sf
            lvm.__dict__.update(_snap)
            _imp[_iid] = dict(in_use=True, pgen=None if _pgk is None else round(_pgk, 3), pull=_pull,
                              value=round(float(np.exp(_base_est[_c, _gi])), 2) if np.isfinite(_base_est[_c, _gi]) else None)
        os.makedirs("results", exist_ok=True)
        json.dump(_imp, open(os.path.join("results", "suspects_impact.json"), "w"))
        print(f"D275: {len(_imp)} vendite sospette misurate", flush=True)
    except Exception as ex:                               # the review list never stops the build
        print('D275: misura delle vendite sospette non riuscita:', ex, flush=True)

asof = min((t0 + pd.Timedelta(weeks=W)).date(), (t0 + pd.Timedelta(days=float(clean["day"].max()))).date())   # never after the last sale
day = lambda d: str((t0 + pd.Timedelta(days=float(d))).date())            # noqa: E731
wk = lambda w: str((t0 + pd.Timedelta(weeks=int(w) + 1)).date())          # noqa: E731
cid = {c: i for i, c in enumerate(cards)}
_ctest = os.environ.get("SLABWISE_CONFIRMED_TEST")       # §75 (D355): the cards with confirmed sales, refitted with them
if _ctest and os.path.exists(_ctest) and not QTEST:
    try:
        import copy as _copy
        from slabwise.model import GRADE_INDEX as _GI
        _conf_ids = {k for k, v in json.load(open(_ctest)).items() if v.get("stato") == "confermata"}
        _rows = clean[clean["item_id"].isin(_conf_ids)]
        _keep = ("F", "V", "obs", "fit", "era", "p")
        _out = {}
        for _c in sorted(set(_rows["card"].astype(int))):
            _rc = _rows[_rows["card"] == _c]
            _ob = lvm.obs[_c]
            _mark = set()
            for _r in _rc.itertuples():
                _mark |= {k for k, o in enumerate(_ob) if o["g"] == _GI[int(_r.grade)] and abs(o["t"] - _r.day / 7.0) < 1e-6
                          and abs(o["y"] - np.log(_r.price)) < 1e-9}
            _snap = {a: _copy.deepcopy(v) for a, v in lvm.__dict__.items() if a not in _keep}
            _so, _sf = list(_ob), lvm.fit[_c]
            _new_ob = [dict(o, f=True) if k in _mark else o for k, o in enumerate(_ob)]
            _path = {}
            for _w in range(W - 8, W):                     # the last 8 weeks: only the sales known at each week
                for _lab, _obs_ in (("senza", _so), ("con", _new_ob)):
                    lvm.obs[_c] = [o for o in _obs_ if o["t"] < _w + 1]
                    try:
                        lvm._refit(_c, _w)
                        _e = lvm.estimates_with_sd(_w)[0]
                        _path.setdefault(_lab, []).append({str(GRADES[g]): round(float(np.exp(_e[_c, g])), 2) for g in range(4) if np.isfinite(_e[_c, g])})
                    except Exception as ex:
                        _path.setdefault(_lab, []).append({"errore": str(ex)})
            lvm.obs[_c], lvm.fit[_c] = _so, _sf
            lvm.__dict__.update(_snap)
            _out[cards[_c]] = dict(confermate=[dict(item_id=r.item_id, grade=int(r.grade), price=float(r.price), day=day(r.day)) for r in _rc.itertuples()],
                                   marcate=len(_mark), settimane=[wk(w) for w in range(W - 8, W)], **_path)
        os.makedirs("results", exist_ok=True)
        json.dump(_out, open(os.path.join("results", "confirmed_test.json"), "w"), indent=1)
        print(f"§75: {len(_out)} carte con vendite confermate rifatte", flush=True)
    except Exception as ex:                               # a measurement never stops the build
        print("§75: misura non riuscita:", ex, flush=True)



def why(pg, r):
    if pg >= 0.5:
        return None
    return "molto sotto il valore: possibile carta rovinata, falso o voto sbagliato" if r < 0 else \
        "molto sopra il valore: possibile lotto, asta gonfiata o Best Offer"


# PSA populations per grade from tcgcharts (D77): display and capitalisation only, never in the value
tc_cards = os.path.join(HERE, "..", "data", "raw", "tcgcharts", "cards.json")
POP = {cid_: m.get("pop") or {} for cid_, m in json.load(open(tc_cards)).items()} if os.path.exists(tc_cards) else {}
# D257: 1st Edition and Shadowless printings have no tcgcharts population; the GemRate edition rows (D141) have one.
# Display and capitalisation only, like the rest of POP; ambiguous rows (two with the same number and printing) are skipped.
GR_TOTAL = {}
_gr = os.path.join(HERE, "..", "data", "raw", "gemrate", "sets.json")
if os.path.exists(_gr):
    _seen = {}
    for _st, _e in json.load(open(_gr)).items():
        for _r in _e.get("rows", []):
            _v = {"1st Edition": "1st", "Shadowless": "shadowless"}.get(_r.get("parallel"))
            if _v:
                _k = f"{_e.get('set') or _st}-{_r.get('card_number')}/{_v}"
                _seen[_k] = None if _k in _seen else _r
    for _k, _r in _seen.items():
        if _r and not POP.get(_k):
            POP[_k] = {str(g): _r.get(f"g{g}") for g in (10, 9, 8, 7) if _r.get(f"g{g}")}
            GR_TOTAL[_k] = _r.get("card_total_grades")
# D261: any other card without a tcgcharts population takes it from the GemRate row the tap matched (one row only)
_tp0 = os.path.join(HERE, "..", "data", "raw", "gemrate", "tap.json")
if os.path.exists(_tp0):
    for _k, _v in json.load(open(_tp0)).items():
        if not POP.get(_k) and _v.get("total"):
            POP[_k] = {str(g): _v[f"psa{g}"] for g in (10, 9, 8, 7) if _v.get(f"psa{g}")}
            GR_TOTAL.setdefault(_k, _v["total"])
_phase("checks_and_metadata")
out_cards = []
# D141: 1st Edition and Shadowless printings estimated by the engine get a page of their own; their base becomes "Unlimited"
# D369: bases kept only so their variants have a page (name, set, picture); never priced or listed themselves
_meta_p = os.path.join(HERE, "data", "cards_meta.json")
catalog_meta = [c for c in (json.load(open(_meta_p)) if os.path.exists(_meta_p) else [])]
_by_id = {c["id"]: c for c in catalog_meta}
_by_id.update({c["id"]: c for c in catalog})
VARIANT_NAME = {"1st": "1st Edition", "shadowless": "Shadowless", "reverse": "Reverse Foil", "norarity": "No Rarity Symbol", "masterball": "Master Ball Reverse",  # D337
                "1st-shadowless": "1st Edition", "1st-red": "1st Edition, Red Cheeks",
                "1st-yellow": "1st Edition, Yellow Cheeks", "shadowless-red": "Shadowless, Red Cheeks", "shadowless-yellow": "Shadowless, Yellow Cheeks"}
variants = [dict(_by_id[v.split("/")[0]], id=v, n=f'{_by_id[v.split("/")[0]]["n"]} ({VARIANT_NAME.get(v.split("/")[1], v.split("/")[1])})', variant=v.split("/")[1])
            for v in cards if "/" in v and v.split("/")[0] in _by_id]
# D295 (§61b, variant Q2), D308 (§65, variant P: only sales with genuine probability >= 0.5): the SlabRange = where 8
# sales in 10 of the card x grade landed, against the value of the week
# before (venue gap included): 10th and 90th percentile of those errors over the last 52 weeks, mixed with the same of its
# site era x grade band as (n q_card + 10 q_group) / (n + 10). Old fallback (D224) when the group has no errors.
SR_TIE = 10.0
_SR = {}
_NOTCRED = set()        # D332: the clean sales of the last 52 weeks the engine does not believe genuine (index labels)
try:
    _cl = clean.loc[(clean["week"] >= max(W - 52, 1)) & (clean["week"] < W), ["card", "grade", "week", "price", "venue", "day"]]
    _gi = np.array([GRADES.index(int(g)) for g in _cl["grade"]])
    _vx = np.where(_cl["venue"].to_numpy() == "auction", 1, np.where(_cl["venue"].to_numpy() == "fixed", 2, 0))
    _cc, _ww = _cl["card"].to_numpy().astype(int), _cl["week"].to_numpy().astype(int)
    _err = np.log(_cl["price"].to_numpy()) - (est[_ww - 1, _cc, _gi] + np.asarray(lvm.offs)[_vx])
    _ok = np.isfinite(_err)
    # D308 (§65, variant P): only the sales the engine believes genuine (probability >= 0.5) count in the percentiles
    from collections import Counter as _Ctr
    _low = _Ctr()
    for _i, _f in enumerate(lvm.fit):
        if _f is None:
            continue
        for _o, _p in zip(lvm.obs[_i], _f["pgen"]):
            if _p < 0.5:
                _low[(_i, int(_o["g"]), round(float(_o["t"]) * 7, 2), round(float(_o["y"]), 6))] += 1
    _keep = np.ones(len(_cl), dtype=bool)
    for _r, _k in enumerate(zip(_cc, _gi, _cl["day"].to_numpy(), np.round(np.log(_cl["price"].to_numpy()), 6))):
        _k = (int(_k[0]), int(_k[1]), round(float(_k[2]), 2), float(_k[3]))
        if _low[_k] > 0:
            _low[_k] -= 1
            _keep[_r] = False
    print(f"D308: SlabRange senza {int((~_keep).sum())} vendite non credibili", flush=True)
    # D332: the same test over the 13 weeks of the review (D98), this week included
    _low2 = _Ctr()
    for _i, _f in enumerate(lvm.fit):
        if _f is not None:
            for _o, _p in zip(lvm.obs[_i], _f["pgen"]):
                if _p < 0.5:
                    _low2[(_i, int(_o["g"]), round(float(_o["t"]) * 7, 2), round(float(_o["y"]), 6))] += 1
    _c13 = clean.loc[clean["week"] >= W - 13, ["card", "grade", "day", "price"]]
    for _ix, _a, _b, _d, _pr in zip(_c13.index, _c13["card"].to_numpy(), _c13["grade"].to_numpy(), _c13["day"].to_numpy(), _c13["price"].to_numpy()):
        _k = (int(_a), GRADES.index(int(_b)), round(float(_d), 2), round(float(np.log(_pr)), 6))
        if _low2[_k] > 0:
            _low2[_k] -= 1
            _NOTCRED.add(_ix)
    print(f"D332: {len(_NOTCRED)} vendite non credibili fuori dal controllo di revisione", flush=True)
    _ok = _ok & _keep
    _grp = np.array(["Giappone" if cards[k].startswith("ja:") else "Cina" if cards[k].startswith("zh:") else series_of(cards[k].split("/")[0]) for k in _cc], dtype=object)
    _band = np.minimum(_gi, 2)
    _ef = pd.DataFrame(dict(c=_cc[_ok], gi=_gi[_ok], grp=_grp[_ok], band=_band[_ok], e=_err[_ok]))
    _qg = {k: np.quantile(v.to_numpy(), [0.1, 0.9]) for k, v in _ef.groupby(["grp", "band"])["e"]}
    for (c_, gi_), v in _ef.groupby(["c", "gi"])["e"]:
        _SR[(int(c_), int(gi_))] = (len(v), np.quantile(v.to_numpy(), [0.1, 0.9]))
    print(f"D295: SlabRange da {len(_ef)} scarti, {len(_qg)} gruppi era x fascia", flush=True)
except Exception as ex:                                   # never stops the build: the D224 range stays
    print("D295: SlabRange per carta non calcolato:", ex, flush=True)
    _qg = {}


def _slabrange(i, gi, now, fallback):
    k = (("Giappone" if cards[i].startswith("ja:") else "Cina" if cards[i].startswith("zh:") else series_of(cards[i].split("/")[0])), min(gi, 2))
    if k not in _qg:
        return fallback
    n, q = _SR.get((i, gi), (0, np.zeros(2)))
    lo, hi = (n * q + SR_TIE * _qg[k]) / (n + SR_TIE)
    if lo > 0 or hi < 0:                                  # D304: a SlabRange that leaves out the Slabprice is never shown
        return fallback
    return round(float(np.exp(now + lo)), 2), round(float(np.exp(now + hi)), 2)


# Index once. GroupBy.indices preserves row order and iloc retains the labels used by D332.
_card_sizes = clean["card"].value_counts(sort=False).to_dict()
_first_weeks = clean.groupby("card", sort=False)["week"].min().to_dict()
_grade_rows = clean.groupby(["card", "grade"], sort=False).indices
_grade_data = clean[["week", "day", "venue", "price", "cert"]]
_day30 = clean["day"].max() - 30
_old_counts = clean.loc[clean["week"] <= W - 53].groupby(["card", "grade"], sort=False).size().to_dict()
_removed_rows = removed.groupby("card", sort=False).indices
for c in catalog + variants:
    i = cid.get(c["id"])
    if i is None or _card_sizes.get(i, 0) < MIN_SALES or lvm.fit[i] is None:
        continue
    first_w = int(_first_weeks[i])
    g_out = []
    for gi, g in enumerate(GRADES):
        now, s_now = est[-1, i, gi], sd[-1, i, gi]
        hist = [[wk(w), round(float(np.exp(est[w, i, gi])), 2), round(float(np.exp(est[w, i, gi] - Z * sd[w, i, gi])), 2),
                 round(float(np.exp(est[w, i, gi] + Z * sd[w, i, gi])), 2)]
                for w in range(first_w, W) if np.isfinite(est[w, i, gi])]
        _grade_sales = _grade_data.iloc[_grade_rows.get((i, g), [])]
        _recent = _grade_sales.loc[_grade_sales["week"] >= W - 13]
        n_g = len(_grade_sales)
        n13 = len(_recent)
        rec = _recent.loc[:, "price"]
        rec = rec[~rec.index.isin(_NOTCRED)]              # D332: a $32 "Charizard PSA 10" the engine rejected does not put the value under review
        med13 = float(rec.median()) if len(rec) else None
        if REVIEW_RECENT and len(rec):                    # D204 test: 30 days if >= 5 sales, else the last 5 of the 13 weeks
            _r = _recent.sort_values("day")
            _r = _r[~_r.index.isin(_NOTCRED)]
            _d30 = _r.loc[_r["day"] >= _day30, "price"]
            med13 = float((_d30 if len(_d30) >= 5 else _r["price"].tail(5)).median())
        # D98: an estimate more than 2x away from the median of its own sales of the last 13 weeks is not shown
        off = bool(med13 and abs(float(now) - np.log(med13)) > np.log(2))
        # D226: eBay (>= 2 sales) and the auction houses (>= 1) of the last 13 weeks more than 5x apart: not the same card
        # and grade for sure (another printing under the same number, or a wrong record); the grade goes under review
        _v13 = _recent.loc[:, ["price", "venue"]]
        _eb, _au = _v13.loc[_v13["venue"] == "ebay", "price"], _v13.loc[_v13["venue"] != "ebay", "price"]
        venue_split = [round(float(_eb.median()), 2), round(float(_au.median()), 2)] if len(_eb) >= 2 and len(_au) >= 1 and abs(np.log(_au.median() / _eb.median())) > np.log(5) else None
        off = off or bool(venue_split)
        stale = False
        # D141: no sales in 13 weeks and more than 2x away from the last credible sale: not shown either (the page shows that sale)
        if not n13:
            _ok = [o for o, p_ in zip(lvm.obs[i], lvm.fit[i]["pgen"]) if o["g"] == gi and p_ > 0.5]
            if _ok and abs(float(now) - _ok[-1]["y"]) > np.log(2):
                off = stale = True
        # D161: a change is shown only when the grade already had 3 sales of its own at the start of the period
        _mine = _grade_sales.loc[:, "week"]
        ch30 = round(float(np.exp(now - est[-5, i, gi]) - 1), 4) if (_mine <= W - 5).sum() >= 3 and np.isfinite(est[-5, i, gi]) else None
        ch90 = round(float(np.exp(now - est[-14, i, gi]) - 1), 4) if (_mine <= W - 14).sum() >= 3 and np.isfinite(est[-14, i, gi]) else None
        if off or stale:                                  # D211: no change shown on an estimate the page does not show
            ch30 = ch90 = None
        _m30 = _grade_sales["day"] >= _day30
        _p30 = _grade_sales.loc[_m30, "price"].to_numpy()
        _e30 = distinct_slabs(_grade_sales.loc[_m30 & (_grade_sales["venue"] == "ebay"), "cert"])    # D303: eBay sales only; D378: different copies
        _s30 = distinct_slabs(_grade_sales.loc[_m30, "cert"])                # D378: a copy resold in the window counts once
        _s13 = distinct_slabs(_recent.loc[:, "cert"])
        _days_g = _grade_sales.loc[:, "day"]
        last_sale = str((t0 + pd.Timedelta(days=float(_days_g.max()))).date()) if len(_days_g) else None   # D232
        _sb = Z * float(np.sqrt(s_now ** 2 + params.sigma_e ** 2 + params.sigma_q ** 2))
        g_out.append(dict(grade=g, value=round(float(np.exp(now)), 2), lo=round(float(np.exp(now - Z * s_now)), 2),
                          hi=round(float(np.exp(now + Z * s_now)), 2), ch30=ch30,
                          ch90=ch90, pop=POP.get(c["id"], {}).get(str(g)) or POP.get(c["id"], {}).get(g), sales_all=n_g,
                          sales90=_s13, last_sale=last_sale, tier=TIERS[int(tier_of(n13, Z * s_now))],      # confidence tier (D47)
                          med90=round(med13, 2) if med13 else None, off=off, stale=stale, venue_split=venue_split,
                          # D208: how far a sale of the last 13 weeks usually lands from the value (median |log|), on all of them
                          disp90=round(float(np.median(np.abs(np.log(rec.to_numpy()) - float(now)))), 4) if n13 >= 5 else None,
                          # D223: share of those sales within 15% of the value (13 weeks, >= 5 sales)
                          in15=round(float(np.mean(np.abs(np.log(rec.to_numpy()) - float(now)) <= np.log(1.15))), 3) if n13 >= 5 else None,
                          # D223: the real sales of the last 30 days (count; 10th, 25th, 75th, 90th percentile with >= 5)
                          n30=_s30, n30e=_e30, q30=[round(float(x), 2) for x in np.percentile(_p30, [10, 25, 75, 90])] if len(_p30) >= 5 else None,
                          # D224, D295: the SlabRange = where 8 sales in 10 land (see _slabrange); the D224 formula is the fallback
                          **dict(zip(("slo", "shi"), _slabrange(i, gi, float(now), (round(float(np.exp(now - _sb)), 2),
                                                                                     round(float(np.exp(now + _sb)), 2))))),
                          history=hist))
    ob, pg = lvm.obs[i], lvm.fit[i]["pgen"]
    sl = []
    for o, p_ in zip(ob, pg):
        gi = o["g"]
        w = min(int(o["t"]), W - 1)
        sl.append(dict(date=day(o["t"] * 7), grade=GRADES[gi], price=round(float(np.exp(o["y"])), 2),
                       venue={0: "eBay", 1: "Casa d'aste", 2: "Prezzo fisso"}[o.get("v", int(o["a"]))], cert=bool(o["k"]), pgen=round(float(p_), 3),
                       why=why(p_, o["y"] - est[w, i, gi])))
    rem = removed.iloc[_removed_rows.get(i, [])]
    excluded = [dict(date=day(d_), grade=int(g), price=round(float(p), 2), why=r)
                for d_, g, p, r in zip(rem["day"], rem["grade"], rem["price"], rem["reason"])]
    out_cards.append(dict(lang=c.get("lang", "en"), en=c.get("en"), en_same=c.get("en_same"), en_ext=c.get("en_ext"), id=c["id"], **_shown(c), variant=c.get("variant"), base=c["id"].split("/")[0] if "/" in c["id"] else None, no=c["no"], tot=c.get("tot"), series=series_of(c["id"]),
                          rarity=c.get("r"), illustrator=c.get("ill"), img=hires.get(c["id"].split("/")[0]) or thumbs.get(c["id"].split("/")[0]) or c.get("img"),
                          thumb=thumbs.get(c["id"].split("/")[0]), grades=g_out, sales=sl, excluded=excluded, deals=[],
                          beta=round(float(lvm.fit[i]["theta"][4]), 3), n_sales=int(_card_sizes.get(i, 0))))

_phase("card_statistics")
_with_var = {c["base"] for c in out_cards if c.get("base")}
for c in out_cards:                                                # D141: the base printing says which one it is
    if c["id"] in _with_var:
        c["name"] += " (Unlimited)"
        c["variants"] = sorted(x["id"] for x in out_cards if x.get("base") == c["id"])
# D135: cards beyond the eBay budget (and Japanese printings) are in the catalogue without their listings checked
from slabwise.ebay_budget import monitored  # noqa: E402
_mon = monitored(json.load(open(os.path.join(HERE, "data", "cards.json"))), datetime.now(timezone.utc).strftime("%Y-%m-%d"))
for c in out_cards:
    if c["id"] not in _mon:
        c["deals_off"] = True
# deals from active eBay listings (D72): only listings with deal probability >= 0.5 reach the site
DEALS_MIN = 0.5
del _grade_data, _grade_rows, _removed_rows
lst_path = os.path.join(HERE, "..", "data", "raw", "ebay", "listings.json")
deals_asof, deal_stats = None, None
if os.path.exists(lst_path):
    from slabwise.deals import landed_eur, score  # noqa: E402
    L_ = json.load(open(lst_path))
    deals_asof = L_["asof"]
    certs_path = os.path.join(HERE, "data", "certs.json")
    known = json.load(open(certs_path))["certs"] if os.path.exists(certs_path) else {}
    rows_ = []
    for r in L_["listings"]:
        i = cid.get(r["card"])
        if i is None or lvm.fit[i] is None:
            continue
        gi = GRADES.index(r["grade"])
        if r.get("cert") and r["cert"] in known:                        # identity: the cert must agree with the title
            last = known[r["cert"]][-1]
            if last[1].split("/")[0] != r["card"] or last[2] != r["grade"]:
                continue
        cost = landed_eur(r["ask_usd"] * EUR, r["ship_usd"] * EUR, r.get("country"))
        rows_.append((r, i, gi, cost))
    if rows_:
        m_ = np.array([est[-1, i, gi] for _, i, gi, _ in rows_])
        s_ = np.array([sd[-1, i, gi] for _, i, gi, _ in rows_])
        pg_, pd_, deal_stats = score([r["ask_usd"] for r, *_ in rows_], [c["landed_eur"] / EUR for *_, c in rows_], m_, s_,
                                     [bool(r.get("cert")) for r, *_ in rows_], params.sigma_q)
        by_card = {c["id"]: c for c in out_cards}
        for (r, i, gi, cost), pg__, pd__, mm in zip(rows_, pg_, pd_, m_):
            if pd__ < DEALS_MIN or r["card"] not in by_card:
                continue
            if any(g_["grade"] == r["grade"] and (g_.get("off") or not g_["sales_all"]) for g_ in by_card[r["card"]]["grades"]):
                continue                                              # D98: no deal against an estimate under review
            by_card[r["card"]]["deals"].append(dict(grade=r["grade"], ask_usd=r["ask_usd"], cert=bool(r.get("cert")),
                                                    **{k: round(v, 2) if isinstance(v, float) else v for k, v in cost.items()},
                                                    value_eur=round(float(np.exp(mm)) * EUR, 2), p_gen=round(float(pg__), 3),
                                                    p_deal=round(float(pd__), 3), suspicious=False, url=r["url"], title=r["title"],
                                                    market=r["market"], seller_pct=r.get("seller_pct"), seller_n=r.get("seller_n"),
                                                    authenticity=r.get("authenticity", False), best_offer=r.get("best_offer", False)))
        for c in out_cards:
            c["deals"].sort(key=lambda d: -d["p_deal"])
    print("annunci", len(L_["listings"]), "valutati", len(rows_), "occasioni >= 0,5", sum(len(c["deals"]) for c in out_cards), deal_stats)

# eras: what we can say honestly without populations
roll = {}
for c in out_cards:
    r_ = roll.setdefault(c["series"], dict(series=c["series"], n=0, sales=0, ch30=[]))
    r_["n"] += 1
    r_["sales"] += c["n_sales"]
    if c["grades"][0]["ch30"] is not None:
        r_["ch30"].append(c["grades"][0]["ch30"])
indexes = {}


def index_stats(ser, basket):
    """D136: components with weight and contribution, returns, volatility, maximum drawdown (ser: log level by week)."""
    v = np.array([x for x in ser if np.isfinite(x)])
    lv = np.exp(v - v[-1])                                   # level relative to today
    weeks = [w for w in range(len(ser)) if np.isfinite(ser[w])]
    ret = {f"w{k}": round(float(1 / lv[-1 - k] - 1), 4) for k in (1, 4, 13, 26, 52) if len(v) > k}
    _y0 = [i for i, w in enumerate(weeks) if wk(w) >= f"{wk(weeks[-1])[:4]}-01-01"]
    if _y0 and _y0[0] > 0:
        ret["ytd"] = round(float(1 / lv[_y0[0] - 1] - 1), 4)
    d = np.diff(v)[-26:]
    vol = round(float(np.std(d, ddof=1) * np.sqrt(52)), 4) if len(d) > 4 else None
    peak = np.maximum.accumulate(v)
    i = int(np.argmin(v - peak))
    mdd = dict(value=round(float(np.exp(v[i] - peak[i]) - 1), 4), at=wk(weeks[i]), peak=wk(weeks[int(np.argmax(v[:i + 1]))]))
    n = len(basket)
    comps = []
    for c, g in basket:
        now, then = est[W - 1, c, g], est[W - 5, c, g]
        ch = float(now - then) if np.isfinite(now) and np.isfinite(then) else None
        comps.append(dict(id=cards[c], grade=GRADES[g], weight=round(1 / n, 4), value=round(float(np.exp(now))) if np.isfinite(now) else None,
                          ch4=round(float(np.exp(ch) - 1), 4) if ch is not None else None, contrib=round(ch / n, 4) if ch is not None else None))
    comps.sort(key=lambda x: -abs(x["contrib"] or 0))
    _ch = [np.log1p(x["ch4"]) for x in comps if x["ch4"] is not None]
    margin4 = round(float(1.96 * np.std(_ch, ddof=1) / np.sqrt(len(_ch))), 4) if len(_ch) >= 5 else None   # D262: 95% margin of the 4-week move
    return dict(returns=ret, vol=vol, mdd=mdd, components=comps, margin4=margin4)


def publish(idx, e, kind, label):
    """One published index (D121, D136), on the common base week when it exists there, else on its own first week."""
    ser = idx.series(e, W)
    if np.isfinite(ser).sum() < INDEX_MIN_WEEKS:
        return None
    b = index_base_w if np.isfinite(ser[index_base_w]) else int(np.argmax(np.isfinite(ser)))
    ser = ser - ser[b]
    pts = [[wk(w), round(float(100 * np.exp(v)), 2)] for w, v in enumerate(ser) if np.isfinite(v)]
    basket = next((bk for w_, e_, bk in reversed(idx.history) if e_ == e), [])
    return dict(kind=kind, label=label, base=wk(b), points=pts, sizes=[[wk(w_), len(bk)] for w_, e_, bk in idx.history if e_ == e], ch30=round(pts[-1][1] / pts[max(0, len(pts) - 5)][1] - 1, 4),
                basket=[f"{cards[c]} PSA {GRADES[g]}" for c, g in basket], **index_stats(ser, basket))


_ser = {e: eidx.series(e, W) for e in range(len(series_names))}
# §58 (D263) Q4: at each rebalance of the last 52 weeks, the 95% margin of the 4-week change of the basket's items
index_margin = {}
for _w, _e, _bk in eidx.history:
    if _w >= max(4, W - 52) and _bk:
        _ch = [est[_w, c, g] - est[_w - 4, c, g] for c, g in _bk if np.isfinite(est[_w, c, g]) and np.isfinite(est[_w - 4, c, g])]
        if len(_ch) >= 5:
            index_margin.setdefault(series_names[_e], []).append([wk(_w), round(float(1.96 * np.std(_ch, ddof=1) / np.sqrt(len(_ch))), 4)])
if os.environ.get("SLABWISE_IX_ARMS") == "1":          # §69 and §78 (D384, D385): every arm after the loop, same counts
    from slabwise.model import GRADE_INDEX as _GI_A  # noqa: E402
    _ak = clean["card"].to_numpy().astype(np.int64) * 4 + np.array([_GI_A[int(g_)] for g_ in clean["grade"]])
    _at = clean["day"].to_numpy() / 7.0

    def _arm_counts(w, reb=13):
        m = (_at > w - reb) & (_at <= w + 1)
        k_, n_ = np.unique(_ak[m], return_counts=True)
        return {(int(x // 4), int(x % 4)): int(n) for x, n in zip(k_, n_)}

    _qgx = np.array([-1 if is_promo(c) or series_of(c.split("/")[0]) not in series_names else series_names.index(series_of(c.split("/")[0])) for c in cards])
    _qgA = np.array([-1 if is_asian(c) or is_promo(c) else series_names.index(ix_group(c)) for c in cards])   # D250, as aidx
    _arms = {"A": EraIndex(np.where(_qgA >= 0, 0, -1), 1, k=60, quota=_qgA),          # §69 A: today's SlabDex (English)
             "Q": EraIndex(np.where(_qgx >= 0, 0, -1), 1, k=60, quota=_qgx),        # §69 Q: every language in its era
             "E": EraIndex(ser_id, len(series_names), k=int(os.environ.get("SLABWISE_IX_K", "40")), quota=_eq),   # §78 sample
             "ET": EraIndex(ser_id, len(series_names), k=int(os.environ.get("SLABWISE_IX_K", "40")), quota=_eq, tol=1.5),
             "AT": EraIndex(np.where(_qgA >= 0, 0, -1), 1, k=60, quota=_qgA, tol=1.5)}
    for _x in _arms.values():
        _x.counts_fn = _arm_counts
    for _w in range(W):
        for _x in _arms.values():
            _x.update(_w, lvm, est[_w])
    _f = lambda xs: [None if not np.isfinite(v) else float(v) for v in xs]   # noqa: E731

    def _bk(ix):
        return [[int(w_), int(e_), [[int(c), int(g)] for c, g in b_]] for w_, e_, b_ in ix.history]
    os.makedirs(os.path.join(HERE, "..", "results", "ix_arms"), exist_ok=True)
    json.dump(dict(weeks=[str((t0 + pd.Timedelta(weeks=w + 1)).date()) for w in range(W)], series_names=series_names,
                   lang=["ja" if c.startswith("ja:") else "zh" if c.startswith("zh:") else "en" for c in cards],
                   zh_priced=int(sum(1 for i, c in enumerate(cards) if c.startswith("zh:") and np.isfinite(est[W - 1, i]).any())),
                   A=_f(_arms["A"].series(0, W)), Q=_f(_arms["Q"].series(0, W)), AT=_f(_arms["AT"].series(0, W)),
                   E={n: _f(_arms["E"].series(i, W)) for i, n in enumerate(series_names)},
                   ET={n: _f(_arms["ET"].series(i, W)) for i, n in enumerate(series_names)},
                   baskets={k: _bk(v) for k, v in _arms.items()},
                   counts={str(w_): {f"{c}:{g}": n for (c, g), n in _arm_counts(w_).items()} for w_ in sorted({h[0] for h in _arms["E"].history})},
                   est_m4={str(w_): {f"{c}:{g}": [None if not np.isfinite(est[w_, c, g]) else float(est[w_, c, g]),
                                                   None if w_ < 4 or not np.isfinite(est[w_ - 4, c, g]) else float(est[w_ - 4, c, g])]
                                      for k_ in ("E", "ET", "A", "AT") for ww, ee, bb in _arms[k_].history if ww == w_ for c, g in bb}
                           for w_ in sorted({h[0] for h in _arms["E"].history})}),
              open(os.path.join(HERE, "..", "results", "ix_arms", "series.json"), "w"))
    print("§69/§78: bracci scritti in results/ix_arms/series.json", flush=True)
INDEX_MIN_WEEKS = 26                                       # D121: a series index is shown once it has half a year
_first = [int(np.argmax(np.isfinite(v))) for e_, v in _ser.items() if np.isfinite(v).sum() >= INDEX_MIN_WEEKS
          and series_names[e_] != "Cina"]           # D339: the young Chinese series must not move the common base of the others
index_base_w = max(_first) if _first else 0                # D121: one common base, 100 on the same week for every series
for e, name in enumerate(series_names):
    ser = _ser[e]
    if np.isfinite(ser).sum() < INDEX_MIN_WEEKS:
        continue
    if name == "Cina" and os.environ.get("SLABWISE_IX_CINA") != "1":   # D339: hidden until §69 and 10 priced Chinese cards
        continue
    ser = ser - ser[index_base_w] if np.isfinite(ser[index_base_w]) else ser
    pts = [[wk(w), round(float(100 * np.exp(v)), 2)] for w, v in enumerate(ser) if np.isfinite(v)]
    last_basket = next((b for w_, e_, b in reversed(eidx.history) if e_ == e), [])
    indexes[name] = dict(points=pts, ch30=round(pts[-1][1] / pts[max(0, len(pts) - 5)][1] - 1, 4),
                         basket=[f"{cards[c]} PSA {GRADES[g]}" for c, g in last_basket], **index_stats(ser, last_basket),
                         sizes=[[wk(w_), len(bk)] for w_, e_, bk in eidx.history if e_ == e])
# D296: the grade indices of each era (PSA 10, PSA 9, PSA 8 voices only, §59), on the same base as the era indices
indexes_grade = {}
for e, name in enumerate(series_names):
    row = {}
    for g_, gx in gidx.items():
        ser = gx.series(e, W)
        if np.isfinite(ser).sum() < INDEX_MIN_WEEKS:
            continue
        b_ = index_base_w if np.isfinite(ser[index_base_w]) else int(np.argmax(np.isfinite(ser)))
        ser = ser - ser[b_]
        pts = [[wk(w), round(float(100 * np.exp(v)), 2)] for w, v in enumerate(ser) if np.isfinite(v) and w >= b_]
        if len(pts) < 2:
            continue
        st = index_stats(ser[b_:], next((b for w_, e_, b in reversed(gx.history) if e_ == e), []))
        row[str(g_)] = dict(points=pts, base=pts[0][0], returns=st["returns"], vol=st["vol"], mdd=st["mdd"],
                            seats=len(gx.basket[e]), components=st["components"][:12])
    if row:
        indexes_grade[name] = row


def grade_ix_change(name, g, k):
    """D296: change of the PSA g index of an era over the last k weeks (None when it has no index or no data)."""
    if name is None or g not in gidx:
        return None
    ser = gidx[g].series(series_names.index(name), W)
    return round(float(np.exp(ser[-1] - ser[-1 - k]) - 1), 4) if len(ser) > k and np.isfinite(ser[-1]) and np.isfinite(ser[-1 - k]) else None


for c in out_cards:                                     # D296: each grade against the index of its era in the same grade
    _n = ix_group(c["id"]) if c["id"] in cid else None
    for g in c["grades"]:
        if _n is None or g["grade"] not in gidx or g.get("off"):
            continue
        i_, gi_ = cid[c["id"]], GRADES.index(g["grade"])
        _old = int(_old_counts.get((i_, g["grade"]), 0))
        g["ch1y"] = (round(float(np.exp(est[-1, i_, gi_] - est[-53, i_, gi_]) - 1), 4)          # same rule as ch30 (D161)
                     if W > 53 and _old >= 3 and np.isfinite(est[-53, i_, gi_]) and np.isfinite(est[-1, i_, gi_]) else None)
        g["vs_ix"] = dict(era=_n, ch30=grade_ix_change(_n, g["grade"], 4), ch90=grade_ix_change(_n, g["grade"], 13),
                          ch1y=grade_ix_change(_n, g["grade"], 52))
# D137: PSA graded total per card (all grades), for the share of 10s on the card page
_TCP = json.load(open(tc_cards)) if os.path.exists(tc_cards) else {}
for c in out_cards:
    c["psa_total"] = (_TCP.get(c["id"]) or {}).get("psa_population") or GR_TOTAL.get(c["id"])   # D257
# D165, D209: price for rarity (PSA only). log PSA 10 value on log PSA 10 population, one slope for all and a level for each
# era and language (groups of at least 8 cards); x = value / value expected for its population, in its group.
# Hidden gem (D209): x < 0.5 and a PSA 10 population at or below the median of its group. Only PSA 10 grades with at least
# 3 sales in 13 weeks and not in review.
_rr = []
for c in out_cards:
    g10 = next((g for g in c["grades"] if g["grade"] == 10), None)
    try:
        pop10 = float(g10["pop"]) if g10 and g10.get("pop") else 0
    except (TypeError, ValueError):
        pop10 = 0
    if g10 and pop10 > 0 and g10["sales90"] >= 3 and not g10.get("off"):
        _rr.append((c, np.log(pop10), np.log(g10["value"]), (c.get("lang") == "ja", c["series"])))
_cnt = {}
for r in _rr:
    _cnt[r[3]] = _cnt.get(r[3], 0) + 1
_rr = [r for r in _rr if _cnt[r[3]] >= 8]
rarity_fit = None
if len(_rr) >= 30:
    _x = np.array([r[1] for r in _rr]); _y = np.array([r[2] for r in _rr])
    _G = sorted(set(r[3] for r in _rr))
    _X = np.column_stack([_x] + [[1.0 if r[3] == k else 0.0 for r in _rr] for k in _G])
    _beta = np.linalg.lstsq(_X, _y, rcond=None)[0]
    _res = _y - _X @ _beta
    _med = {k: float(np.median([r[1] for r in _rr if r[3] == k])) for k in _G}
    for (c, lx, _, k), e in zip(_rr, _res):
        c["rarity_price"] = dict(x=round(float(np.exp(e)), 3), pop10=int(round(float(np.exp(lx)))),
                                 pop10_med=int(round(float(np.exp(_med[k])))), gem=bool(np.exp(e) < 0.5 and lx <= _med[k]))
    # Japanese against English at equal PSA 10 population (one line for all, as in D165): the note on the Japan page
    _b1, _a1 = np.polyfit(_x, _y, 1)
    _r1 = _y - (_a1 + _b1 * _x)
    _ja = [e for r, e in zip(_rr, _r1) if r[3][0]]
    _en = [e for r, e in zip(_rr, _r1) if not r[3][0]]
    rarity_fit = dict(n=len(_rr), slope=round(float(_beta[0]), 3), groups=len(_G),
                      gems=sum(1 for c, *_ in _rr if c["rarity_price"]["gem"]), n_ja=len(_ja),
                      ja_vs_en=round(float(np.exp(np.mean(_ja) - np.mean(_en))), 3) if _ja and _en else None)
    print("prezzo per rarità", rarity_fit)
# D386 (§69 passed): the SlabDex takes every language, the Japanese and Chinese printings in the seats of their era (D250
# quotas, 60 voices); the English-only one stays as "SlabDex inglese". Both after the loop, with the window's sales counted
# from the cleaned sales, as measured in §69 (the in-loop aidx stays in the saved state, no longer published)
from slabwise.model import GRADE_INDEX as _GI_SD  # noqa: E402
_sd_key = clean["card"].to_numpy().astype(np.int64) * 4 + np.array([_GI_SD[int(g_)] for g_ in clean["grade"]])
_sd_t = clean["day"].to_numpy() / 7.0


def _sd_counts(w, reb=13):
    m = (_sd_t > w - reb) & (_sd_t <= w + 1)
    k_, n_ = np.unique(_sd_key[m], return_counts=True)
    return {(int(x // 4), int(x % 4)): int(n) for x, n in zip(k_, n_)}


_qg_all = np.array([-1 if is_promo(c) or series_of(c.split("/")[0]) not in series_names else series_names.index(series_of(c.split("/")[0])) for c in cards])
_qg_en = np.array([-1 if is_asian(c) or is_promo(c) else series_names.index(ix_group(c)) for c in cards])
_sd_all = EraIndex(np.where(_qg_all >= 0, 0, -1), 1, k=int(os.environ.get("SLABWISE_IX_KALL", "60")), quota=_qg_all)
_sd_en = EraIndex(np.where(_qg_en >= 0, 0, -1), 1, k=int(os.environ.get("SLABWISE_IX_KALL", "60")), quota=_qg_en)
for _x in (_sd_all, _sd_en):
    _x.counts_fn = _sd_counts
for _w in range(W):
    _sd_all.update(_w, lvm, est[_w])
    _sd_en.update(_w, lvm, est[_w])
index_all = publish(_sd_all, 0, "generale", "Generale")
index_all_en = publish(_sd_en, 0, "generale", "SlabDex inglese")
_set_label = {}
for c in cards:
    _set_label.setdefault(_set_of(c), next((x["set"] for x in catalog if x["id"] == c), _set_of(c)))
index_sets = {k: v for k, v in ((s_, publish(sidx, e, "set", _set_label.get(s_, s_))) for e, s_ in enumerate(set_names)) if v}
print("indice generale", index_all and index_all["points"][-1], "indici di set", list(index_sets))
# D324: one index per Pokémon with more than 10 cards in the catalogue (English and Japanese, forms and trainers' Pokémon
# included, printings with their base card): the 10 most traded voices, at most 2 grades of one card, equal weights,
# rebalanced every 13 weeks like the era indices. Computed after the weekly loop from the stored values, so the baskets
# are chosen with today's genuineness probabilities of the past sales.
import re  # noqa: E402
from collections import Counter  # noqa: E402
_PK_PRE = re.compile(r"^(?:Mega|Dark|Light|Shining|Radiant|Alolan|Galarian|Hisuian|Paldean|Rocket's|Team Rocket's|"
                     r"[A-Z][a-z]+'s|N's|Lt\. Surge's)\s+")
_PK_SUF = re.compile(r"\s+(?:ex|EX|GX|V|VMAX|VSTAR|V-UNION|LV\.?X|BREAK|Prime|LEGEND|δ|☆|Star|[XY])\b.*$")


def pokemon_of(name):
    n = re.sub(r"\s*\(.*?\)", "", name or "").strip()
    n = _PK_PRE.sub("", n)
    return _PK_SUF.sub("", n).strip()


_pk_name = {}
for _c in catalog_meta + catalog:            # D369: a variant alone counts for its Pokémon, through its base's name
    _pk_name[_c["id"]] = pokemon_of(_c.get("n"))
for _c in catalog_ja:
    if not _c.get("pending"):
        _en = next((x for x in catalog if x["id"] == _c.get("en")), None)
        _pk_name[_c["id"]] = pokemon_of(_en["n"] if _en else (_c.get("n") or _c.get("name")))
_pk_count = Counter(v for k, v in _pk_name.items() if v and k not in {c["id"] for c in catalog_meta})   # D324 counts real cards
pokemon_names = sorted(k for k, v in _pk_count.items() if v > 10)
_pk_of = np.array([pokemon_names.index(_pk_name.get(c.split("/")[0])) if _pk_name.get(c.split("/")[0]) in pokemon_names else -1 for c in cards])
pkidx = EraIndex(_pk_of, len(pokemon_names), k=10, per_card=2, full_only=True)
# the window's sales are counted from the cleaned sales (after the identity checks): at the end of a run the engine
# keeps only the recent sales of each card, so their genuineness is not there for the older windows (17 Nov: with
# the engine's own list only Charizard and Pikachu filled 10 seats, and only from April 2026)
from slabwise.model import GRADE_INDEX as _GI_PK  # noqa: E402
_pk_rows = clean[clean["card"].map(lambda c_: _pk_of[int(c_)] >= 0)]
_pk_key = _pk_rows["card"].to_numpy().astype(np.int64) * 4 + np.array([_GI_PK[int(g_)] for g_ in _pk_rows["grade"]])
_pk_t = _pk_rows["day"].to_numpy() / 7.0


def _pk_counts(w):
    m = (_pk_t > w - pkidx.reb) & (_pk_t <= w + 1)
    k_, n_ = np.unique(_pk_key[m], return_counts=True)
    return {(int(x // 4), int(x % 4)): int(n) for x, n in zip(k_, n_)}


pkidx.counts_fn = _pk_counts
for _w in range(W):
    pkidx.update(_w, lvm, est[_w])
index_pokemon = {k: v for k, v in ((p_, publish(pkidx, e, "pokemon", f"Indice {p_}")) for e, p_ in enumerate(pokemon_names)) if v}
print("indici per Pokémon (D324)", len(index_pokemon), "su", len(pokemon_names), ":", sorted(index_pokemon))
for _c in out_cards:                                       # D324: the page lists a Pokémon's cards under its index
    _p = _pk_name.get(_c["id"].split("/")[0])
    if _p in index_pokemon:
        _c["pokemon"] = _p
# D359: the Market Cap of each Pokémon, computed once here (slabwise/pokemon_cap.py) and read by the RWND, the creator
# pack and the #pokemon page. P16: the 30-day change is split between prices and new slabs with the PSA populations of
# about 30 days ago, kept as a weekly snapshot in the private data (data/raw/tcgcharts/pop_snapshots/<date>.json)
from slabwise.pokemon_cap import pokemon_caps  # noqa: E402
_snap_dir = os.path.join(HERE, "..", "data", "raw", "tcgcharts", "pop_snapshots")
_pop_then = None
pokemon_cap_since = None
try:
    _snaps = sorted(f[:-5] for f in os.listdir(_snap_dir) if f.endswith(".json")) if os.path.isdir(_snap_dir) else []
    _old = [d_ for d_ in _snaps if 14 <= (asof - pd.Timestamp(d_).date()).days <= 45]   # the page names the date
    if _old:
        _best = min(_old, key=lambda d_: abs((asof - pd.Timestamp(d_).date()).days - 30))
        _pop_then = json.load(open(os.path.join(_snap_dir, _best + ".json")))
        pokemon_cap_since = _best
        print("Market Cap dei Pokémon (D359): popolazioni del", _best)
    if not _snaps or (asof - pd.Timestamp(_snaps[-1]).date()).days >= 7:
        os.makedirs(_snap_dir, exist_ok=True)
        json.dump({k_: v_ for k_, v_ in POP.items() if v_}, open(os.path.join(_snap_dir, f"{asof}.json"), "w"), separators=(",", ":"))
except (OSError, ValueError) as _e:
    print("Market Cap dei Pokémon (D359): istantanea delle popolazioni non letta:", _e)
_pop_read = {}
try:
    for _k, _m in json.load(open(tc_cards)).items():
        if _m.get("pop_at"):
            _ts = _m["pop_at"] / 1000 if _m["pop_at"] > 1e11 else _m["pop_at"]
            _pop_read[_k] = pd.Timestamp(_ts, unit="s").strftime("%Y-%m-%d")
except (OSError, ValueError, TypeError):
    pass
pokemon_cap = pokemon_caps(out_cards, _pop_then, pokemon_cap_since, _pop_read)
print("Market Cap dei Pokémon (D359):", len(pokemon_cap), "Pokémon; primo",
      next((k_ for k_, v_ in pokemon_cap.items() if v_["rank"] == 1), None))
rollups = [dict(series=r_["series"], n=r_["n"], sales=r_["sales"], ch30=round(float(np.median(r_["ch30"])), 4) if r_["ch30"] else None, cap=None, top3=None)
           for r_ in sorted(roll.values(), key=lambda x: ERAS.index(x["series"]) if x["series"] in ERAS else 99)]   # D154: in time order

# the stories of the week, from real sales only
# D182: only movements the site itself shows (ch30, D161: own sales at the start of the period), never the jump from a
# new card's prior; only grades with at least 3 recent sales of their own
def _story_ok(g):                       # also an established history: the 90-day change is shown (D161), so not a newcomer
    return g["sales90"] >= 3 and g.get("ch90") is not None and not g.get("off") and not g.get("stale")


from slabwise.stories import doubtful as _doubtful   # 1 Dec 2026 (spec 2026-12-beta-creator, H7): grades in doubt tell no story
_bad = {(c["id"], gr) for c in out_cards for gr in _doubtful(c)}
from slabwise.alert import card_alerts as _alerts   # D349, protocol §72c with the confirmed sales of D355: a warning, never a value
_n_al = 0
for _c in out_cards:
    for _g, _a in _alerts(_c).items():
        for _gr in _c["grades"]:
            if _gr["grade"] == _g:
                _gr["alert"] = _a
                _n_al += 1
print("D349: allerte prezzo accese", _n_al, flush=True)
_held = {cid for cid, _g in _bad}   # H7 judges the card, not the grade: a card with any grade in doubt stays out of the stories
print("voti in dubbio tenuti fuori dalle storie (H2, H3):", len(_bad), "carte:", len(_held))
cand = [(abs(g["ch30"]), c, gi) for c in out_cards for gi, g in enumerate(c["grades"])
        if g.get("ch30") is not None and g["hi"] / g["lo"] < 1.5 and _story_ok(g) and c["id"] not in _held]
stories = []
if cand:
    _, mc, mg = max(cand, key=lambda x: x[0])
    g = mc["grades"][mg]
    ch = g["ch30"]
    stories.append(dict(kind="mover", title="Lo slab del mese", card=mc["id"], grade=g["grade"], value=g["value"], lo=g["lo"], hi=g["hi"],
                        change7=round(float(ch), 4),
                        hook=f"{mc['name']} PSA {g['grade']}: {'+' if ch > 0 else '−'}{abs(ch) * 100:.0f}% in 30 giorni",
                        reel=dict(mode="trend", card=mc["id"], grade=g["grade"], prev=round(g["value"] / (1 + ch) * EUR), now=round(g["value"] * EUR), days=30)))
recent = str(asof - timedelta(days=60))
caught = [(s_["pgen"], c, s_) for c in out_cards for s_ in c["sales"] if s_["date"] >= recent and s_["pgen"] < 0.5
          and c["id"] not in _held]
if caught:
    pg_, cc, ss = min(caught, key=lambda x: x[0])
    stories.append(dict(kind="caught", title="Smascherata", card=cc["id"], grade=ss["grade"], price=ss["price"], pgen=ss["pgen"], why=ss["why"],
                        value=next(g["value"] for g in cc["grades"] if g["grade"] == ss["grade"]),
                        hook="Venduto a $" + f"{ss['price']:,.0f}".replace(",", ".") + ", ma per il nostro modello non è credibile"))
lad = [(c["grades"][0]["value"] / c["grades"][1]["value"], c) for c in out_cards
       if len(c["grades"]) > 1 and c["grades"][0]["grade"] == 10 and c["grades"][1]["grade"] == 9 and _story_ok(c["grades"][0]) and _story_ok(c["grades"][1])
       and c["id"] not in _held]
if lad:
    lr, lc = max(lad, key=lambda x: x[0])
    stories.append(dict(kind="ladder", title="Il salto di voto", card=lc["id"], ratio=round(lr, 2), v10=lc["grades"][0]["value"], v9=lc["grades"][1]["value"],
                        hook=f"{lc['name']}: un PSA 10 vale {lr:.1f} volte un PSA 9".replace(".", ",")))
def _nm(c):                              # a Japanese printing is named after its English twin in the reels
    if c.get("lang") == "ja" and c.get("en"):
        tw = next((x for x in out_cards if x["id"] == c["en"]), None)
        if tw:
            return tw["name"] + " giapponese"
    return c["name"]


# D184: two more stories (the biggest fall, the era that moved most) and the same five all week long
falls = [(g["ch30"], c, gi) for c in out_cards for gi, g in enumerate(c["grades"])
         if g.get("ch30") is not None and g["ch30"] < 0 and g["hi"] / g["lo"] < 1.5 and _story_ok(g) and c["id"] not in {x.get("card") for x in stories}
         and c["id"] not in _held]
if falls:
    _, fc, fg = min(falls, key=lambda x: x[0])
    g = fc["grades"][fg]
    ch = g["ch30"]
    stories.insert(1, dict(kind="mover", title="In discesa", card=fc["id"], grade=g["grade"], value=g["value"], lo=g["lo"], hi=g["hi"],
                           change7=round(float(ch), 4), hook=f"{_nm(fc)} PSA {g['grade']}: −{abs(ch) * 100:.0f}% in 30 giorni",
                           reel=dict(mode="trend", card=fc["id"], grade=g["grade"], prev=round(g["value"] / (1 + ch) * EUR), now=round(g["value"] * EUR), days=30)))
_em = []
for e_, ix_ in (indexes or {}).items():
    pts_ = (ix_ or {}).get("points") or []
    if len(pts_) > 4 and pts_[-5][1]:
        _em.append((pts_[-1][1] / pts_[-5][1] - 1, e_))
if _em:
    ech, era_ = max(_em, key=lambda x: abs(x[0]))
    ecap = sum(g["value"] * (g.get("pop") or 0) for c in out_cards if c["series"] == era_ and c["lang"] != "ja" for g in c["grades"]) if era_ != "Giappone" else \
        sum(g["value"] * (g.get("pop") or 0) for c in out_cards if c["lang"] == "ja" for g in c["grades"])
    stories.append(dict(kind="era", title="L'era della settimana", series=era_, change=round(float(ech), 4), cap=round(float(ecap)),
                        hook=f"Indice {era_}: {'+' if ech >= 0 else '−'}{abs(ech) * 100:.1f}% in 4 settimane".replace(".", ",")))
_monday = date.today() - timedelta(days=date.today().weekday())
_pp = os.path.join(HERE, "data", "pulse.json")
_old = json.load(open(_pp)) if os.path.exists(_pp) else None
_ids = {c["id"] for c in out_cards}
# H7: a week's frozen stories are chosen again if one of them now names a card in doubt
_fresh = bool(_old) and _old.get("monday") == str(_monday) and not any(x.get("card") in _held for x in _old.get("stories") or []) \
    and not any(cid in _held for r in _old.get("reels") or [] for cid in ([r.get("card")] + list(r.get("cards") or [])) if cid)
if _fresh and all(not x.get("card") or x["card"] in _ids for x in _old["stories"]):
    pulse = dict(week=_old["week"], stories=_old["stories"])                  # this week's stories are already chosen
else:
    pulse = dict(week=f"{asof - timedelta(days=6)}/{asof}", stories=stories)
    json.dump(dict(monday=str(_monday), **pulse), open(_pp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
venues = clean["venue"].value_counts().to_dict()
sold = {c["id"] for c in out_cards}
ja_pending = [dict(id=c["id"], **_shown(c), no=c["no"], tot=c.get("tot"), rarity=c.get("r"), illustrator=c.get("ill"),
                   img=c.get("img"), en=c.get("en"), en_same=c.get("en_same"), en_ext=c.get("en_ext"), series=series_of(c["id"]), source=c.get("source"),
                   sales=int(_card_sizes.get(cid[c["id"]], 0)) if c["id"] in cid else 0)
              for c in catalog_ja if c["id"] not in sold]
ENGINE = ("LVM v1.20" if params.grade_jump and params.step_t > 0 else "LVM v1.15" if params.step_t > 0 else "LVM v1.14") if params.step_prior and params.pop_steps else "LVM v1.10"      # shown in the seals (D105)
# D149: indices computed with the long history (protocol §29), when the daily run has written them
_if = os.path.join(HERE, "data", "index_full.json")
index_source = None
if os.environ.get("SLABWISE_INDEX_SELF") == "1" and os.environ.get("SLABWISE_TC_HISTORY") == "1":
    # D228: this run has the long history, so it trims its own indices (same rule as index_full_extract.py)
    from slabwise.index_full import extract as _extract_full
    _full = _extract_full(dict(indexes=indexes, index_all=index_all, index_sets=index_sets, asof=str(asof), index_base=wk(index_base_w)))
    json.dump(_full, open(_if, "w"), separators=(",", ":"))
    indexes, index_all, index_sets = _full["indexes"], _full["index_all"], _full["index_sets"]
    from slabwise.index_full import trim as _trim_full
    index_all_en = _trim_full(index_all_en, "generale")    # D386: the English SlabDex, trimmed like the other
    index_base_w = None
    index_source = dict(kind="storico", asof=_full.get("asof"), base=_full.get("index_base"))
elif os.path.exists(_if) and not os.environ.get("SLABWISE_TC_HISTORY") and os.environ.get("SLABWISE_INDEX_FULL", "1") == "1":
    _full = json.load(open(_if))
    if set(_full["indexes"]) <= set(series_names):          # D154: a file from the old groups is not used
        indexes, index_all, index_sets = _full["indexes"], _full["index_all"], _full["index_sets"]
        index_base_w = None
        index_source = dict(kind="storico", asof=_full.get("asof"), base=_full.get("index_base"))
    else:
        print("index_full.json ha gruppi diversi da quelli di oggi: indici senza storico")
# D262: "dal vivo". From the first sealed snapshot holding index levels (D105), the published index is the chain of the
# weekly changes as they were published and sealed that week; before it the line stays rebuilt with today's catalogue.
_seal_dir = os.path.join(HERE, "..", "data", "seals")
_seals = []
_live_from = (json.load(open(os.path.join(HERE, "data", "index_live.json"))).get("from")
              if os.path.exists(os.path.join(HERE, "data", "index_live.json")) else None)   # D265: null = not live yet
for _f in sorted(os.listdir(_seal_dir)) if os.path.isdir(_seal_dir) and _live_from else []:
    if _f.endswith(".json") and _f[:10] >= _live_from:
        try:
            _sj = json.load(open(os.path.join(_seal_dir, _f)))
        except ValueError:
            continue
        if _sj.get("indexes"):
            _seals.append(_sj["indexes"])


def live_chain(key, ix):
    """Replace the points from the first sealed week on with the chain of sealed weekly changes (D262); returns ix.
    Only the weekly changes are frozen: the level at the first sealed week is today's rebuilt one, so the line never jumps.
    Each seal holds the last weeks of every index as published that week; a week's change is taken from the first source
    (seals in date order, then this build) that has both that week and the week before it."""
    if not ix or not _seals or key not in _seals[0]:
        return ix
    pts = [list(p) for p in ix["points"]]
    first = dict(_seals[0][key])
    w0 = max(first)
    chain, prev = {w0: dict(pts).get(w0, first[w0])}, w0          # the rebuilt line and the live one meet at w0
    for sd in [dict(s_.get(key, [])) for s_ in _seals[1:]] + [dict(pts)]:
        ws = sorted(sd)
        for a_, b_ in zip(ws, ws[1:]):
            if a_ == prev and sd[a_]:
                chain[b_] = round(chain[a_] * sd[b_] / sd[a_], 2)
                prev = b_
    out = [p for p in pts if p[0] < w0] + [[w, chain[w]] for w in sorted(chain)]
    k100 = 100.0 / chain[w0] if chain[w0] else 1.0               # D311: every index is 100 on the day it goes live
    out = [[w, round(v * k100, 2)] for w, v in out]
    lv = [p[1] for p in out]
    ret = {f"w{k}": round(lv[-1] / lv[-1 - k] - 1, 4) for k in (1, 4, 13, 26, 52) if len(lv) > k}
    _y = [i for i, p in enumerate(out) if p[0] >= out[-1][0][:4] + "-01-01"]
    if _y and _y[0] > 0:
        ret["ytd"] = round(lv[-1] / lv[_y[0] - 1] - 1, 4)
    return dict(ix, points=out, live=w0, base=w0, returns=dict(ix.get("returns") or {}, **ret),
                ch30=round(lv[-1] / lv[max(0, len(lv) - 5)] - 1, 4))


if not os.environ.get("SLABWISE_OUT"):                     # test runs (§27, §58) compare rebuilt series only
    indexes = {k: live_chain(k, v) for k, v in indexes.items()}
    index_all = live_chain("tutto", index_all)
    index_all_en = live_chain("tutto_en", index_all_en)     # D386
    _lw = [v.get("live") for v in list(indexes.values()) + [index_all] if v and v.get("live")]
    if _lw and index_source:                                 # D311: the common base is the live start
        index_source = dict(index_source, base=min(_lw))
_ih = os.path.join(HERE, "data", "index_history.json")       # D138: rebuilt index history, only once §27 passed
index_history = json.load(open(_ih)) if os.path.exists(_ih) else None
# D194: the Slab-Meter, the market's temperature, from four facts of this build (no new data, no effect on prices)
def _main_grade(c):                       # the card's most traded grade with a shown 30-day change
    gs = [g for g in c["grades"] if g.get("ch30") is not None and not g.get("off") and not g.get("stale") and g.get("sales_all")]
    return max(gs, key=lambda g: g["sales90"]) if gs else None


_mg = [(c, _main_grade(c)) for c in out_cards if c["lang"] != "ja"]
_mg = [(c, g) for c, g in _mg if g]
_up = sum(1 for _, g in _mg if g["ch30"] > 0.005); _dn = sum(1 for _, g in _mg if g["ch30"] < -0.005)
_breadth = _up / max(1, _up + _dn)
_wk = clean.groupby("week").size()
_last = float(_wk.get(W - 2, 0)); _base = float(np.mean([_wk.get(w, 0) for w in range(W - 10, W - 2)]))   # the last full week against the 8 before
_vol = _last / _base if _base else 1.0
_hi = _lo = 0
for _c, _g in _mg:
    _h = [r[1] for r in (_g.get("history") or [])][-52:]
    if len(_h) >= 13:
        _hi += _h[-1] >= max(_h) * 0.999; _lo += _h[-1] <= min(_h) * 1.001
_hl = _hi / (_hi + _lo) if _hi + _lo else 0.5
_ix = (index_all or {}).get("points") or []
_ixch = _ix[-1][1] / _ix[-5][1] - 1 if len(_ix) > 4 and _ix[-5][1] else 0.0
_clip = lambda x: max(-1.0, min(1.0, x))  # noqa: E731
_parts = dict(breadth=100 * _breadth, volume=50 + 50 * _clip((_vol - 1) / 0.5), highs=100 * _hl, index=50 + 50 * _clip(_ixch / 0.10))
_score = float(np.mean(list(_parts.values())))
_state = "esplode" if _score >= 80 else "caldo" if _score >= 60 else "tiepido" if _score >= 40 else "freddo" if _score >= 20 else "gelo"
slabmeter = dict(score=round(_score, 1), degrees=round(33 + _score * 0.09, 1), state=_state, parts={k: round(v, 1) for k, v in _parts.items()},
                 up=_up, down=_dn, sales_week=int(_last), sales_avg8=round(_base, 1), highs=int(_hi), lows=int(_lo), index_4w=round(_ixch, 4))
print("slab-meter", slabmeter)
# D190, D195: the tap, from the GemRate reads (data/raw/gemrate/tap.json, private, written by scripts/gemrate_tap.py)
tap = {}
_tp = os.path.join(HERE, "..", "data", "raw", "gemrate", "tap.json")
if os.path.exists(_tp):
    _ids = {c["id"] for c in out_cards}
    for _k, _v in json.load(open(_tp)).items():
        if _k in _ids and _v.get("trend"):
            _w = [int(b - a) for a, b in zip(_v["trend"], _v["trend"][1:])]
            tap[_k] = dict(state=_v.get("tap_state"), new10=_v.get("new10_30"), sold10=_v.get("sold10_30"), ratio=_v.get("tap10"),
                           weekly=_w[-52:], total=_v.get("total"), psa10=_v.get("psa10"), asof=_v.get("updated"))
    print("rubinetto", len(tap), "carte")
# D212: when the PSA 10 share from our populations and the one from GemRate's own counts differ by more than 5 points,
# the page gives no single Gem Rate: it says the two counts disagree and shows both; the card leaves the comparisons.
for c in out_cards:
    _t, _g10 = tap.get(c["id"]), next((g for g in c["grades"] if g["grade"] == 10), None)
    if _t and _t.get("total") and _t.get("psa10") is not None and _g10 and _g10.get("pop") and c.get("psa_total"):
        _a, _b = _g10["pop"] / c["psa_total"], _t["psa10"] / _t["total"]
        if abs(_a - _b) > 0.05:
            c["gem_conflict"] = [round(_a, 4), round(_b, 4)]
# D334: "Quanti 10 dà PSA oggi": the share of PSA 10 among the new PSA slabs of each era, last 6 complete months, the
# same months a year before, and the first 12 months of the series (July 2021 - June 2022). Not a price; the source of
# the counts is not named on the site (D108)
psa10_share = None
_sev_p = os.environ.get("SLABWISE_PSA10_SHARE", os.path.join(HERE, "..", "data", "raw", "gemrate", "severity.json"))
if os.path.exists(_sev_p):
    try:
        _sev = json.load(open(_sev_p))["by_era"]
        _months = sorted({m for e in _sev.values() for m in e})
        _last = [m for m in _months if m < str(asof)[:7]][-6:]
        _prev = [f"{int(m[:4]) - 1}{m[4:]}" for m in _last]
        _first = [m for m in _months if "2021-07" <= m <= "2022-06"]
        def _share(e, ms):
            g = sum(_sev[e].get(m, {}).get("gems", 0) for m in ms)
            t = sum(_sev[e].get(m, {}).get("grades", 0) for m in ms)
            return round(g / t, 4) if t >= 500 else None
        psa10_share = dict(months=[_last[0], _last[-1]] if _last else None,
                           eras={e: dict(now=_share(e, _last), y1=_share(e, _prev), start=_share(e, _first)) for e in _sev})
    except Exception as _e:
        print(f"quota di PSA 10 non calcolata: {_e}", flush=True)
# D347: the stories of the week for the creators' reels (docs/specs/2026-11-reel-scene.md), chosen once a week like the
# other stories; prices in euros at the day's rate
try:
    from slabwise import stories as _stories
    if _fresh and _old.get("reels") is not None:
        pulse["reels"] = _old["reels"]
    else:
        _ph_p = os.path.join(HERE, "..", "data", "raw", "gemrate", "pop_history.json")
        _ph = json.load(open(_ph_p)) if os.path.exists(_ph_p) else {}
        pulse["reels"] = _stories.week_stories(out_cards, psa10_share, _ph, EUR, asof)
        json.dump(dict(monday=str(_monday), **pulse), open(_pp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("storie per i reel (D347):", [x["kind"] for x in pulse["reels"]], flush=True)
except Exception as _e:
    print(f"storie per i reel non calcolate: {_e}", flush=True)
# the ideas for the creators' reels, every build (spec docs/specs/2026-12-reel-storie.md, METHOD 8d); kept out of the
# site's page by prototype/v7/build.py, written next to the studio by social/reel-studio/build.py
reel_ideas = None
try:
    from slabwise import reel_ideas as _ri
    _sd_p = os.path.join(HERE, "..", "data", "set_dates.json")
    _ph_p = os.path.join(HERE, "..", "data", "raw", "gemrate", "pop_history.json")
    reel_ideas = _ri.daily_ideas(out_cards, psa10_share, json.load(open(_ph_p)) if os.path.exists(_ph_p) else {}, pokemon_cap,
                                 json.load(open(_sd_p)) if os.path.exists(_sd_p) else {}, EUR, asof,
                                 _ri.load_encyclopedia(os.path.join(HERE, "..", "data", "enciclopedia")))
    print("idee per i reel:", reel_ideas["n"], "su", len({i["format"] for i in reel_ideas["ideas"]}), "formati", flush=True)
except Exception as _e:
    print(f"idee per i reel non calcolate: {_e}", flush=True)
res = dict(real=True, index_all_en=index_all_en, psa10_share=psa10_share, reel_ideas=reel_ideas, indexes_grade=indexes_grade, index_margin=index_margin, rarity_fit=rarity_fit, engine=ENGINE, deals_asof=deals_asof, deal_stats=deal_stats, ja_pending=ja_pending, indexes=indexes, index_history=index_history, index_all=index_all, index_sets=index_sets, index_pokemon=index_pokemon, pokemon_cap=pokemon_cap, pokemon_cap_since=pokemon_cap_since, index_base=(index_source["base"] if index_source else wk(index_base_w)), index_source=index_source, asof=str(asof), eur_rate=EUR, eur_rate_date=rate_date, cards=out_cards, rollups=rollups, pulse=pulse, slabmeter=slabmeter, tap=tap,
           params={k: v for k, v in params.__dict__.items()}, n_sales=int(len(clean)), n_removed=int(len(removed)), venues=venues,
           venue_gaps={v: round(float(lvm.offs[k]), 4) for k, v in enumerate(("ebay", "auction", "fixed"))},
           note="Dati veri: vendite concluse eBay (anche tramite Alt e tcgcharts), Goldin e Fanatics Collect (dal 2023). "
                "Popolazioni PSA da tcgcharts.")
# RWND (D356, docs/specs/2026-12-rwnd.md): the screens of the year, from these values and every sale of the year.
# They go to the studio (/studio/rwnd), not the site (prototype/v7/build.py pops them); they never stop the build.
try:
    from slabwise import rwnd as _rw
    from slabwise.stories import doubtful as _doubt
    res["rwnd"] = _rw.compute(res, path, held={c["id"] for c in out_cards if _doubt(c)})
    print("RWND:", ", ".join(k for k in res["rwnd"] if k not in ("year", "asof", "eur")), flush=True)
    _ri_rw = _rw.idea(res["rwnd"])                 # RWND also as the first idea of the studio's list
    if _ri_rw and res.get("reel_ideas"):
        res["reel_ideas"]["ideas"].insert(0, _ri_rw)
        res["reel_ideas"]["n"] = len(res["reel_ideas"]["ideas"])
except Exception as e:
    print("RWND non calcolato:", e, flush=True)
# SLABWISE_OUT: another output file, for test runs (protocol §27) that must not replace the site's data
_phase("summaries_and_studio")
json.dump(res, open(os.environ.get("SLABWISE_OUT") or os.path.join(HERE, "data", "real.json"), "w"), ensure_ascii=False, separators=(",", ":"))
_phase("write_json")
print("cards", len(out_cards), "stories", len(stories), "sales", len(clean), "EUR", EUR, rate_date)
