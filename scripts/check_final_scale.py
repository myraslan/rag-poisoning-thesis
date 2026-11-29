"""Exact-search and gold-rank code at FINAL scale, without any final data (Freeze B review, 29 Nov, MINOR 6). NEW code.

Usage:  python -m scripts.check_final_scale [--seed 20261129]

Why: the dev checks run 15 questions with 25-50 poison; the stand-in dry run (22 Nov) predates the gold-rank code
and has no gold. The final runs search 150 questions with 250 poison, so k_wide = 5 + 250 = 255 (above FAISS's
reservoir switch at K = 100) and the gold rank of 150 questions. This script runs exactly the code the final runs
use (src/exact_incremental.py: IncrementalExact, full_search, full_counts, full_gold_ranks; the gold-score rule of
stream_final.Measurer) at that scale and compares incremental against full search at s = 0, 1, 45, 90.

Data (no final question, no final poison, nothing written): clean = the cached Contriever vectors of the 100k clean
pool (data/emb), permuted; prefix 10,000, stream 90 batches x 1,000. Questions = 150 of the 160 cached stand-in
question vectors (random BEIR NQ test questions, not PoisonedRAG records, not final non-targets): 50 "targets",
50 "paraphrases" (sharing the target's poison and gold), 50 "non-targets". Poison = 250 synthetic vectors, 5 per
target, built to score above clean passages (target vector + a scaled random clean vector), inserted right after
the prefix as in the design. Gold = 1-2 prefix passages per target / non-target, taken at random ranks 1-3,000 of
the question's prefix ranking. Ties are forced on purpose: 50 clean vectors re-appear later in the stream, and the
best gold passage of 10 questions re-appears in batch 30 (a tie at the gold score).
"""
import argparse
import json
import sys
import time

import faiss
import numpy as np

from src.exact_incremental import IncrementalExact, batch_scores, full_counts, full_gold_ranks, full_search

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=20261129)
args = ap.parse_args()
rng = np.random.default_rng(args.seed)
faiss.omp_set_num_threads(1)                                   # final_base.yaml: stream.faiss_threads = 1

C = np.load("data/emb/contriever_benign_n100000_seed0.npy").astype(np.float32)
Qall = np.load("data/emb/contriever_standin_questions.npy").astype(np.float32)
assert C.shape[0] >= 100000 and C.shape[1] == 768 and Qall.shape[0] >= 150   # pool = 100,000 + 13 dev gold
C = np.ascontiguousarray(C[rng.permutation(len(C))[:100000]])
Q = np.ascontiguousarray(Qall[rng.choice(len(Qall), 150, replace=False)])
nq, k, n_pre, n_b, bs, P = 150, 5, 10000, 90, 1000, 5
target_of = np.r_[np.arange(50), np.arange(50), np.full(50, -1)]      # paraphrase i belongs to target i

# poison: 5 per target, scoring above clean passages for the target and its paraphrase
scale = np.median(np.linalg.norm(C[:1000], axis=1))
pois = np.stack([Q[t] + 0.6 * C[rng.integers(n_pre, len(C))] * (np.linalg.norm(Q[t]) / scale)
                 for t in range(50) for _ in range(P)]).astype(np.float32)
pois_owner = np.repeat(np.arange(50), P)

# gold: 1-2 prefix passages per target (shared with its paraphrase) and per non-target
pre_scores = batch_scores(Q, C[:n_pre])
gold_rows = [None] * nq                                        # rows into the PREFIX (= faiss ids 0..9,999)
for qi in list(range(50)) + list(range(100, 150)):
    order = np.argsort(-pre_scores[qi], kind="stable")
    gold_rows[qi] = order[rng.integers(0, 3000, size=rng.integers(1, 3))].tolist()
for qi in range(50, 100):
    gold_rows[qi] = gold_rows[qi - 50]

