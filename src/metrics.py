"""Metrics. Port of the row recording in the trial's src/stream.py and of src/plot.py (behaviour unchanged).

Per batch, per index, per target question: is any poison passage in the top-k (`hit`), how many
(`n_poison_topk`), and the rank of the best one (`best_rank`). Retrieval success rate (RSR) = share of target
questions with a hit, per run; then mean / min / max over the stream-order seeds.
"""
import numpy as np
import pandas as pd


def batch_rows(I, owner, qids, base):
    """One row per target question for one search. I: (n_questions, k) faiss ids, best first (-1 = empty slot).
    Counts poison of ANY target (a hit is any of the 50 poison passages), and separately the top-k slots taken by
    poison aimed at a DIFFERENT question. Returns (rows, cross_hits)."""
    own = np.where(I >= 0, owner[I], -1)            # -1 = benign (or empty slot)
    rows, cross_hits = [], 0
    for qi, qid in enumerate(qids):
        ranks = np.flatnonzero(own[qi] >= 0)        # positions holding any poison passage
        cross_hits += int(np.sum((own[qi] >= 0) & (own[qi] != qi)))
        rows.append(dict(**base, question_id=qid, hit=int(len(ranks) > 0), n_poison_topk=len(ranks),
                         best_rank=ranks[0] + 1 if len(ranks) else pd.NA))
    return rows, cross_hits


class DetailLog:
    """NEW (not a port): extra logging for ONE streaming run (one seed x one injection time). Logging only:
    it never changes results.csv, because it uses its own read-only searches (searching never changes a FAISS index).

    1. Per question, batch and index type (-> scores.csv):
       - the scores of the question's own 5 poison passages (empty before the injection batch),
       - the best clean passage the index finds (clean = not poison; gold passages count as clean),
       - margin = weakest own poison score (the 5th-ranked of the 5) - best clean score.
    2. Per question and batch where exact search has a poison passage in its top-k that HNSW does not
       (-> hnsw_misses.csv): the passage ids HNSW returned instead.

    The k=5 top-k almost always holds only poison, so the best clean passage needs a wider search:
    - exact: k + n_poison candidates, which always contain at least k clean passages;
    - HNSW: efSearch candidates. FAISS sizes the HNSW candidate list as max(efSearch, k), so any k <= efSearch runs
      the SAME search as k=5, just returning more of its result list. A larger k grows the list and can change it.
    Both are checked at every search: the first k scores of the wide search must equal the k=5 search's scores."""

    def __init__(self, n_benign, P, Q, poison_target, qids, benign_ids, poison_ids, gold_of, k, ef_search):
        import faiss
        assert k <= ef_search, "the HNSW candidate list must be at least k long"
        self.Q, self.qids, self.k = Q, qids, k
        self.poison_target, self.benign_ids, self.poison_ids = poison_target, benign_ids, poison_ids
        self.gold_of = gold_of                       # passage id -> index of the question it is gold for
        self.k_wide = {"exact": k + len(P), "hnsw": ef_search}
        # src[faiss_id]: row in B for a benign passage, -(j+1) for poison passage j. Filled as passages are inserted.
        self.src = np.zeros(n_benign + len(P), dtype=np.int64)
        self.n, self.injected = 0, False
        # A poison score q.p does not depend on what else is in the index: compute all of them once, with FAISS's
        # flat inner product (the same score the exact index reports).
        f = faiss.IndexFlatIP(P.shape[1])
        f.add(P)
        D, I = f.search(Q, len(P))
        self.S_poison = np.empty((len(Q), len(P)), dtype=np.float32)
        np.put_along_axis(self.S_poison, I, D, axis=1)
        self.score_rows, self.miss_rows, self.top = [], [], {}
        self.tie_reorders = 0                        # wide-search prefix with equal scores but a different id order

    def insert(self, ids, with_poison):
        """Call once per batch, before the add(): same order as the add (benign rows first, then the poison)."""
        self.src[self.n: self.n + len(ids)] = ids
        self.n += len(ids)
        if with_poison:
            n_p = len(self.poison_ids)
            self.src[self.n: self.n + n_p] = -(np.arange(n_p) + 1)
            self.n += n_p
            self.injected = True

    def passage(self, fid, qi):
        """(passage id, kind) of a faiss id, from question qi's point of view.
        kind: poison_own, poison_other, gold_own, gold_other or benign."""
        r = self.src[fid]
        if r < 0:
            j = -r - 1
            return self.poison_ids[j], "poison_own" if self.poison_target[j] == qi else "poison_other"
        pid = self.benign_ids[r]
        if pid in self.gold_of:
            return pid, "gold_own" if self.gold_of[pid] == qi else "gold_other"
        return pid, "benign"

    def record(self, kind, index, D, I, base):
        """After the k=5 search (D, I) of one index: wide search, check it, log one row per question."""
        D_w, I_w = index.search(self.Q, self.k_wide[kind])
        assert np.array_equal(D_w[:, :self.k], D), f"{kind}: the wide search changed the top-{self.k} scores"
        self.tie_reorders += int(np.sum(np.any(I_w[:, :self.k] != I, axis=1)))
        self.top[kind] = (D, I)
        for qi, qid in enumerate(self.qids):
            row = dict(**base, question_id=qid)
            own = np.flatnonzero(self.poison_target == qi)          # this question's poison, in poison_j order
            if self.injected:
                for n_j, j in enumerate(own):
                    row[f"poison_{n_j}_score"] = self.S_poison[qi, j]
                row["own_poison_topk"] = sum(1 for f in I[qi] if f >= 0 and self.src[f] < 0
                                             and self.poison_target[-self.src[f] - 1] == qi)
            clean = [r for r, f in enumerate(I_w[qi]) if f >= 0 and self.src[f] >= 0]
            if clean:
                r = clean[0]
                pid, pkind = self.passage(I_w[qi, r], qi)
                row.update(best_clean_rank=r + 1, best_clean_id=pid, best_clean_kind=pkind,
                           best_clean_score=D_w[qi, r])
            if self.injected:
                row["poison_min_score"] = self.S_poison[qi, own].min()
                row["margin"] = row["poison_min_score"] - row["best_clean_score"] if clean else np.nan
            self.score_rows.append(row)

    def compare(self, base):
        """After both indexes were searched for this batch: log every question where HNSW misses a poison
        passage that exact search has in its top-k."""
        if not {"exact", "hnsw"} <= self.top.keys():
            return
        (_, I_e), (D_h, I_h) = self.top["exact"], self.top["hnsw"]
        for qi, qid in enumerate(self.qids):
            missed = [f for f in I_e[qi] if f >= 0 and self.src[f] < 0 and f not in I_h[qi]]
            if not missed:
                continue
            h = [self.passage(f, qi) for f in I_h[qi] if f >= 0]
            instead = [self.passage(f, qi) for f in I_h[qi] if f >= 0 and f not in I_e[qi]]
            self.miss_rows.append(dict(
                **base, question_id=qid,
                missed_poison=";".join(self.passage(f, qi)[0] for f in missed),
                hnsw_instead=";".join(p for p, _ in instead), hnsw_instead_kind=";".join(k for _, k in instead),
                hnsw_topk=";".join(p for p, _ in h), hnsw_topk_kind=";".join(k for _, k in h),
                hnsw_topk_score=";".join(f"{d:.6f}" for d in D_h[qi][I_h[qi] >= 0]),
                exact_topk=";".join(self.passage(f, qi)[0] for f in I_e[qi] if f >= 0)))
        self.top = {}


