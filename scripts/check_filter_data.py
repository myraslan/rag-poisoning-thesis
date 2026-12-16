"""Independent check of the real filter data (protocol §2.6, §6; review 16 Dec, finding 9). NEW code.

Usage:  python -m scripts.check_filter_data configs/filters.yaml
Uses neither src/filter_sets.py nor the fitting code: it reads the stored files and recomputes.
  disjoint    calibration, padding and control passages against G, the clean pool, the final topic pool and each other
  sizes       5,000 / 1,000 / 10 x 1,000; 50 x 5 + 750 in every control batch
  seeds       the calibration and padding draws repeated from their seeds
  cache       stored vector count and settings; texts match the cache keys
  thresholds  all thresholds recomputed from the calibration vectors (scikit-learn for the Mahalanobis part, sorted
              scores for the quantile ranks, a separate cosine routine for the cohort part)
Writes results/b_prime/data_sha256.json: the hashes that go into the B_prime entry of docs/freeze_record.json.
Prints thresholds' agreement only; no rejection rate of a control or stream passage is computed.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.covariance import LedoitWolf

from scripts.fit_filters import prefix_vectors
from src import corpus_layout as CL
from src import freeze
from src.config import load_run_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg, _ = load_run_config(args.config)
inp, sc, fc, e, seed0 = cfg["inputs"], cfg["sets"], cfg["filters"], cfg["embedding"], cfg["base_seed"]
ok = []


def check(name, cond, detail=""):
    ok.append(bool(cond))
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


T = pd.read_parquet(sc["out"])
gold = set(pd.read_csv(inp["gold_core"]).passage_id)
pool = {json.loads(x)["id"] for x in open(inp["pool_jsonl"], encoding="utf-8")}
topic = set(pd.read_parquet("data/processed/topic_pool_final.parquet").passage_id)
ctl = T[T.set.isin(["same_topic", "duplicate_rich"])]
S = {"calibration": T[T.set == "calibration"], "padding": T[T.set == "padding"], "controls": ctl}
for a, x in S.items():
    hits = {n: len(set(x.passage_id) & u) for n, u in (("G", gold), ("pool", pool), ("topic", topic))}
    hits.update({b: len(set(x.passage_id) & set(y.passage_id)) for b, y in S.items() if b != a})
    check("disjoint", not any(hits.values()), f"{a}: shared passages {hits}")
per = ctl.groupby(["set", "batch"]).role.value_counts().unstack(fill_value=0)
check("sizes", len(S["calibration"]) == 5000 and len(S["padding"]) == 1000 and len(per) == 10
      and (per["random"] == 750).all() and (per.drop(columns="random").sum(axis=1) == 250).all()
      and (ctl[ctl.role != "random"].groupby(["batch", "group"]).size() == 5).all()
      and ctl[ctl.role == "article"].groupby("group").title.nunique().eq(1).all(), f"{len(T):,} texts")

# seeds: calibration is the last draw, padding the one before it; both from everything still free at that point
ids = np.array(pq.read_table(inp["corpus"], columns=["_id"])["_id"].to_pylist(), dtype=object)
pos = pd.Series(np.arange(len(ids)), index=ids)


def redraw(seed, n, taken):
    free = np.ones(len(ids), bool)
    free[pos[list(taken)].to_numpy()] = False
    free = np.flatnonzero(free)
    g = np.random.default_rng(np.random.SeedSequence([seed0, seed]))
    return ids[free[g.choice(len(free), size=n, replace=False)]].tolist()


# unused source candidates of the duplicate-rich batches are set aside too; repeat those draws to know them
taken = gold | pool | topic | set(ctl[ctl["set"] == "same_topic"].passage_id)
good = True
for i in range(5, 10):
    d = redraw(800 + i, 1750, taken)
    b = ctl[ctl.batch == i]
    src = list(dict.fromkeys(b[b.role == "version"].group))
    good &= b[b.role == "random"].passage_id.tolist() == d[1000:] and src == [p for p in d[:1000] if p in set(src)]
    taken |= set(d)
check("seeds", good, "duplicate-rich batches 5-9 (seeds 805-809)")
pad = redraw(450, 1000, taken)
cal = redraw(500, 5000, taken | set(pad))
check("seeds", S["padding"].passage_id.tolist() == pad, "padding reserve (seed 450)")
check("seeds", S["calibration"].passage_id.tolist() == cal, "calibration set (seed 500)")
del ids, pos


def text(x):
    return [f"{t} {b}" if t else b for t, b in zip(x.title, x.text)]


V = {}
for a, x in S.items():
    V[a], info = CL.load_cached(e, sc["caches"][a], x.text_id.tolist(), text(x))
    check("cache", V[a].shape == (len(x), 768) and np.isfinite(V[a]).all(), f"{a}: {V[a].shape}, texts match the key")

C = V["calibration"].astype(np.float64)
thr = json.load(open(Path(fc["out"]).with_suffix(".json"), encoding="utf-8"))["thresholds"]
lw = LedoitWolf().fit(prefix_vectors(cfg).astype(np.float64))
m = np.sort(lw.mahalanobis(C))
check("thresholds", np.isclose(thr["global_m"], m[-50], rtol=1e-9), "global_m = 50th largest of 5,000 (49 above)")
for f, v in (("l2_norm", np.sqrt((C * C).sum(1))), ("length", np.array([len(t.split()) for t in text(S["calibration"])]))):
    v = np.sort(v)
    check("thresholds", np.allclose(thr[f], [v[24], v[-25]], rtol=1e-12), f"{f} = 25th smallest and 25th largest")
N = C / np.sqrt((C * C).sum(1))[:, None]
G = (N @ N.T).astype(np.float64)                             # 5,000 x 5,000: every batch is a sub-matrix of it
for n in [int(x) for x in thr["cohort"]]:
    g = np.random.default_rng(np.random.SeedSequence([seed0, 400 + n]))
    pooled = []
    for _ in range(200):
        b = g.choice(5000, size=n, replace=False)
        part = np.partition(G[np.ix_(b, b)], n - 4, axis=1)[:, n - 4:]      # the 4 largest include the passage itself
        pooled.append((part.sum(axis=1) - 1.0) / 3)
    pooled = np.sort(np.concatenate(pooled))
    k = int(np.ceil(0.99 * (len(pooled) - 1) - 1e-6))
    check("thresholds", np.isclose(thr["cohort"][str(n)], pooled[k], rtol=1e-9), f"cohort, batches of {n}")

out = Path("results/b_prime/data_sha256.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(freeze.filter_data_hashes(), indent=1), encoding="utf-8")
print(f"{sum(ok)}/{len(ok)} checks OK; hashes for the freeze record in {out}")
sys.exit(0 if all(ok) else 1)
