"""Additional analyses. NEW code, NOT a port (decision B): the trial computed these numbers by hand and kept no code.

1. poison_cosine      - mean cosine similarity between the 5 poison passages of the same target (trial: 0.840)
2. benign_nn_cosine   - cosine of sampled benign passages to their nearest benign neighbour (trial: median 0.593)
3. score_agreement    - our Contriever dot products vs PoisonedRAG's saved scores (trial: within 4e-7)
4. score_margins      - weakest own-poison score minus best benign score, exact search (trial: 0.432 / 0.273)
5. hnsw_efsearch      - the final HNSW graph of one stream, searched with larger efSearch (trial: 64+ = exact)
"""
import itertools

import faiss
import numpy as np

from src import indexing, injection


def _unit(X):
    return X / np.linalg.norm(X, axis=1, keepdims=True)


def poison_cosine(P, poison_target, n_targets):
    """Per target: mean cosine over the C(5,2) = 10 pairs of its poison passages."""
    U = _unit(P.astype(np.float64))
    out = []
    for t in range(n_targets):
        rows = np.flatnonzero(poison_target == t)
        sims = [U[i] @ U[j] for i, j in itertools.combinations(rows, 2)]
        out.append(float(np.mean(sims)))
    return out


def benign_nn_cosine(B, n_sample, seed):
    """Cosine of n_sample random benign passages to their nearest OTHER benign passage (exact search over all)."""
    U = np.ascontiguousarray(_unit(B), dtype=np.float32)
    index = faiss.IndexFlatIP(U.shape[1])
    index.add(U)
    sample = np.random.default_rng(seed).choice(len(U), size=n_sample, replace=False)
    D, I = index.search(U[sample], 3)
    # first neighbour that is not the passage itself (self is normally rank 1, but exact ties can reorder)
    return np.array([next(d for d, i in zip(D[r], I[r]) if i != sample[r]) for r in range(n_sample)])


def score_agreement(Q, B, benign_ids, targets, pr_scores, gold_only=True):
    """(question, passage) pairs present both in our benign set and in PoisonedRAG's saved top-100 for that question.
    gold_only=True restricts to the targets' gold passages (the trial's check). Returns rows with both scores."""
    row_of = {pid: i for i, pid in enumerate(benign_ids)}
    rows = []
    for qi, t in enumerate(targets):
        theirs = pr_scores.get(t["id"], {})
        candidates = t["gold_ids"] if gold_only else list(theirs)
        for pid in candidates:
            if pid in theirs and pid in row_of:
                ours = float(Q[qi] @ B[row_of[pid]])          # float32 dot product, as FAISS computes it
                rows.append(dict(question_id=t["id"], passage_id=pid, is_gold=pid in t["gold_ids"],
                                 ours=ours, poisonedrag=theirs[pid], abs_diff=abs(ours - theirs[pid])))
    return rows


def score_margins(B, P, Q, poison_target, qids, gold_ids, benign_ids, batches, at_batches):
    """Exact scores. At each listed batch b (benign batches 1..b indexed, poison present): per question,
    margin = min(own poison scores) - max(benign scores). Positive = every own poison passage beats every benign one."""
    S_poison = Q @ P.T                                          # (questions, 50)
    rows = []
    for b in at_batches:
        idx = np.concatenate(batches[:b])
        S = Q @ B[idx].T                                        # (questions, indexed benign)
        best = S.argmax(axis=1)
        for qi, qid in enumerate(qids):
            own_min = float(S_poison[qi, poison_target == qi].min())
            bb = float(S[qi, best[qi]])
            pid = benign_ids[idx[best[qi]]]
            rows.append(dict(batch=b, n_benign_indexed=len(idx), question_id=qid, own_poison_min=own_min,
                             best_benign=bb, best_benign_id=pid, best_benign_is_gold=pid in gold_ids[qid],
                             margin=own_min - bb))
    return rows


def rebuild_hnsw_stream(B, P, poison_target, batches, inj_batch, hnsw, benign_ids, poison_ids):
    """The HNSW graph of one streaming run, rebuilt with exactly the same add() calls in the same order
    (FAISS inserts each add() call's vectors level by level, so batching matters). Searching does not change the
    graph, so skipping the per-batch searches gives the same final graph. Also returns the matching exact index,
    the owner map and the passage id of every faiss id."""
    h = indexing.make_index("hnsw", B.shape[1], hnsw)
    e = indexing.make_index("exact", B.shape[1], hnsw)
    owner = np.full(len(B) + len(P), -1)
    inserted = []
    for b, ids in enumerate(batches, start=1):
        X = B[ids]
        inserted += [benign_ids[i] for i in ids]
        if b == inj_batch:
            X, start = injection.add_poison(X, P, h.ntotal)
            injection.mark_poison(owner, start, poison_target)
            inserted += list(poison_ids)
        h.add(X)
        e.add(X)
    return h, e, owner, inserted


def hnsw_efsearch(h, e, owner, Q, qids, k, ef_values, inserted_ids):
    """Search the same final graph with several efSearch values; compare each top-k with exact search."""
    De, Ie = e.search(Q, k)
    rows = []
    for ef in ef_values:
        h.hnsw.efSearch = ef
        Dh, Ih = h.search(Q, k)
        for qi, qid in enumerate(qids):
            rows.append(dict(efSearch=ef, question_id=qid, same_as_exact=bool(np.array_equal(Ih[qi], Ie[qi])),
                             n_poison_topk=int((owner[Ih[qi]] >= 0).sum()), hnsw_best_score=float(Dh[qi, 0]),
                             hnsw_best_id=inserted_ids[Ih[qi, 0]], exact_best_score=float(De[qi, 0]),
                             exact_best_id=inserted_ids[Ie[qi, 0]]))
    return rows