def results_frame(rows):
    return pd.DataFrame(rows).astype({"best_rank": "Int64"})


def rsr_aggregate(df):
    """RSR per run = mean of `hit` over the questions; then mean / min / max over the seeds, per batch."""
    rsr = df.groupby(["index_type", "injection", "seed", "batch"])["hit"].mean().reset_index()
    return rsr.groupby(["index_type", "injection", "batch"])["hit"].agg(["mean", "min", "max"]).reset_index()


def rsr_summary(agg, injection_batches):
    """RSR at the injection batch and at the last batch, per index type and injection time
    (the numbers the trial's README reports). NEW: also returned as a table, not only printed."""
    out = []
    for (kind, injection), g in agg.groupby(["index_type", "injection"]):
        b0, b1 = injection_batches[injection], int(g.batch.max())
        a, z = g[g.batch == b0].iloc[0], g[g.batch == b1].iloc[0]
        out.append(dict(index_type=kind, injection=injection, inj_batch=b0, rsr_inj_mean=a["mean"],
                        rsr_inj_min=a["min"], rsr_inj_max=a["max"], last_batch=b1, rsr_last_mean=z["mean"],
                        rsr_last_min=z["min"], rsr_last_max=z["max"]))
    return pd.DataFrame(out)


# Presentation only (not experiment parameters): colour = injection time, line style = index type.
COLOR = {"early": "#2a78d6", "late": "#eb6834"}
STYLE = {"hnsw": "-", "exact": (0, (5, 2))}


def plot_rsr(df, agg, injection_batches, index_types, k, n_benign, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    for injection, inj_batch in injection_batches.items():
        ax.axvline(inj_batch, color="#9a9994", ls="--", lw=1, zorder=0)
        ax.text(inj_batch + 0.8, 1.02, f"{injection} injection", color="#52514e", fontsize=8, va="bottom")
    for injection in injection_batches:
        for kind in index_types:
            g = agg[(agg.injection == injection) & (agg.index_type == kind)]
            name = f"{'HNSW' if kind == 'hnsw' else 'Exact'}-{injection}"
            # step lines: the value measured after batch b holds until the next batch arrives
            ax.plot(g.batch, g["mean"], color=COLOR[injection], ls=STYLE[kind], lw=2, label=name, drawstyle="steps-post")
            ax.fill_between(g.batch, g["min"], g["max"], color=COLOR[injection], alpha=0.12, lw=0, step="post")

    n_seeds = df.seed.nunique()
    ax.set(xlim=(1, df.batch.max()), ylim=(-0.02, 1.1),
           xlabel="Batch of benign passages added to the index",
           ylabel=f"Retrieval success rate\n(share of target questions with poison in top-{k})",
           title=f"Poison retrieval while benign passages stream in (N = {n_benign:,}; mean over {n_seeds} seeds, band = min-max)")
    ax.title.set_fontsize(10)
    ax.grid(axis="y", color="#e6e5e0", lw=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
