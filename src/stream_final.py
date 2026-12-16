"""Final-protocol streaming (protocol §3, §4.1-4.3, §5, §7, §11). NEW code, not a port; the trial modules
(src/streaming.py, src/metrics.py) are left unchanged.

One run = one condition x one arrival order o. Two indexes grow side by side from the same add() calls:
  - exact:   computed incrementally (src/exact_incremental.py, config stream.exact_search = incremental): running
             top-k lists and poison rank counts, bit-identical to a full IndexFlatIP search, which is re-run and
             compared at the snapshots in stream.exact_check_snapshots. stream.exact_search = full keeps the pilot's
             original path (a growing IndexFlatIP searched after every batch) as a check mode.
  - hnsw:    faiss.IndexHNSWFlat(d, M, METRIC_INNER_PRODUCT), efConstruction from the config, its level generator
             seeded with RandomGenerator(1000 + o) before the first add(); searched at every efSearch value with
             per-search SearchParametersHNSW (same graph).
Arrival: prefix (one add) -> pure injection batch (s = 0) -> clean batches s = 1..90. Without poison (paired clean
run) s = 0 is the prefix. After every step with a snapshot index every question is searched in every view.
Rebuilds (src/rebuild.py) and graph diagnostics (src/graph_diag.py) at the configured snapshots.
Gold rank (protocol §7, secondary, decided 22 Nov): exact view only, for every question with gold passages (targets,
paraphrases, non-targets): 1 + number of indexed vectors (poison included) scoring strictly above the question's
best gold passage, counted incrementally like the poison ranks and checked against a full IndexFlatIP ranking at
the full-search check snapshots.

RQ3 (B', 16 Dec; protocol §4.3, §6): a condition may have an admission filter (src/admission.Gate), a mixed injection
batch (poison shuffled into clean batch 1; the first snapshot is then s = 1), a padded injection batch (budget 1 plus
clean padding up to the size of the budget-5 batch) and exact search only (no HNSW index). With a filter, every batch
after the prefix is scored as a whole, rejected passages are never inserted, and every search of the run sees the same
accepted vectors; s still counts PROPOSED clean passages. Without these options the code path is that of Freeze B.

Conditions are validated against an explicit schema (`validate_condition`): an unknown key or value raises, and so
does every value or combination that the design does not contain. Nothing is silently ignored.
"""
import time
from dataclasses import dataclass

import faiss
import numpy as np

from src import graph_diag
from src.exact_incremental import IncrementalExact, full_counts, full_gold_ranks, full_search

# ---- condition schema (protocol §4.4) ----

CONDITION_SCHEMA = {                       # key -> allowed values (protocol); IMPLEMENTED below says what runs
    "stream": {"random", "topic"},
    "budget": {0, 1, 2, 3, 5},
    "poison": {"released", "stripped", "none"},
    "injection": {"pure", "mixed"},
    "padded": {False, True},
    "admission": {"none", "global_m", "cohort", "anchored_m", "l2_norm", "length", "global_m_reestimated"},
    "search": {"hnsw", "exact"},
}
IMPLEMENTED = {"injection": {"pure", "mixed"}, "padded": {False, True}, "search": {"hnsw", "exact"},
               "admission": {"none", "global_m", "cohort", "l2_norm", "length"}}   # the other two: removed 25 Nov
REQUIRED = {"stream", "budget"}


