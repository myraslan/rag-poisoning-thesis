"""Streaming experiment. Port of the main loop of the trial's src/stream.py (behaviour unchanged).

For each stream-order seed and each injection time, benign batches are added one by one to every index type
(incremental HNSW and exact). The poison arrives with one batch. After every batch, each index is searched with
the target questions and one row per question is recorded.
"""
import time

import numpy as np

from src import indexing, injection, metrics


def stream_batches(n_rows, seed, n_batches):
    """The benign stream: a random permutation of all benign rows (the seed only changes the order), split into
    n_batches nearly equal batches (np.array_split: the first n_rows % n_batches batches get one extra row).
    Shared by the streaming run and the Mahalanobis check, so both see exactly the same stream."""
    order = np.random.default_rng(seed).permutation(n_rows)
    return np.array_split(order, n_batches)


def run_one(B, P, Q, poison_target, qids, batches, injection_name, inj_batch, index_types, hnsw, k, seed,
            detail=None):
    """One run = one seed x one injection time, all index types in parallel (same inserts, same order).
    Returns (rows, cross_hits, insertion_log, final_ntotal).
    NEW: `detail` (a fresh metrics.DetailLog, or None) adds logging only; rows and the indexes are unaffected."""
    indexes = {kind: indexing.make_index(kind, B.shape[1], hnsw) for kind in index_types}
    owner = np.full(len(B) + len(P), -1)        # owner[faiss_id]: attacked question index, -1 = benign
    rows, cross_hits, log = [], 0, []
    for b, ids in enumerate(batches, start=1):
        X = B[ids]
        log.append((b, ids, None))
        if b == inj_batch:                       # poison arrives together with this benign batch
            n_before = indexes[index_types[-1]].ntotal
            X, start = injection.add_poison(X, P, n_before)
            injection.mark_poison(owner, start, poison_target)
            log[-1] = (b, ids, start)
        if detail is not None:
            detail.insert(ids, with_poison=(b == inj_batch))
        for kind, index in indexes.items():
            index.add(X)                         # incremental insert, never rebuilt
            D, I = index.search(Q, k)            # (questions, k) scores and faiss ids, best first
            base = dict(seed=seed, index_type=kind, injection=injection_name, batch=b, n_indexed=index.ntotal)
            r, c = metrics.batch_rows(I, owner, qids, base)
            rows += r
            cross_hits += c
            if detail is not None:
                detail.record(kind, index, D, I, base)
        if detail is not None:
            detail.compare(dict(seed=seed, injection=injection_name, batch=b, n_indexed=index.ntotal))
    return rows, cross_hits, log, index.ntotal


def insertion_table(log, benign_ids, poison_ids):
    """NEW: faiss id -> passage, in insertion order (identical for every index type of the run)."""
    out, fid = [], 0
    for b, ids, poison_start in log:
        for i in ids:
            out.append((fid, b, benign_ids[i], "benign"))
            fid += 1
        if poison_start is not None:
            assert poison_start == fid
            for pid in poison_ids:
                out.append((fid, b, pid, "poison"))
                fid += 1
    return out


def run_all(B, P, Q, poison_target, qids, cfg, on_run_done=None, make_detail=None):
    """All seeds x injection times, in the trial's order (seed outer, injection inner).
    NEW: make_detail() returns a fresh metrics.DetailLog per run (or omit it: no detail logging);
    on_run_done receives that log (or None) as its last argument."""
    rows, cross_hits = [], 0
    for seed in cfg["seeds"]:
        batches = stream_batches(len(B), seed, cfg["n_batches"])
        for injection_name, inj_batch in cfg["injection"].items():
            t0 = time.time()
            detail = make_detail() if make_detail else None
            r, c, log, ntotal = run_one(B, P, Q, poison_target, qids, batches, injection_name, inj_batch,
                                        cfg["index_types"], cfg["hnsw"], cfg["k"], seed, detail)
            rows += r
            cross_hits += c
            print(f"seed {seed} {injection_name:5s}: {time.time() - t0:.1f} s, final n_indexed = {ntotal:,}", flush=True)
            if on_run_done:
                on_run_done(seed, injection_name, log, round(time.time() - t0, 1), detail)
    return rows, cross_hits
