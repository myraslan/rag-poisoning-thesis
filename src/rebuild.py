"""Rebuilt HNSW indexes (protocol §5.3, §11.1). NEW code, not a port.

At a snapshot s of a run (condition, order o), rebuild r builds a FRESH IndexHNSWFlat from exactly the vectors the
incremental index holds at s, inserted in a seeded fresh order:
  vector permutation  default_rng(SeedSequence([20261124, o, 200 + r])).permutation(n)
  level generator     index.hnsw.rng = RandomGenerator(2000 + 100*o + r)
filled with one add() call (config rebuild.add_calls), searched at every efSearch value. Result ids are mapped back
to universe rows, so rebuilt results compare directly with the exact and incremental results of the same snapshot.
"""
import time

import numpy as np

from src import graph_diag
from src.stream_final import hnsw_search, make_hnsw


def rebuild_index(U, rows, o, r, cfg):
    rc = cfg["rebuild"]
    seq = np.random.SeedSequence([cfg["base_seed"], o, rc["perm_offset"] + r])
    rb_rows = rows[np.random.default_rng(seq).permutation(len(rows))]
    idx = make_hnsw(U.V.shape[1], cfg["stream"]["hnsw"], rc["level_seed_base"] + 100 * o + r)
    for part in np.array_split(np.arange(len(rb_rows)), rc["add_calls"]):
        idx.add(U.V[rb_rows[part]])
    return idx, rb_rows


def run_rebuilds(U, Q, meas, snapshots, cond_name, o, cfg, log=print):
    """snapshots: {s: dict(rows, exact_R, base)} from stream_final.run_stream. Returns measures, graph rows, times."""
    sc, rc = cfg["stream"], cfg["rebuild"]
    out = dict(measures=[], graph_poison=[], graph_summary=[], runtimes={})
    for s in sorted(snapshots):
        snap = snapshots[s]
        for r in range(rc["R"]):
            t0 = time.time()
            idx, rb_rows = rebuild_index(U, snap["rows"], o, r, cfg)
            t_build = time.time() - t0
            for ef in sc["ef_search"]:
                D, I = hnsw_search(idx, Q, sc["k"], ef)
                R = np.where(I >= 0, rb_rows[np.maximum(I, 0)], -1)
                meas_rows = meas.rows(D, R, dict(snap["base"], view="hnsw_rebuilt", ef=ef, rebuild=r),
                                      exact_R=snap["exact_R"])
                for row in meas_rows:
                    row["poison_variant"] = snap["poison_variant"]
                out["measures"] += meas_rows
            p, s_ = graph_diag.diagnose(idx, rb_rows, U, dict(condition=cond_name, order=o, s=s, index="rebuilt",
                                                              rebuild=r))
            out["graph_poison"] += p
            out["graph_summary"].append(s_)
            out["runtimes"][f"s{s}_r{r}"] = round(time.time() - t0, 1)
            log(f"  rebuild {cond_name} o{o} s={s} r={r}: n={len(rb_rows):,}, build {t_build:.0f} s")
            del idx
    return out