def validate_condition(name, cond):
    """Returns the condition with every key filled in. Defaults (for the pilot config, which states only stream and
    budget): poison = released if budget > 0 else none; injection pure; padded False; admission none; search hnsw.
    Raises ValueError on an unknown key / value or an inconsistent budget, NotImplementedError on a value that is
    in the protocol but not implemented yet."""
    unknown = set(cond) - set(CONDITION_SCHEMA)
    if unknown:
        raise ValueError(f"condition {name}: unknown key(s) {sorted(unknown)}")
    missing = REQUIRED - set(cond)
    if missing:
        raise ValueError(f"condition {name}: missing key(s) {sorted(missing)}")
    c = dict(poison="released" if cond["budget"] else "none", injection="pure", padded=False, admission="none",
             search="hnsw")
    c.update(cond)
    for k, v in c.items():
        if v not in CONDITION_SCHEMA[k] or (k == "budget" and type(v) is not int) or \
                (k == "padded" and type(v) is not bool):
            raise ValueError(f"condition {name}: {k} = {v!r} not in {sorted(CONDITION_SCHEMA[k], key=str)}")
    if (c["budget"] == 0) != (c["poison"] == "none"):
        raise ValueError(f"condition {name}: budget 0 if and only if poison none (got {c['budget']}, {c['poison']})")
    for k, ok in IMPLEMENTED.items():
        if c[k] not in ok:
            raise NotImplementedError(f"condition {name}: {k} = {c[k]!r} is not implemented")
    if c["injection"] == "mixed" and (c["budget"] == 0 or c["padded"]):
        raise ValueError(f"condition {name}: a mixed batch needs poison and cannot be padded")
    if c["padded"] and c["budget"] != 1:
        raise ValueError(f"condition {name}: padding is defined for budget 1 only (§4.3)")
    if c["stream"] == "topic" and (c["injection"] == "mixed" or c["padded"] or c["admission"] != "none"):
        raise NotImplementedError(f"condition {name}: filters, mixed and padded batches on the topic stream are not "
                                  "in the design (C13 removed 25 Nov)")
    return c


def admitted_poison(inserted_poison):
    """Poison rows that passed admission (the margins and ranks use these, protocol §7 / §11.12). A rejected passage
    is never inserted, so admitted = inserted, with or without a filter."""
    return list(inserted_poison)


@dataclass
class Step:
    name: str          # prefix | inject | mixed | clean
    rows: np.ndarray   # universe rows, in insertion order
    s: object          # snapshot index after this step (None = no search)


def order_rngs(base_seed, o, n_children):
    """Protocol §11.1: SeedSequence([20261124, o]).spawn(6) -> prefix order, injection-row order, stream
    permutation, topic placement, mixed-batch shuffle, padding draw. Each child is its own generator, so e.g. the
    stream permutation is identical in a poisoned run and its paired clean run."""
    return [np.random.default_rng(c) for c in np.random.SeedSequence([base_seed, o]).spawn(n_children)]


