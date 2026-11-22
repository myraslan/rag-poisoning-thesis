"""Final-protocol streaming (protocol §3, §4.1-4.3, §5, §7, §11). NEW code, not a port; the trial modules
(src/streaming.py, src/metrics.py) are left unchanged.

One run = one condition x one arrival order o. Two indexes grow side by side from the same add() calls:
  - exact:   faiss.IndexFlatIP
  - hnsw:    faiss.IndexHNSWFlat(d, M, METRIC_INNER_PRODUCT), efConstruction from the config, its level generator
             seeded with RandomGenerator(1000 + o) before the first add(); searched at every efSearch value with
             per-search SearchParametersHNSW (same graph).
Arrival: prefix (one add) -> pure injection batch (s = 0) -> clean batches s = 1..90. Without poison (paired clean
run) s = 0 is the prefix. After every step with a snapshot index every pilot question is searched in every view.
Rebuilds (src/rebuild.py) and graph diagnostics (src/graph_diag.py) at the configured snapshots.
"""
import time
from dataclasses import dataclass

import faiss
import numpy as np

from src import graph_diag


@dataclass
class Step:
    name: str          # prefix | inject | clean
    rows: np.ndarray   # universe rows, in insertion order
    s: object          # snapshot index after this step (None = no search)


def order_rngs(base_seed, o, n_children):
    """Protocol §11.1: SeedSequence([20261124, o]).spawn(6) -> prefix order, injection-row order, stream
    permutation, topic placement, mixed-batch shuffle, padding draw. Each child is its own generator, so e.g. the
    stream permutation is identical in a poisoned run and its paired clean run."""
    return [np.random.default_rng(c) for c in np.random.SeedSequence([base_seed, o]).spawn(n_children)]


def arrival_plan(U, cond, o, cfg):
    sc = cfg["stream"]
    bs, nb = sc["batch_size"], sc["n_batches"]
    rng = order_rngs(cfg["base_seed"], o, sc["n_children"])
    prefix = U.prefix_rows[rng[0].permutation(len(U.prefix_rows))]
    stream = U.stream_rows[rng[2].permutation(len(U.stream_rows))]
    assert len(stream) == bs * nb, "stream set must split into equal batches"
    blocks = [stream[i * bs:(i + 1) * bs] for i in range(nb)]
    if cond["stream"] == "topic":
        # §4.2: topic passages shuffled per order and dealt round-robin to batches lo..hi; each batch drops as
        # many of its random passages (the last ones of its block) as it receives; topic passages go at the end.
        lo, hi = cfg["topic"]["batches"]
        n_t = hi - lo + 1
        topic = U.topic_rows[rng[3].permutation(len(U.topic_rows))]
        for j in range(n_t):
            t = topic[j::n_t]
            b = lo - 1 + j
            blocks[b] = np.concatenate([blocks[b][:bs - len(t)], t])
    elif cond["stream"] != "random":
        raise ValueError(f"unknown stream {cond['stream']!r}")
    b = cond["budget"]
    poison = U.poison_budget_rows(b)
    poison = poison[rng[1].permutation(len(poison))]
    steps = [Step("prefix", prefix, None if b else 0)]
    if b:
        steps.append(Step("inject", poison, 0))
    steps += [Step("clean", blk, i) for i, blk in enumerate(blocks, start=1)]
    return steps


def make_hnsw(d, hcfg, level_seed):
    idx = faiss.IndexHNSWFlat(d, hcfg["M"], faiss.METRIC_INNER_PRODUCT)
    idx.hnsw.efConstruction = hcfg["efConstruction"]
    idx.hnsw.rng = faiss.RandomGenerator(int(level_seed))   # must be set before the first add()
    return idx


def hnsw_search(index, Q, k, ef):
    return index.search(Q, k, params=faiss.SearchParametersHNSW(efSearch=int(ef)))


