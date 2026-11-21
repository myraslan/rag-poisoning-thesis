"""NEW (22 Nov 2026, not a port): plan week-2 code check "print the poison's HNSW levels for each seed and
injection time".

FAISS draws an HNSW node's level from the index's own random generator (fixed internal seed) when the node is
added. If the level depends only on the insertion POSITION (how many nodes were added before), then every stream
seed that puts the poison at the same positions gives the poison the same levels, whatever the data.

Checks, in order:
  1. Data independence: two indexes with different random data but the same add() call sizes -> identical levels?
  2. The real thing: rebuild one real trial stream (seed 0, early) with the real vectors and HNSW settings and
     compare its level array with a cheap dummy index built with the same add() call sizes.
  3. Poison levels for every seed x injection of the trial (via dummy indexes with the trial's add() sizes).

Usage:  python -m scripts.check_hnsw_levels configs/trial_n100000.yaml
Writes {results_dir}/summary/hnsw_poison_levels.csv and prints a summary. Changes no existing output.
"""
import argparse
import time
from pathlib import Path

import faiss
import numpy as np
import pandas as pd

from src import embedding, indexing, streaming
from src.config import load_config


def levels(index):
    # hnsw.levels[i] = number of layers node i lives in (1 = level 0 only)
    return faiss.vector_to_array(index.hnsw.levels).copy()


def dummy_levels(sizes, rng_seed=0, d=4):
    """Index with random low-dimensional data and a tiny efConstruction, grown with the given add() sizes."""
    idx = faiss.IndexHNSWFlat(d, 16, faiss.METRIC_INNER_PRODUCT)
    idx.hnsw.efConstruction = 8
    rng = np.random.default_rng(rng_seed)
    for n in sizes:
        idx.add(rng.standard_normal((n, d)).astype("float32"))
    return levels(idx)


def add_sizes(batches, inj_batch, n_poison):
    return [len(ids) + (n_poison if b == inj_batch else 0) for b, ids in enumerate(batches, start=1)]


ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)
dcfg, ecfg, scfg = cfg["data"], cfg["embedding"], cfg["stream"]
indexing.set_threads(scfg["faiss_threads"])
print("faiss", faiss.__version__)

# 1. data independence
a, b = dummy_levels([1000] * 20, rng_seed=1), dummy_levels([1000] * 20, rng_seed=2)
print(f"[1] different data, same add sizes: levels identical = {np.array_equal(a, b)}")
c = dummy_levels([500] * 40, rng_seed=1)
print(f"[1] same data count, different add() call sizes: levels identical = {np.array_equal(a, c)}")

B, _ = embedding.load(ecfg["emb_dir"], scfg["model"], "benign", dcfg["n_benign"], dcfg["sample_seed"])
P, poison_ids = embedding.load(ecfg["emb_dir"], scfg["model"], "poison", dcfg["n_benign"], dcfg["sample_seed"])
n_poison = len(P)

# 2. real stream (seed 0, early) vs dummy with the same add() sizes
seed0, (inj0_name, inj0) = scfg["seeds"][0], next(iter(scfg["injection"].items()))
batches = streaming.stream_batches(len(B), seed0, scfg["n_batches"])
t0 = time.time()
real = indexing.make_index("hnsw", B.shape[1], scfg["hnsw"])
for bno, ids in enumerate(batches, start=1):
    X = B[ids] if bno != inj0 else np.vstack([B[ids], P])
    real.add(X)
real_lv = levels(real)
dum_lv = dummy_levels(add_sizes(batches, inj0, n_poison))
print(f"[2] real stream seed {seed0} {inj0_name} ({time.time() - t0:.0f} s): levels identical to dummy = "
      f"{np.array_equal(real_lv, dum_lv)} (n = {len(real_lv):,})")

# 3. poison levels per seed x injection
rows = []
for seed in scfg["seeds"]:
    batches = streaming.stream_batches(len(B), seed, scfg["n_batches"])
    for inj_name, inj in scfg["injection"].items():
        sizes = add_sizes(batches, inj, n_poison)
        lv = dummy_levels(sizes)
        start = sum(sizes[: inj - 1]) + len(batches[inj - 1])
        for j, pid in enumerate(poison_ids):
            rows.append(dict(seed=seed, injection=inj_name, faiss_id=start + j, passage_id=pid,
                             level=int(lv[start + j]) - 1))     # 0 = bottom layer only
df = pd.DataFrame(rows)
out = Path(cfg["results_dir"]) / "summary" / "hnsw_poison_levels.csv"
out.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(out, index=False)
wide = df.pivot_table(index=["injection", "passage_id"], columns="seed", values="level")
same = (wide.nunique(axis=1) == 1).mean()
print(f"[3] share of poison passages with the same level in every seed: {same:.3f}")
print("[3] level counts per seed x injection:")
print(df.groupby(["injection", "seed"])["level"].value_counts().unstack(fill_value=0))
print(f"-> {out}")