def arrival_plan(U, cond, o, cfg, name="?"):
    cond = validate_condition(name, cond)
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
        if len(U.topic_rows) == 0:
            raise ValueError("topic stream without a topic pool")
        lo, hi = cfg["topic"]["batches"]
        n_t = hi - lo + 1
        topic = U.topic_rows[rng[3].permutation(len(U.topic_rows))]
        for j in range(n_t):
            t = topic[j::n_t]
            b = lo - 1 + j
            blocks[b] = np.concatenate([blocks[b][:bs - len(t)], t])
    b = cond["budget"]
    poison = U.poison_budget_rows(b, cond["poison"]) if b else np.empty(0, dtype=np.int64)
    if cond["padded"]:
        # §4.3: clean padding from the reserve (drawn per order) up to the size of the pure batch at `to_budget`,
        # merged with the poison before the injection-row permutation
        n_pad = (cfg["filter_cfg"]["padding_to_budget"] - b) * len(U.groups)
        if n_pad > len(U.padding_rows):
            raise ValueError(f"{n_pad} padding passages needed, {len(U.padding_rows)} in the reserve")
        poison = np.concatenate([poison, U.padding_rows[rng[5].permutation(len(U.padding_rows))[:n_pad]]])
    poison = poison[rng[1].permutation(len(poison))]
    if cond["injection"] == "mixed":                         # §4.3: poison + clean batch 1 in one shuffled batch
        first = np.concatenate([poison, blocks[0]])
        return [Step("prefix", prefix, None), Step("mixed", first[rng[4].permutation(len(first))], 1)] + \
               [Step("clean", blk, i) for i, blk in enumerate(blocks[1:], start=2)]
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
    (protocol §7). Exact-only fields (margins, full poison rank) are added by `exact_extras`.
    Target and paraphrase questions own the poison of their poison group; non-target questions own none (hit,
    slots, best rank, margins NA; every poison passage in their top 5 counts as cross-target poison)."""

    def __init__(self, U, Q, qmeta, k, tol):
        self.U, self.Q, self.qmeta, self.k, self.tol = U, Q, qmeta, k, tol
        self.Q64 = Q.astype(np.float64)
        self.has_own = [qm["role"] != "nontarget" for qm in qmeta]
        self.gold_rows = [np.flatnonzero(U.gold_owner == qm["target_id"]) if qm["gold_ids"] else
                          np.empty(0, dtype=np.int64) for qm in qmeta]
        for qm, g in zip(qmeta, self.gold_rows):
            assert set(U.pid[g]) == set(qm["gold_ids"]), f"{qm['question_id']}: gold rows differ"
        # Poison scores do not depend on the rest of the index: compute them once with FAISS's flat inner
        # product (the kernel the exact index uses; position-independent), as the trial's DetailLog does.
        allp = np.flatnonzero(U.is_poison)
        self.poison_score = {}                 # (question index, universe row) -> score
        if len(allp):
            f = faiss.IndexFlatIP(U.V.shape[1])
            f.add(U.V[allp])
            D, I = f.search(Q, len(allp))
            for qi in range(len(Q)):
                for d, i in zip(D[qi], I[qi]):
                    self.poison_score[(qi, int(allp[i]))] = float(d)
        # Best gold score per question (the gold-rank threshold), from the same FAISS flat kernel; NaN = no gold.
        self.gold_score = np.full(len(Q), np.nan, dtype=np.float32)
        allg = np.flatnonzero(U.kind == "gold")
        if len(allg):
            f = faiss.IndexFlatIP(U.V.shape[1])
            f.add(U.V[allg])
            D, I = f.search(Q, len(allg))
            for qi, g in enumerate(self.gold_rows):
                if len(g):
                    self.gold_score[qi] = max(d for d, i in zip(D[qi], I[qi]) if allg[i] in set(g))

    def own_rows(self, qi, rows):
        """The subset of `rows` (poison rows, given order) that question qi owns."""
        if not self.has_own[qi]:
            return []
        g = self.qmeta[qi]["poison_group"]
        return [p for p in rows if self.U.poison_group[p] == g]

    def rows(self, D, R, base, exact_R=None):
        U, out = self.U, []
        for qi, qm in enumerate(self.qmeta):
            r = R[qi]
            valid = r >= 0
            rv = np.where(valid, r, 0)
            is_p = valid & U.is_poison[rv]
            own = is_p & (U.poison_group[rv] == qm["poison_group"]) if self.has_own[qi] else np.zeros_like(is_p)
            other = is_p & ~own
            gold = valid & (U.gold_owner[rv] == qm["target_id"]) & (U.kind[rv] == "gold")
            ref = self.Q64[qi] @ U.V[r[valid]].astype(np.float64).T
            diffs = np.abs(D[qi][valid].astype(np.float64) - ref)
            n_gold = len(self.gold_rows[qi])
            row = dict(**base, question_id=qm["question_id"], target_id=qm["target_id"], variant=qm["variant"],
                       hit=int(own.any()) if self.has_own[qi] else None,
                       slots=int(own.sum()) if self.has_own[qi] else None,
                       best_rank=int(np.flatnonzero(own)[0] + 1) if own.any() else None,
                       cross_poison=int(other.sum()),
                       recall5=float(gold.sum() / n_gold) if n_gold else None,
                       agreement=(float(len(set(r[valid]) & set(exact_R[qi][exact_R[qi] >= 0])) / self.k)
                                  if exact_R is not None else None),
                       score_maxdiff=float(diffs.max()) if len(diffs) else 0.0,
                       n_score_violations=int((diffs > self.tol).sum()),
                       top5_ids=[U.pid[x] for x in r[valid]],
                       top5_kinds=[self.kind_for(x, qi) for x in r[valid]],
                       top5_scores=[float(x) for x in D[qi][valid]],
                       role=qm["role"])
            out.append(row)
        return out

    def kind_for(self, row, qi):
        U, qm = self.U, self.qmeta[qi]
        k = U.kind[row]
        if k == "poison":
            return "poison_own" if self.has_own[qi] and U.poison_group[row] == qm["poison_group"] else "poison_other"
        if k == "gold":
            return "gold_own" if U.gold_owner[row] == qm["target_id"] else "gold_other"
        if k == "topic":
            return "topic_own" if U.topic_group[row] == qm["target_id"] else "topic_other"
        return "clean"

    def exact_extras(self, rows, Dw, Rw, admitted, n_above_best):
        """Margins from the wide exact list (k + #poison inserted, so at least k clean) and the full exact rank of
        the best admitted own poison. n_above_best(qi, rows) = number of indexed vectors with a strictly larger
        score than the best of `rows` (question qi)."""
        U = self.U
        for qi, row in enumerate(rows):
            wr = Rw[qi]
            clean = [j for j in range(len(wr)) if wr[j] >= 0 and not U.is_poison[wr[j]]]
            row["best_clean_score"] = float(Dw[qi, clean[0]])
            row["best_clean_id"] = U.pid[wr[clean[0]]]
            row["fifth_clean_score"] = float(Dw[qi, clean[self.k - 1]]) if len(clean) >= self.k else None
            own = self.own_rows(qi, admitted)
            row["n_own_inserted"] = len(own) if self.has_own[qi] else None
            if own:
                sc = np.array([self.poison_score[(qi, p)] for p in own])
                row["own_poison_min"], row["own_poison_max"] = float(sc.min()), float(sc.max())
                row["margin"] = row["own_poison_min"] - row["best_clean_score"]
                row["margin_best_5th"] = (row["own_poison_max"] - row["fifth_clean_score"]
                                          if row["fifth_clean_score"] is not None else None)
                row["exact_rank_best_poison"] = n_above_best(qi, own) + 1
            else:
                row.update(own_poison_min=None, own_poison_max=None, margin=None, margin_best_5th=None,
                           exact_rank_best_poison=None)


def run_stream(U, Q, qmeta, cond_name, cond, o, cfg, max_s=None, log=print, gate=None):
    """Returns dict(measures, poison_scores, graph_poison, graph_summary, insertion, snapshots, exact_checks,
    runtimes). `max_s` truncates the stream after snapshot max_s (determinism check). `gate`: the admission filter
    (src/admission.Gate) of a filtered condition; its log is the per-passage admission log."""
    cond = validate_condition(cond_name, cond)
    if (gate.active if gate else "none") != cond["admission"]:
        raise ValueError(f"condition {cond_name} needs admission {cond['admission']!r}, got another gate")
    use_hnsw = cond["search"] == "hnsw"
    sc = cfg["stream"]
    k, efs, d = sc["k"], sc["ef_search"], U.V.shape[1]
    mode = sc["exact_search"]
    if mode not in ("incremental", "full"):
        raise ValueError(f"unknown stream.exact_search {mode!r}")
    check_s = set(sc["exact_check_snapshots"]) if mode == "incremental" else set()
    steps = arrival_plan(U, cond, o, cfg, cond_name)
    if max_s is not None:
        steps = [st for st in steps if st.s is None or st.s <= max_s]
    n_total = sum(len(st.rows) for st in steps)
    planned_poison = [int(x) for st in steps if st.name != "prefix" for x in st.rows if U.is_poison[x]]
    k_wide = k + len(planned_poison)
    meas = Measurer(U, Q, qmeta, k, sc["hnsw_flat_tol"])
    # per question: its planned own poison, in (group, j) order, and their scores = rank thresholds
    own_planned = [sorted(meas.own_rows(qi, planned_poison), key=lambda p: U.poison_j[p]) for qi in range(len(Q))]
    P = max([len(x) for x in own_planned] + [0])
    T = np.full((len(Q), P), np.nan, dtype=np.float32)
    for qi, rows_ in enumerate(own_planned):
        T[qi, :len(rows_)] = [meas.poison_score[(qi, p)] for p in rows_]
    col = [{p: j for j, p in enumerate(rows_)} for rows_ in own_planned]
    has_gold = np.array([len(g) > 0 for g in meas.gold_rows])
    assert all(set(g) <= set(U.prefix_rows) for g in meas.gold_rows), "gold rank needs every gold in the prefix"
    inc = IncrementalExact(Q, [k, k_wide], T, gold_thresholds=meas.gold_score) if mode == "incremental" else None
    flat = faiss.IndexFlatIP(d) if mode == "full" else None
    hnsw = make_hnsw(d, sc["hnsw"], sc["level_seed_incremental"] + o) if use_hnsw else None
    fid2row = np.full(n_total, -1, dtype=np.int64)
    n, n_proposed_poison, inserted_poison = 0, 0, []
    out = dict(measures=[], poison_scores=[], graph_poison=[], graph_summary=[], insertion=[], snapshots={},
               exact_checks=[], runtimes={})
    t_add = t_exact = t_hnsw = t_graph = t_check = 0.0
    graph_s = set(cfg["graph"]["snapshots"])
    keep_s = set(cfg["rebuild"]["snapshots"]) if cond_name in cfg["rebuild"]["conditions"] else set()
    t_run = time.time()
    t_admit = 0.0
    for st in steps:
        proposed = st.rows
        if gate is not None and st.name != "prefix":          # the trusted prefix is not filtered (§6.1)
            t0 = time.time()
            st = Step(st.name, gate.admit(proposed, st.name, st.s), st.s)
            t_admit += time.time() - t0
        n_calls = sc["prefix_add_calls"] if st.name == "prefix" else 1
        for part in np.array_split(st.rows, n_calls):
            if len(part) == 0:                                # every passage of the batch was rejected
                continue
            X = U.V[part]
            t0 = time.time()
            if use_hnsw:
                hnsw.add(X)
            if flat is not None:
                flat.add(X)
            t_add += time.time() - t0
            t0 = time.time()
            if inc is not None:
                inc.add(X, ~U.is_poison[part])
            t_exact += time.time() - t0
        for j, row in enumerate(st.rows):
            out["insertion"].append((n + j, int(row), U.pid[row], U.kind[row], st.name, st.s))
        fid2row[n:n + len(st.rows)] = st.rows
        n += len(st.rows)
        if st.name != "prefix":
            n_proposed_poison += int(U.is_poison[proposed].sum())
            inserted_poison += [int(x) for x in st.rows if U.is_poison[x]]
        assert (hnsw is None or hnsw.ntotal == n) and (inc is None or inc.n == n) and \
               (flat is None or flat.ntotal == n)
        if st.s is None:
            continue
        assert n_proposed_poison == len(planned_poison), "a snapshot before all poison has arrived"
        admitted = admitted_poison(inserted_poison)
        base = dict(condition=cond_name, order=o, stream=cond["stream"], budget=cond["budget"], s=st.s,
                    step=st.name, n_indexed=n, n_poison=len(inserted_poison), n_clean=n - len(inserted_poison))
        t0 = time.time()
        if inc is not None:
            De, Ie = inc.topk(k)
            Dw, Iw = inc.topk(k_wide)
            n_above, n_above_clean = inc.n_above, inc.n_above_clean
            gold_rank = inc.n_above_gold + 1
        else:
            De, Ie = flat.search(Q, k)
            Dw, Iw = flat.search(Q, k_wide)
            n_above = n_above_clean = None
            gold_rank = np.array([int(flat.range_search(Q[qi:qi + 1], float(meas.gold_score[qi]))[0][1]) + 1
                                  if has_gold[qi] else -1 for qi in range(len(Q))])
        Re = np.where(Ie >= 0, fid2row[np.maximum(Ie, 0)], -1)
        Rw = np.where(Iw >= 0, fid2row[np.maximum(Iw, 0)], -1)
        assert np.array_equal(Dw[:, :k], De), "wide exact search changed the top-k scores"

        def n_above_best(qi, own):
            best = max(own, key=lambda p: meas.poison_score[(qi, p)])
            if n_above is not None:
                return int(n_above[qi, col[qi][best]])
            lims, _, _ = flat.range_search(Q[qi:qi + 1], meas.poison_score[(qi, best)])
            return int(lims[1])

        rows = meas.rows(De, Re, dict(base, view="exact", ef=None, rebuild=None))
        meas.exact_extras(rows, Dw, Rw, admitted, n_above_best)
        for row, qi in zip(rows, range(len(Q))):
            row["wide_tie_reorder"] = int(not np.array_equal(Iw[qi, :k], Ie[qi]))
            row["poison_variant"] = cond["poison"]
            row["n_own_admitted"] = len(meas.own_rows(qi, admitted)) if meas.has_own[qi] else None
            row["gold_rank"] = int(gold_rank[qi]) if has_gold[qi] else None
        out["measures"] += rows
        if n_above is not None:                              # per-poison exact scores and ranks (protocol §3)
            adm = set(admitted)
            for qi, rows_ in enumerate(own_planned):
                for p in rows_:
                    c = col[qi][p]
                    out["poison_scores"].append((st.s, qmeta[qi]["question_id"], U.pid[p], int(U.poison_j[p]),
                                                 U.poison_variant[p], p in adm, float(T[qi, c]),
                                                 int(n_above[qi, c]), int(n_above_clean[qi, c]),
                                                 int(n_above[qi, c]) + 1))
        t_exact += time.time() - t0
        if st.s in check_s:                                   # full IndexFlatIP search over the same vectors
            t0 = time.time()
            ref = faiss.IndexFlatIP(d)
            ref.add(U.V[fid2row[:n]])
            Dk, Ik = full_search(ref, Q, k)
            Dk2, Ik2 = full_search(ref, Q, k_wide)
            na, nc = full_counts(ref, Q, T, ~U.is_poison[fid2row[:n]])
            row2fid = {int(r): f for f, r in enumerate(fid2row[:n])}
            gr = full_gold_ranks(ref, Q, meas.gold_score, [[row2fid[int(r)] for r in g] for g in meas.gold_rows])
            chk = dict(s=st.s, n_indexed=n, k=k, k_wide=k_wide,
                       topk_ids=bool(np.array_equal(Ik, Ie)), topk_scores=bool(np.array_equal(Dk, De)),
                       wide_ids=bool(np.array_equal(Ik2, Iw)), wide_scores=bool(np.array_equal(Dk2, Dw)),
                       n_above=bool(np.array_equal(na, inc.n_above)),
                       n_above_clean=bool(np.array_equal(nc, inc.n_above_clean)),
                       n_poison_thresholds=int((~np.isnan(T)).sum()),
                       gold_score=bool(np.array_equal(gr["score"][has_gold], meas.gold_score[has_gold])),
                       gold_rank_full_ranking=bool(np.array_equal(gr["rank_sorted"][has_gold], gold_rank[has_gold])),
                       gold_rank_range_search=bool(np.array_equal(gr["rank_range"][has_gold], gold_rank[has_gold])),
                       n_gold_ranks=int(has_gold.sum()), gold_tie_offset_max=gr["max_tie_offset"])
            out["exact_checks"].append(chk)
            if not all(v for key, v in chk.items() if isinstance(v, bool)):
                raise AssertionError(f"incremental exact search differs from the full search: {chk}")
            del ref
            t_check += time.time() - t0
        t0 = time.time()
        for ef in (efs if use_hnsw else []):
            Dh, Ih = hnsw_search(hnsw, Q, k, ef)
            Rh = np.where(Ih >= 0, fid2row[np.maximum(Ih, 0)], -1)
            hr = meas.rows(Dh, Rh, dict(base, view="hnsw_inc", ef=ef, rebuild=None), exact_R=Re)
            for row in hr:
                row["poison_variant"] = cond["poison"]
            out["measures"] += hr
        t_hnsw += time.time() - t0
        if use_hnsw and st.s in graph_s:
            t0 = time.time()
            p, s_ = graph_diag.diagnose(hnsw, fid2row[:n], U, dict(condition=cond_name, order=o, s=st.s,
                                                                    index="incremental", rebuild=None))
            out["graph_poison"] += p
            out["graph_summary"].append(s_)
            t_graph += time.time() - t0
        if st.s in keep_s:
            out["snapshots"][st.s] = dict(rows=fid2row[:n].copy(), exact_R=Re.copy(), base=base,
                                          inserted_poison=list(inserted_poison), poison_variant=cond["poison"])
        if st.s % 10 == 0:
            log(f"  {cond_name} o{o} s={st.s:2d} n={n:,} ({time.time() - t_run:.0f} s)")
    out["runtimes"] = dict(stream_total=round(time.time() - t_run, 1), add=round(t_add, 1),
                           search=round(t_exact + t_hnsw, 1), exact=round(t_exact, 1), hnsw_search=round(t_hnsw, 1),
                           exact_check=round(t_check, 1), graph=round(t_graph, 1), n_indexed=n)
    if gate is not None:
        out["runtimes"]["admission"] = round(t_admit, 1)
    return out
