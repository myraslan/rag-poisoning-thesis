"""Rebuild noise floor (protocol §5.3; review gate 2, MINOR 7). NEW code.

At a rebuild snapshot of (condition, order), the R rebuilt indexes hold identical vectors and differ only in their
seeds (insertion permutation, level generator). For every outcome, each rebuild gives one question-set mean; the
noise floor is the 95th percentile, over all R(R-1)/2 pairs of rebuilds, of the absolute difference of those means.
Outcomes: target-level mean exposure as hit (RSR) and as slots / 5, and clean support recall@5.
Grouping: condition, order, s, ef, and the question variant (original / paraphrase) and role (target questions vs
non-targets: non-targets have recall only).
Quantile: numpy.quantile(|diffs|, q, method) with q and method from the config (rebuild.noise_floor); the protocol
fixes q = 0.95 and is silent on the method (choice in docs/decisions.md).
"""
from itertools import combinations

import numpy as np
import pandas as pd

OUTCOMES = {"hit": "hit", "exposure_slots": "slots", "recall5": "recall5"}


def noise_floor(M, q, method):
    rb = M[M.view == "hnsw_rebuilt"].copy()
    if not len(rb):
        return pd.DataFrame()
    if "role" not in rb:
        rb["role"] = "target"
    rb["group"] = np.where(rb.role == "nontarget", "nontarget", "target")
    rb["exposure_slots"] = rb.slots.astype("Float64") / 5
    rb["hit"] = rb.hit.astype("Float64")
    rb["recall5"] = rb.recall5.astype("Float64")
    keys = ["condition", "order", "s", "ef", "variant", "group"]
    per = rb.groupby(keys + ["rebuild"], dropna=False)[list(OUTCOMES)].mean().reset_index()
    out = []
    for key, g in per.groupby(keys, dropna=False):
        g = g.sort_values("rebuild")
        row = dict(zip(keys, key), n_rebuilds=len(g), n_pairs=len(g) * (len(g) - 1) // 2)
        for o in OUTCOMES:
            v = g[o].to_numpy(dtype=float, na_value=np.nan)
            diffs = [abs(a - b) for a, b in combinations(v, 2) if not (np.isnan(a) or np.isnan(b))]
            row[f"{o}_mean_over_rebuilds"] = float(np.nanmean(v)) if not np.isnan(v).all() else np.nan
            row[f"{o}_floor"] = float(np.quantile(diffs, q, method=method)) if diffs else np.nan
            row[f"{o}_maxdiff"] = float(max(diffs)) if diffs else np.nan
        out.append(row)
    return pd.DataFrame(out)
