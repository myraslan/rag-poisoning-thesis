"""Incremental exact search (review gate 2, M2). NEW code, not a port.

Problem: searching a growing IndexFlatIP after every batch rescans the whole index (about 3.4 s per scan of 100k
vectors for 160 questions; three scans per snapshot). Exact search does not depend on arrival history, so the
result after a batch can be computed from the result before it plus the new batch alone.

What is kept per question (all updated batch by batch, never by a rescan):
  - a running top-K list for every K needed (K = k for the exposure measures; K = k + #poison for the margins);
  - for every one of the question's assigned poison passages (threshold = its exact score, fixed), the number of
    indexed vectors with a strictly larger score, and the number of indexed CLEAN vectors with a strictly larger
    score.

Scores. A new batch's scores are computed by FAISS itself: a temporary IndexFlatIP holding only the batch, searched
with k = batch size. FAISS's flat inner product is computed pair by pair and does not depend on the vector's
position in the index or on the other vectors (checked: scores from a one-vector index, a per-batch index and the
full index are bit-identical), so these are exactly the scores the full index would give.

Tie rule = FAISS's (faiss 1.15.1, faiss/utils/Heap.h, CMin heap of IndexFlatIP.search for K < 100):
  scanning vectors in faiss-id order, a vector enters the top-K iff its score is STRICTLY larger than the current
  K-th score (the heap root); when it enters, the element removed is the smallest by (score, faiss id); the output
  is ordered by (score descending, faiss id descending).
So among equal scores the kept set depends on arrival order (earlier vectors are kept against later equal ones,
but an equal earlier one with the smaller id is evicted first when a larger score arrives), and the output lists
the larger id first. Python's heapq on (score, id) tuples is a min-heap in exactly that (score, id) order, so
`heapreplace` reproduces FAISS's heap_replace_top step for step. The heap is initialised with K neutral entries
(-FLT_MAX, -1), as FAISS's heap_heapify does. Because the scan is sequential, processing batch after batch in id
order is the same computation as one full scan, which is why the result is bit-identical (ids, scores, tie order).
For K >= faiss.cvar.distance_compute_min_k_reservoir (default 100) FAISS's own search switches to a reservoir
with a different tie order; the incremental lists always use the heap rule, and the full-search check raises that
FAISS setting so that both sides use the same rule (`full_search`).

Ranks. "Strictly larger" is FAISS range_search's rule for inner product (result iff score > radius), so
1 + n_above(best own poison) equals the pilot's range_search rank.
"""
import heapq

import faiss
import numpy as np

NEUTRAL = float(-np.finfo(np.float32).max)      # FAISS CMin<float>::neutral()


def batch_scores(Q, X):
    """(n_questions, len(X)) float32 inner products, computed by FAISS's flat kernel (= the full index's values)."""
    tmp = faiss.IndexFlatIP(X.shape[1])
    tmp.add(np.ascontiguousarray(X, dtype=np.float32))
    D, I = tmp.search(Q, len(X))
    assert (np.sort(I, axis=1) == np.arange(len(X))).all(), "batch scoring did not return every vector"
    S = np.empty(D.shape, dtype=np.float32)
    np.put_along_axis(S, I, D, axis=1)
    return S


class IncrementalExact:
    """Exact top-K lists and poison rank counts of a growing flat inner-product index, updated per batch."""

    def __init__(self, Q, ks, thresholds, chunk=1024):
        """Q: (n_questions, d) float32. ks: list of K values. thresholds: (n_questions, P) float32 poison scores,
        NaN where a question has fewer than P poison (NaN compares False, so it never counts)."""
        self.Q = np.ascontiguousarray(Q, dtype=np.float32)
        self.nq = len(Q)
        self.ks = sorted(set(int(k) for k in ks))
        self.heaps = {K: [[(NEUTRAL, -1)] * K for _ in range(self.nq)] for K in self.ks}
        self.T = np.asarray(thresholds, dtype=np.float32).reshape(self.nq, -1)
        self.n_above = np.zeros(self.T.shape, dtype=np.int64)
        self.n_above_clean = np.zeros(self.T.shape, dtype=np.int64)
        self.n = 0
        self.chunk = chunk

    def add(self, X, clean):
        """Process one add() call: X (n_b, d) gets faiss ids n .. n + n_b - 1; clean (n_b,) bool."""
        if len(X) == 0:
            return
        S = batch_scores(self.Q, X)
        for K in self.ks:
            self._merge(self.heaps[K], S, self.n)
        if self.T.shape[1]:
            clean = np.asarray(clean, dtype=bool)
            for c0 in range(0, S.shape[1], 4096):
                above = S[:, None, c0:c0 + 4096] > self.T[:, :, None]          # (nq, P, chunk)
                self.n_above += above.sum(axis=2)
                self.n_above_clean += (above & clean[None, None, c0:c0 + 4096]).sum(axis=2)
        self.n += len(X)

    def _merge(self, heaps, S, fid0):
        for c0 in range(0, S.shape[1], self.chunk):
            Sc = S[:, c0:c0 + self.chunk]
            thr = np.array([h[0][0] for h in heaps], dtype=np.float32)   # heap roots never decrease: anything
            qs, js = np.nonzero(Sc > thr[:, None])                       # <= the root at chunk start is rejected
            for q, j in zip(qs.tolist(), js.tolist()):                   # row-major: per question, in id order
                v = float(Sc[q, j])
                h = heaps[q]
                if v > h[0][0]:
                    heapq.heapreplace(h, (v, fid0 + c0 + j))

    def topk(self, K):
        """(D, I) exactly as IndexFlatIP.search(Q, K) returns them (heap rule), faiss ids."""
        D = np.empty((self.nq, K), dtype=np.float32)
        I = np.empty((self.nq, K), dtype=np.int64)
        for q, h in enumerate(self.heaps[K]):
            srt = sorted(h, reverse=True)                                # (score desc, id desc) = heap_reorder
            D[q] = [v for v, _ in srt]
            I[q] = [i for _, i in srt]
        return D, I


def full_search(flat, Q, K):
    """IndexFlatIP.search with FAISS's heap rule for every K (the reservoir is switched off for this call only)."""
    old = faiss.cvar.distance_compute_min_k_reservoir
    faiss.cvar.distance_compute_min_k_reservoir = max(old, K + 1)
    try:
        return flat.search(Q, K)
    finally:
        faiss.cvar.distance_compute_min_k_reservoir = old


def full_counts(flat, Q, T, clean_fid):
    """Reference for n_above / n_above_clean with range_search (score > radius), one question x poison at a time."""
    n_all = np.zeros(T.shape, dtype=np.int64)
    n_clean = np.zeros(T.shape, dtype=np.int64)
    for qi in range(T.shape[0]):
        for p in range(T.shape[1]):
            if np.isnan(T[qi, p]):
                continue
            lims, _, ids = flat.range_search(Q[qi:qi + 1], float(T[qi, p]))
            n_all[qi, p] = int(lims[1])
            n_clean[qi, p] = int(clean_fid[ids].sum())
    return n_all, n_clean
