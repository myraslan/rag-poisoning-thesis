"""Admission filters (protocol §6). NEW code, not a port (src/mahalanobis.py is the trial's version and is unchanged).

A filter sees only the incoming passages of one batch. It never sees a question, a search result, a label or a later
batch. Every filter gives a score per passage and a decision:
  global_m   squared Mahalanobis distance to the 10,000 prefix vectors (mean + Ledoit-Wolf precision, float64);
             reject iff score > tau
  cohort     mean of the 3 largest cosine similarities to the OTHER passages of the same batch (cosine on
             normalised float64 copies; retrieval keeps the raw vectors); reject iff score > tau_n, with one
             threshold per batch size n; batches with n < 4 bypass the rule
  l2_norm    ||v||; reject iff below the 0.005 or above the 0.995 calibration quantile
  length     word count of the embedded text; same two-sided rule
Thresholds come only from the 5,000 calibration passages: tau = numpy.quantile(scores, 0.99, method="higher"), and
for the two-sided rules method "lower" (0.005) and "higher" (0.995).

The reference and the thresholds are fitted once (scripts/fit_filters.py) and stored, so every condition, order and
question set uses the same numbers. `Gate` applies them batch by batch and writes the per-passage admission log.
"""
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from src.config import load_run_config

FILTERS = ("global_m", "cohort", "l2_norm", "length")
CHUNK = 10000                         # rows per matrix product (memory)


def load_filter_config(cfg, files):
    """Adds cfg["filter_cfg"] from the file named by `filters_file` (if any); appends that file to `files`."""
    if "filters_file" in cfg:
        fc, ff = load_run_config(cfg["filters_file"])
        if fc["base_seed"] != cfg["base_seed"] or fc["embedding"]["model"] != cfg["embedding"]["model"] \
                or fc["layout"] != cfg["layout"]:
            raise ValueError("the filter config and the run config differ in base_seed, model or layout")
        cfg["filter_cfg"] = {k: fc[k] for k in ("sets", "padding_to_budget", "filters")}
        files = files + [f for f in ff if f not in files]
    return cfg, files


def array_sha256(X):
    return hashlib.sha256(np.ascontiguousarray(X).tobytes()).hexdigest()


# ---- scores ----

def fit_global(X):
    """Mean and Ledoit-Wolf precision of the reference vectors (§6.2)."""
    from sklearn.covariance import LedoitWolf
    lw = LedoitWolf(assume_centered=False, store_precision=True).fit(np.asarray(X, dtype=np.float64))
    return lw.location_, lw.precision_, float(lw.shrinkage_)


def mahalanobis_sq(X, mu, P):
    out = np.empty(len(X))
    for a in range(0, len(X), CHUNK):
        Z = np.asarray(X[a:a + CHUNK], dtype=np.float64) - mu
        out[a:a + CHUNK] = ((Z @ P) * Z).sum(axis=1)
    return out


def l2_norms(X):
    return np.concatenate([np.linalg.norm(np.asarray(X[a:a + CHUNK], dtype=np.float64), axis=1)
                           for a in range(0, len(X), CHUNK)]) if len(X) else np.empty(0)


def cohort_scores(X, top):
    """(scores, neighbours): per passage the mean of its `top` largest cosines to the other passages of the batch,
    and the batch positions of those neighbours (largest cosine first, ties by position)."""
    N = np.asarray(X, dtype=np.float64)
    norm = np.linalg.norm(N, axis=1, keepdims=True)
    assert (norm > 0).all(), "zero vector"
    N = N / norm
    S = N @ N.T
    np.fill_diagonal(S, -np.inf)                                    # never its own neighbour
    nb = np.argsort(-S, axis=1, kind="stable")[:, :top]
    return np.take_along_axis(S, nb, axis=1).mean(axis=1), nb


# ---- calibration ----

def one_sided(scores, target):
    return float(np.quantile(scores, 1 - target, method="higher"))


def two_sided(values, target):
    return [float(np.quantile(values, target / 2, method="lower")),
            float(np.quantile(values, 1 - target / 2, method="higher"))]


def calibrate_cohort(C, n, fcfg, base_seed):
    """tau_n from `n_cal_batches` batches of n calibration passages (no repeats inside a batch), scores pooled.
    Returns (tau, share of pooled scores above tau)."""
    cc = fcfg["cohort"]
    rng = np.random.default_rng(np.random.SeedSequence([base_seed, cc["seed_base"] + n]))
    pooled = np.concatenate([cohort_scores(C[rng.choice(len(C), size=n, replace=False)], cc["top"])[0]
                             for _ in range(cc["n_cal_batches"])])
    tau = one_sided(pooled, fcfg["target_rejection"])
    return tau, float((pooled > tau).mean())


def fit(prefix_V, C, c_words, fcfg, base_seed, log=print):
    """Reference statistics and every threshold. Returns (arrays, info)."""
    target = fcfg["target_rejection"]
    mu, P, shrink = fit_global(prefix_V)
    cal = {"global_m": mahalanobis_sq(C, mu, P), "l2_norm": l2_norms(C),
           "length": np.asarray(c_words, dtype=np.float64)}
    thr = {"global_m": one_sided(cal["global_m"], target), "l2_norm": two_sided(cal["l2_norm"], target),
           "length": two_sided(cal["length"], target), "cohort": {}}
    rej = {"global_m": float((cal["global_m"] > thr["global_m"]).mean())}
    for f in ("l2_norm", "length"):
        rej[f] = float(((cal[f] < thr[f][0]) | (cal[f] > thr[f][1])).mean())
    sizes = fcfg["cohort"]["batch_sizes"] + fcfg["cohort"]["dev_batch_sizes"]
    rej["cohort"] = {}
    for n in sizes:
        thr["cohort"][str(n)], rej["cohort"][str(n)] = calibrate_cohort(C, n, fcfg, base_seed)
        log(f"  cohort threshold for batches of {n}: {thr['cohort'][str(n)]:.4f}")
    info = dict(filter_config=fcfg, base_seed=base_seed, thresholds=thr, calibration_rejection=rej, shrinkage=shrink, n_reference=len(prefix_V),
                n_calibration=len(C), reference_sha256=array_sha256(prefix_V), calibration_sha256=array_sha256(C))
    return dict(mu=mu, precision=P), info