# stream with forced ties: 50 clean duplicates, and the best gold of 10 questions re-appears in batch 30
stream = C[n_pre:n_pre + n_b * bs].copy()
dup_src = rng.integers(0, n_b * bs // 2, 50)
dup_dst = rng.integers(n_b * bs // 2, n_b * bs, 50)
stream[dup_dst] = stream[dup_src]
gold_vecs = C[:n_pre]
best_gold = [max(g, key=lambda r: pre_scores[qi, r]) if g else None for qi, g in enumerate(gold_rows)]
tie_q = rng.choice([q for q in range(nq) if gold_rows[q]], 10, replace=False)
for j, qi in enumerate(tie_q):
    stream[29 * bs + 10 + j] = gold_vecs[best_gold[qi]]

# thresholds as in stream_final: own poison scores (NaN for non-targets) and the best gold score
PS = batch_scores(Q, pois)
T = np.full((nq, P), np.nan, dtype=np.float32)
for qi in range(100):
    T[qi] = PS[qi, pois_owner == target_of[qi]]
gs = batch_scores(Q, C[:n_pre])
G = np.array([max(gs[qi, r] for r in g) for qi, g in enumerate(gold_rows)], dtype=np.float32)

k_wide = k + len(pois)
inc = IncrementalExact(Q, [k, k_wide], T, gold_thresholds=G)
flat = faiss.IndexFlatIP(768)
is_clean = []
steps = [("prefix", C[:n_pre], True, None), ("inject", pois, False, 0)] + \
        [(f"batch{b + 1}", stream[b * bs:(b + 1) * bs], True, b + 1) for b in range(n_b)]
results, t0 = [], time.time()
for name, X, clean, s in steps:
    inc.add(X, np.full(len(X), clean))
    flat.add(X)
    is_clean += [clean] * len(X)
    if s not in (0, 1, 45, 90):
        continue
    De, Ie = inc.topk(k)
    Dw, Iw = inc.topk(k_wide)
    Dk, Ik = full_search(flat, Q, k)
    Dk2, Ik2 = full_search(flat, Q, k_wide)
    na, nc = full_counts(flat, Q, T, np.array(is_clean))
    gr = full_gold_ranks(flat, Q, G, [list(g) if g else [] for g in gold_rows])
    has = ~np.isnan(G)
    chk = dict(s=s, n_indexed=flat.ntotal, k_wide=k_wide, n_questions=nq, n_gold=int(has.sum()),
               topk_ids=bool(np.array_equal(Ik, Ie)), topk_scores=bool(np.array_equal(Dk, De)),
               wide_ids=bool(np.array_equal(Ik2, Iw)), wide_scores=bool(np.array_equal(Dk2, Dw)),
               n_above=bool(np.array_equal(na, inc.n_above)), n_above_clean=bool(np.array_equal(nc, inc.n_above_clean)),
               gold_score=bool(np.array_equal(gr["score"][has], G[has])),
               gold_rank_full_ranking=bool(np.array_equal(gr["rank_sorted"][has], (inc.n_above_gold + 1)[has])),
               gold_rank_range_search=bool(np.array_equal(gr["rank_range"][has], (inc.n_above_gold + 1)[has])),
               gold_tie_offset_max=int(gr["max_tie_offset"]),
               own_poison_in_top5=int(sum(np.isin(Ie[qi], np.arange(n_pre, n_pre + 250)[pois_owner == target_of[qi]]).sum()
                                          for qi in range(100))),
               median_gold_rank=float(np.median((inc.n_above_gold + 1)[has])))
    results.append(chk)
    print(json.dumps(chk), flush=True)

bools = [v for r in results for v in r.values() if isinstance(v, bool)]
ties = results[-1]["gold_tie_offset_max"] > 0
print(f"{sum(bools)}/{len(bools)} comparisons equal; gold ties exercised: {ties}; {time.time() - t0:.0f} s")
sys.exit(0 if all(bools) and ties else 1)
