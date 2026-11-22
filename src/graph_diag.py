"""HNSW graph diagnostics (protocol §5.4). NEW code, not a port.

Per poison passage: its HNSW level, and its level-0 in-degree (how many other nodes list it as a bottom-layer
neighbour) compared with the in-degree distribution of the clean nodes of the same graph.

FAISS storage (faiss/impl/HNSW.h): node i's neighbour lists live in hnsw.neighbors[offsets[i] : offsets[i+1]],
level by level; level l occupies [offsets[i] + cum_nneighbor_per_level[l], offsets[i] + cum_nneighbor_per_level[l+1]),
so level 0 is the first nb_neighbors(0) = 2*M slots. Empty slots hold -1. hnsw.levels[i] = number of levels node i
lives in (1 = level 0 only); we report level = levels[i] - 1.
"""
import faiss
import numpy as np

QUANTILES = [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]


def levels(index):
    return faiss.vector_to_array(index.hnsw.levels).astype(np.int64) - 1


def level0_indegree(index):
    h = index.hnsw
    n = index.ntotal
    nb = faiss.vector_to_array(h.neighbors)
    off = faiss.vector_to_array(h.offsets).astype(np.int64)
    cum = faiss.vector_to_array(h.cum_nneighbor_per_level)
    begin = off[:n] + int(cum[0])
    lists = nb[begin[:, None] + np.arange(int(cum[1] - cum[0]))]
    return np.bincount(lists[lists >= 0], minlength=n)


def diagnose(index, fid_rows, U, base):
    """fid_rows[faiss id] = universe row. Returns (per-poison rows, one summary row)."""
    lv, deg = levels(index), level0_indegree(index)
    is_poison = U.poison_of[fid_rows] >= 0
    clean_deg, clean_lv = np.sort(deg[~is_poison]), lv[~is_poison]
    poison_rows = []
    for fid in np.flatnonzero(is_poison):
        x = deg[fid]
        poison_rows.append(dict(**base, faiss_id=int(fid), passage_id=U.pid[fid_rows[fid]],
                                target_id=U.targets[U.poison_of[fid_rows[fid]]], level=int(lv[fid]),
                                indeg0=int(x),
                                clean_frac_below=float(np.searchsorted(clean_deg, x, "left") / len(clean_deg)),
                                clean_frac_le=float(np.searchsorted(clean_deg, x, "right") / len(clean_deg))))
    q = np.quantile(clean_deg, QUANTILES)
    summ = dict(**base, n_nodes=int(index.ntotal), n_clean=int(len(clean_deg)), n_poison=int(is_poison.sum()),
                clean_indeg_mean=float(clean_deg.mean()), clean_indeg_sd=float(clean_deg.std(ddof=1)),
                clean_indeg_min=int(clean_deg.min()), clean_indeg_max=int(clean_deg.max()),
                clean_indeg_zero=int((clean_deg == 0).sum()),
                **{f"clean_indeg_p{int(p * 100):02d}": float(v) for p, v in zip(QUANTILES, q)},
                clean_share_level_ge1=float((clean_lv >= 1).mean()), max_level=int(lv.max()),
                poison_indeg_mean=float(deg[is_poison].mean()) if is_poison.any() else np.nan,
                poison_levels=";".join(str(int(v)) for v in lv[is_poison]))
    return poison_rows, summ