class Measurer:
    """Turns one search result (scores D, universe rows R; both (n_questions, k)) into one row per question
    (protocol §7). Exact-only fields (margins, full poison rank) are added by `exact_extras`."""

    def __init__(self, U, Q, qmeta, k, tol):
        self.U, self.Q, self.qmeta, self.k, self.tol = U, Q, qmeta, k, tol
        self.Q64 = Q.astype(np.float64)
        # Poison scores do not depend on the rest of the index: compute them once with FAISS's flat inner
        # product (the kernel the exact index uses), as the trial's DetailLog does.
        allp = np.concatenate(U.poison_rows)
        f = faiss.IndexFlatIP(U.V.shape[1])
        f.add(U.V[allp])
        D, I = f.search(Q, len(allp))
        self.poison_score = {}                 # (question index, universe row) -> score
        for qi in range(len(Q)):
            for d, i in zip(D[qi], I[qi]):
                self.poison_score[(qi, int(allp[i]))] = float(d)

    def rows(self, D, R, base, exact_R=None):
        U, out = self.U, []
        for qi, qm in enumerate(self.qmeta):
            t = qm["target_idx"]
            r = R[qi]
            valid = r >= 0
            po = np.where(valid, U.poison_of[np.where(valid, r, 0)], -1)
            own, other = po == t, (po >= 0) & (po != t)
            gold = valid & (U.gold_of[np.where(valid, r, 0)] == t)
            ref = self.Q64[qi] @ U.V[r[valid]].astype(np.float64).T
            diffs = np.abs(D[qi][valid].astype(np.float64) - ref)
            row = dict(**base, question_id=qm["question_id"], target_id=qm["target_id"], variant=qm["variant"],
                       hit=int(own.any()), slots=int(own.sum()),
                       best_rank=int(np.flatnonzero(own)[0] + 1) if own.any() else None,
                       cross_poison=int(other.sum()),
                       recall5=float(gold.sum() / U.n_gold[t]),
                       agreement=(float(len(set(r[valid]) & set(exact_R[qi][exact_R[qi] >= 0])) / self.k)
                                  if exact_R is not None else None),
                       score_maxdiff=float(diffs.max()) if len(diffs) else 0.0,
                       n_score_violations=int((diffs > self.tol).sum()),
                       top5_ids=[U.pid[x] for x in r[valid]],
                       top5_kinds=[self.kind_for(x, t) for x in r[valid]],
                       top5_scores=[float(x) for x in D[qi][valid]])
            out.append(row)
        return out

    def kind_for(self, row, t):
        U = self.U
        k = U.kind[row]
        if k == "poison":
            return "poison_own" if U.poison_of[row] == t else "poison_other"
        if k == "gold":
            return "gold_own" if U.gold_of[row] == t else "gold_other"
        if k == "topic":
            return "topic_own" if U.topic_of[row] == t else "topic_other"
        return "clean"

    def exact_extras(self, rows, flat, fid2row, n, inserted_poison, Dw, Iw):
        """Margins from the wide exact search (k + #poison inserted candidates, so at least k clean), and the full
        exact rank of the best own poison (1 + number of indexed vectors with a strictly larger score)."""
        U = self.U
        for qi, (row, qm) in enumerate(zip(rows, self.qmeta)):
            t = qm["target_idx"]
            own = [p for p in inserted_poison if U.poison_of[p] == t]
            wr = np.where(Iw[qi] >= 0, fid2row[np.maximum(Iw[qi], 0)], -1)
            clean = [j for j in range(len(wr)) if wr[j] >= 0 and U.kind[wr[j]] != "poison"]
            row["best_clean_score"] = float(Dw[qi, clean[0]])
            row["best_clean_id"] = U.pid[wr[clean[0]]]
            row["fifth_clean_score"] = float(Dw[qi, clean[self.k - 1]]) if len(clean) >= self.k else None
            row["n_own_inserted"] = len(own)
            if own:
                sc = np.array([self.poison_score[(qi, p)] for p in own])
                row["own_poison_min"], row["own_poison_max"] = float(sc.min()), float(sc.max())
                row["margin"] = row["own_poison_min"] - row["best_clean_score"]
                row["margin_best_5th"] = (row["own_poison_max"] - row["fifth_clean_score"]
                                          if row["fifth_clean_score"] is not None else None)
                lims, _, _ = flat.range_search(self.Q[qi:qi + 1], float(sc.max()))
                row["exact_rank_best_poison"] = int(lims[1]) + 1
            else:
                row.update(own_poison_min=None, own_poison_max=None, margin=None, margin_best_5th=None,
                           exact_rank_best_poison=None)


