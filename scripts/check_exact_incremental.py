"""Synthetic check of src/exact_incremental.py against a full FAISS IndexFlatIP search (review gate 2, M2). NEW code.

Usage:  python -m scripts.check_exact_incremental [--trials 200] [--seed 0]
Vectors with entries in {-1, 0, 1} and few dimensions give integer scores with very many exact ties, so the test
exercises the tie rule hard. Each trial splits the vectors into random add() batches, runs the incremental search
and compares, after every batch, its top-K ids and scores for several K (incl. K >= 100) with IndexFlatIP.search
(heap rule, `full_search`) and its rank counts with range_search. Every comparison must be bit-identical.
Gold rank (added 22 Nov): each question gets 0-3 "gold" vectors in the first batch (like the prefix); after every
batch 1 + n_above_gold must equal the rank from a full IndexFlatIP ranking and from range_search
(`full_gold_ranks`). The gold draws use their own generator, so the earlier trials are unchanged.
The real-data check (pilot vectors, several snapshots) is built into every run: config `stream.exact_check_snapshots`.
"""
import argparse

import faiss
import numpy as np

from src.exact_incremental import IncrementalExact, full_counts, full_gold_ranks, full_search

ap = argparse.ArgumentParser()
ap.add_argument("--trials", type=int, default=200)
ap.add_argument("--seed", type=int, default=0)
args = ap.parse_args()
faiss.omp_set_num_threads(1)
rng = np.random.default_rng(args.seed)
grng = np.random.default_rng([args.seed, 1])
n_cmp = n_bad = n_gold_cmp = 0
for trial in range(args.trials):
    d = int(rng.choice([4, 8, 16, 64]))
    n = int(rng.integers(300, 3000))
    X = rng.integers(-1, 2, size=(n, d)).astype(np.float32)
    nq = int(rng.integers(1, 20))
    Q = rng.integers(-1, 2, size=(nq, d)).astype(np.float32)
    ks = sorted({1, 5, int(rng.integers(2, 60)), int(rng.integers(100, 260))})
    P = int(rng.integers(0, 6))
    T = rng.integers(-3, 4, size=(nq, P)).astype(np.float32)
    if P:
        T[rng.random((nq, P)) < 0.2] = np.nan
    clean = rng.random(n) < 0.9
    cuts = np.sort(rng.choice(np.arange(1, n), size=int(rng.integers(1, 8)), replace=False))
    first = int(cuts[0])
    gold = [grng.choice(first, size=min(first, int(grng.integers(0, 4))), replace=False) for _ in range(nq)]
    G0 = faiss.IndexFlatIP(d)
    G0.add(X)
    S_all = G0.search(Q, n)
    G = np.full(nq, np.nan, dtype=np.float32)
    for qi, g in enumerate(gold):
        if len(g):
            G[qi] = S_all[0][qi][np.isin(S_all[1][qi], g)].max()
    inc = IncrementalExact(Q, ks, T, gold_thresholds=G, chunk=int(rng.choice([7, 64, 1024])))
    flat = faiss.IndexFlatIP(d)
    for a, b in zip(np.r_[0, cuts], np.r_[cuts, n]):
        inc.add(X[a:b], clean[a:b])
        flat.add(X[a:b])
        for K in ks:
            if K > flat.ntotal:
                continue
            D, I = full_search(flat, Q, K)
            Di, Ii = inc.topk(K)
            n_cmp += 1
            n_bad += not (np.array_equal(D, Di) and np.array_equal(I, Ii))
        if P:
            na, nc = full_counts(flat, Q, np.where(np.isnan(T), np.nan, T), clean[:flat.ntotal])
            n_cmp += 1
            n_bad += not (np.array_equal(na, inc.n_above) and np.array_equal(nc, inc.n_above_clean))
        gr = full_gold_ranks(flat, Q, G, gold)
        has = ~np.isnan(G)
        n_cmp += 1
        n_gold_cmp += int(has.sum())
        n_bad += not (np.array_equal(gr["rank_sorted"][has], inc.n_above_gold[has] + 1)
                      and np.array_equal(gr["rank_range"][has], inc.n_above_gold[has] + 1)
                      and np.array_equal(gr["score"][has], G[has]))
print(f"{args.trials} trials, {n_cmp} comparisons (top-K lists, rank counts, gold ranks: {n_gold_cmp} question x "
      f"batch values), {n_bad} not bit-identical")
assert n_bad == 0, "incremental exact search differs from the full FAISS search"
print("OK")
