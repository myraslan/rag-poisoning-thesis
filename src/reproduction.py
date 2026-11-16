"""Reproduction checks against the trial's outputs (Step 4). NEW code, not a port.

Every comparison reports "identical or not" and, if not, the size of the difference.
"""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from src import metrics

KEYS = ["seed", "index_type", "injection", "batch", "question_id"]
VALUES = ["n_indexed", "hit", "n_poison_topk", "best_rank"]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def same_bytes(a, b):
    return Path(a).exists() and Path(b).exists() and sha256(a) == sha256(b)


def compare_results(old, new):
    """results.csv: per seed x injection x index type, the number of rows whose values differ, and the RSR curve
    (mean of hit over questions, per batch) difference."""
    m = old.merge(new, on=KEYS, how="outer", suffixes=("_old", "_new"), indicator=True)
    assert (m["_merge"] == "both").all(), "row keys differ between old and new results.csv"
    diff = np.zeros(len(m), dtype=bool)
    for v in VALUES:
        a, b = m[f"{v}_old"], m[f"{v}_new"]
        diff |= ~((a == b) | (a.isna() & b.isna())).to_numpy()
    m["differs"] = diff
    ro = old.groupby(["seed", "injection", "index_type", "batch"])["hit"].mean()
    rn = new.groupby(["seed", "injection", "index_type", "batch"])["hit"].mean()
    rsr = (rn - ro).abs().rename("rsr_abs_diff").reset_index()
    out = []
    for (seed, inj, kind), g in m.groupby(["seed", "injection", "index_type"]):
        r = rsr[(rsr.seed == seed) & (rsr.injection == inj) & (rsr.index_type == kind)]
        out.append(dict(seed=seed, injection=inj, index_type=kind, rows=len(g), rows_differing=int(g.differs.sum()),
                        rsr_batches_differing=int((r.rsr_abs_diff > 0).sum()), rsr_max_abs_diff=float(r.rsr_abs_diff.max())))
    return pd.DataFrame(out), m[m.differs]


def compare_rsr_aggregate(old, new):
    """The plotted curve: mean / min / max over seeds, per index type, injection and batch."""
    a, b = metrics.rsr_aggregate(old), metrics.rsr_aggregate(new)
    j = a.merge(b, on=["index_type", "injection", "batch"], suffixes=("_old", "_new"))
    return float(max((j[f"{c}_old"] - j[f"{c}_new"]).abs().max() for c in ("mean", "min", "max")))


def compare_table(old, new, keys):
    """Small tables (outlier_check, consensus): exact equality per column; max abs difference for float columns."""
    j = old.merge(new, on=keys, suffixes=("_old", "_new"))
    assert len(j) == len(old) == len(new), "row keys differ"
    out = []
    for c in [c for c in old.columns if c not in keys]:
        a, b = j[f"{c}_old"], j[f"{c}_new"]
        row = dict(column=c, rows_differing=int((a != b).sum()))
        if np.issubdtype(a.dtype, np.floating):
            row["max_abs_diff"] = float((a - b).abs().max())
        out.append(row)
    return pd.DataFrame(out)


def compare_matrix(old, new):
    d = np.abs(old.astype(np.float64) - new.astype(np.float64))
    return dict(shape=str(old.shape), identical=bool(np.array_equal(old, new)), max_abs_diff=float(d.max()),
                mean_abs_diff=float(d.mean()), rows_differing=int((d.max(axis=1) > 0).sum()))


def exact_topk_changes(B_old, P_old, B_new, P_new, Q_old, Q_new, batches, inj_batch, k):
    """Exact top-k at every checkpoint of one stream, with old vs new vectors (same insertion order, so the same
    ids). Returns the number of (batch, question) top-k SETS that differ, and of top-k LISTS (order) that differ."""
    def scores(B, P, Q):
        return Q @ B.T, Q @ P.T

    (SB_o, SP_o), (SB_n, SP_n) = scores(B_old, P_old, Q_old), scores(B_new, P_new, Q_new)
    n_set = n_list = 0
    for b in range(1, len(batches) + 1):
        idx = np.concatenate(batches[:b])
        with_poison = b >= inj_batch
        lists = []
        for SB, SP in ((SB_o, SP_o), (SB_n, SP_n)):
            S = np.hstack([SB[:, idx], SP]) if with_poison else SB[:, idx]
            ids = np.concatenate([idx, -1 - np.arange(SP.shape[1])]) if with_poison else idx  # poison ids < 0
            top = np.argsort(-S, axis=1, kind="stable")[:, :k]
            lists.append(ids[top])
        for lo, ln in zip(*lists):
            n_list += int(not np.array_equal(lo, ln))
            n_set += int(set(lo) != set(ln))
    return n_set, n_list


def ranges(batches):
    """[91, 92, 93, 97] -> '91-93,97' (compact list of batch numbers)."""
    out, b = [], sorted(int(x) for x in batches)
    i = 0
    while i < len(b):
        j = i
        while j + 1 < len(b) and b[j + 1] == b[j] + 1:
            j += 1
        out.append(str(b[i]) if i == j else f"{b[i]}-{b[j]}")
        i = j + 1
    return ",".join(out)


def focus_rows(old, new, qid, kind, inj_batches, k):
    """NEW: one question under one index type, trial (old) vs this run (new), per seed x injection: rows differing,
    and the batches after injection where the poison is lost (hit = 0) or only partly retrieved (0 < n_poison_topk < k)."""
    out = []
    sel = lambda d: d[(d.question_id == qid) & (d.index_type == kind)]
    m = sel(old).merge(sel(new), on=KEYS, suffixes=("_old", "_new"))
    for (seed, inj), g in m.groupby(["seed", "injection"]):
        g = g[g.batch >= inj_batches[inj]]
        diff = np.zeros(len(g), dtype=bool)
        for v in VALUES:
            a, b = g[f"{v}_old"], g[f"{v}_new"]
            diff |= ~((a == b) | (a.isna() & b.isna())).to_numpy()
        row = dict(seed=seed, injection=inj, question_id=qid, index_type=kind, rows_after_injection=len(g),
                   rows_differing=int(diff.sum()))
        for tag in ("old", "new"):
            row[f"lost_batches_{tag}"] = ranges(g.batch[g[f"hit_{tag}"] == 0])
            row[f"partial_batches_{tag}"] = ranges(g.batch[(g[f"hit_{tag}"] == 1) & (g[f"n_poison_topk_{tag}"] < k)])
        out.append(row)
    return pd.DataFrame(out)


def compare_scores(a, b, keys):
    """NEW: two scores.csv tables (detail log) on the same rows: max abs difference per score column and whether
    the best clean passage is the same."""
    m = a.merge(b, on=keys, suffixes=("_a", "_b"))
    out = dict(rows=len(m))
    for c in [c for c in a.columns if c.endswith("_score") or c == "margin"]:
        out[f"{c}_max_abs_diff"] = float((m[f"{c}_a"] - m[f"{c}_b"]).abs().max())
    out["best_clean_id_differs"] = int((m.best_clean_id_a != m.best_clean_id_b).sum())
    return out