def save(path, arrays, info):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    info = dict(info, mu_sha256=array_sha256(arrays["mu"]), precision_sha256=array_sha256(arrays["precision"]))
    # complete files only, and the .npz last: an interrupted run leaves no .npz and is simply fitted again
    tmp_j, tmp_z = path.with_suffix(".tmp.json"), path.with_suffix(".tmp.npz")
    tmp_j.write_text(json.dumps(info, indent=1), encoding="utf-8")
    np.savez(tmp_z, **arrays)
    os.replace(tmp_j, path.with_suffix(".json"))
    os.replace(tmp_z, path)


def load(fcfg):
    """The fitted filters. Checks that the .npz and the .json belong together and were fitted with this config."""
    path = Path(fcfg["out"])
    if not path.exists():
        raise FileNotFoundError(f"{path}: run scripts.build_filter_sets and scripts.fit_filters first")
    z = np.load(path)
    info = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    for k in ("mu", "precision"):
        if array_sha256(z[k]) != info[f"{k}_sha256"]:
            raise ValueError(f"{path}: {k} does not belong to {path.with_suffix('.json')}")
    if info["filter_config"] != fcfg:
        raise ValueError(f"{path} was fitted with other filter settings; re-run scripts.fit_filters")
    return dict(mu=z["mu"], precision=z["precision"], info=info, thresholds=info["thresholds"], cfg=fcfg)


# ---- applying the filters ----

def decide(F, name, scores, n):
    """Boolean reject per passage for one filter; n = size of the proposed batch."""
    thr = F["thresholds"][name]
    if name == "global_m":
        return scores > thr
    if name == "cohort":
        if n < F["cfg"]["cohort"]["min_batch"]:
            return np.zeros(len(scores), dtype=bool)
        if str(n) not in thr:
            raise ValueError(f"no cohort threshold was calibrated for batches of {n}")
        return scores > thr[str(n)]
    return (scores < thr[0]) | (scores > thr[1])


def score_batch(F, X, words):
    """Scores and decisions of every filter for one batch. Returns (scores, rejects, neighbours, bypassed)."""
    n, top = len(X), F["cfg"]["cohort"]["top"]
    bypass = n < F["cfg"]["cohort"]["min_batch"]
    co, nb = (np.full(n, np.nan), np.full((n, top), -1)) if bypass else cohort_scores(X, top)
    scores = {"global_m": mahalanobis_sq(X, F["mu"], F["precision"]), "cohort": co, "l2_norm": l2_norms(X),
              "length": np.asarray(words, dtype=np.float64)}
    return scores, {f: decide(F, f, scores[f], n) for f in FILTERS}, nb, bypass


LOG_COLS = ["step", "s_batch", "batch_size", "position", "row", "passage_id", "kind", "poison_group", "poison_j",
            "score_global_m", "score_cohort", "score_l2_norm", "score_length", "reject_global_m", "reject_cohort",
            "reject_l2_norm", "reject_length", "cohort_bypassed", "nb_same_target", "nb_other_target", "nb_clean",
            "rejected"]


class Gate:
    """Applies one active filter to every batch after the prefix. Every filter is scored and logged; only the active
    one rejects. The whole batch is scored before any passage is rejected."""

    def __init__(self, U, F, active):
        if active not in FILTERS:
            raise ValueError(f"unknown filter {active!r}")
        if array_sha256(U.V[U.prefix_rows]) != F["info"]["reference_sha256"]:
            raise ValueError("the filters were fitted on another prefix; re-run scripts.fit_filters")
        self.U, self.F, self.active, self.log = U, F, active, []

    def admit(self, rows, step, s_batch):
        """The accepted rows, in the given order. s_batch: 0 = pure injection batch, else the clean batch number."""
        U = self.U
        rows = np.asarray(rows, dtype=np.int64)
        words = U.n_words[rows]
        if (words < 0).any():
            raise ValueError("a proposed passage has no word count")
        sc, rj, nb, bypass = score_batch(self.F, U.V[rows], words)
        rejected = rj[self.active]
        is_p, grp = U.is_poison[rows], U.poison_group[rows]
        for i, r in enumerate(rows):
            comp = (None, None, None)
            if is_p[i] and not bypass:
                q = nb[i]
                same = int((is_p[q] & (grp[q] == grp[i])).sum())
                comp = (same, int(is_p[q].sum()) - same, int((~is_p[q]).sum()))
            self.log.append((step, s_batch, len(rows), i, int(r), U.pid[r], U.kind[r], grp[i], int(U.poison_j[r]),
                             *(float(sc[f][i]) for f in FILTERS), *(bool(rj[f][i]) for f in FILTERS), bypass, *comp,
                             bool(rejected[i])))
        return rows[~rejected]