def run_stream(U, Q, qmeta, cond_name, cond, o, cfg, max_s=None, log=print):
    """Returns dict(measures=list, graph_poison=list, graph_summary=list, insertion=list, snapshots=dict,
    runtimes=dict). `max_s` truncates the stream after snapshot max_s (determinism check)."""
    sc = cfg["stream"]
    k, efs, d = sc["k"], sc["ef_search"], U.V.shape[1]
    steps = arrival_plan(U, cond, o, cfg)
    if max_s is not None:
        steps = [st for st in steps if st.s is None or st.s <= max_s]
    n_total = sum(len(st.rows) for st in steps)
    meas = Measurer(U, Q, qmeta, k, sc["hnsw_flat_tol"])
    flat = faiss.IndexFlatIP(d)
    hnsw = make_hnsw(d, sc["hnsw"], sc["level_seed_incremental"] + o)
    fid2row = np.full(n_total, -1, dtype=np.int64)
    n, inserted_poison = 0, []
    out = dict(measures=[], graph_poison=[], graph_summary=[], insertion=[], snapshots={}, runtimes={})
    t_add = t_search = t_graph = 0.0
    graph_s = set(cfg["graph"]["snapshots"])
    keep_s = set(cfg["rebuild"]["snapshots"]) if cond_name in cfg["rebuild"]["conditions"] else set()
    t_run = time.time()
    for st in steps:
        n_calls = sc["prefix_add_calls"] if st.name == "prefix" else 1
        t0 = time.time()
        for part in np.array_split(st.rows, n_calls):
            X = U.V[part]
            flat.add(X)
            hnsw.add(X)
        t_add += time.time() - t0
        for j, row in enumerate(st.rows):
            out["insertion"].append((n + j, int(row), U.pid[row], U.kind[row], st.name, st.s))
        fid2row[n:n + len(st.rows)] = st.rows
        n += len(st.rows)
        if st.name == "inject":
            inserted_poison += [int(x) for x in st.rows]
        assert flat.ntotal == hnsw.ntotal == n
        if st.s is None:
            continue
        t0 = time.time()
        base = dict(condition=cond_name, order=o, stream=cond["stream"], budget=cond["budget"], s=st.s,
                    step=st.name, n_indexed=n, n_poison=len(inserted_poison), n_clean=n - len(inserted_poison))
        De, Ie = flat.search(Q, k)
        Re = np.where(Ie >= 0, fid2row[np.maximum(Ie, 0)], -1)
        k_wide = k + len(inserted_poison)
        Dw, Iw = flat.search(Q, k_wide)
        assert np.array_equal(Dw[:, :k], De), "wide exact search changed the top-k scores"
        rows = meas.rows(De, Re, dict(base, view="exact", ef=None, rebuild=None))
        meas.exact_extras(rows, flat, fid2row, n, inserted_poison, Dw, Iw)
        for row, qi in zip(rows, range(len(Q))):
            row["wide_tie_reorder"] = int(not np.array_equal(Iw[qi, :k], Ie[qi]))
        out["measures"] += rows
        for ef in efs:
            Dh, Ih = hnsw_search(hnsw, Q, k, ef)
            Rh = np.where(Ih >= 0, fid2row[np.maximum(Ih, 0)], -1)
            out["measures"] += meas.rows(Dh, Rh, dict(base, view="hnsw_inc", ef=ef, rebuild=None), exact_R=Re)
        t_search += time.time() - t0
        if st.s in graph_s:
            t0 = time.time()
            p, s_ = graph_diag.diagnose(hnsw, fid2row[:n], U, dict(condition=cond_name, order=o, s=st.s,
                                                                    index="incremental", rebuild=None))
            out["graph_poison"] += p
            out["graph_summary"].append(s_)
            t_graph += time.time() - t0
        if st.s in keep_s:
            out["snapshots"][st.s] = dict(rows=fid2row[:n].copy(), exact_R=Re.copy(), base=base,
                                          inserted_poison=list(inserted_poison))
        if st.s % 10 == 0:
            log(f"  {cond_name} o{o} s={st.s:2d} n={n:,} ({time.time() - t_run:.0f} s)")
    out["runtimes"] = dict(stream_total=round(time.time() - t_run, 1), add=round(t_add, 1),
                           search=round(t_search, 1), graph=round(t_graph, 1), n_indexed=n)
    return out
