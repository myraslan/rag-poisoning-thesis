"""Checks of the RQ1-RQ2 analysis code (src/rq_analysis.py, scripts/analyse_rq12.py). NEW code. Dev data only.

Usage:  python -m scripts.check_rq12          (run scripts.analyse_rq12 configs/analysis_rq12_dev.yaml first)

A. Synthetic data with known answers: bootstrap (degenerate case, reproducibility, normal-theory sanity),
   Clopper-Pearson bound (0/50 -> 5.8%), §8.3 labels, per-unit averaging over snapshots / rebuilds / orders /
   variants, refusal of incomplete / duplicated / NA data, pooled noise floor.
B. Dev outputs (results/dev_paths): primary values recomputed straight from the raw parquet; per-order noise floor
   equal to the job's own noise_floor table; trajectory and discrepancy cells recomputed; comparison table
   consistent; hash check refuses a changed file.
C. Guard: the final config is refused without the flag, and with the flag while the analysis freeze is unsigned
   (both before any final file is opened).
"""
import subprocess
import sys
from itertools import combinations

import numpy as np
import pandas as pd

from src import rq_analysis as RQ
from src.config import load_run_config

results = []


def check(name, ok, detail=None):
    results.append(bool(ok))
    print(f"{'OK ' if ok else 'BAD'}  {name}{'' if detail is None else '  ' + str(detail)}", flush=True)


def raises(fn, exc=Exception):
    try:
        fn()
    except exc:
        return True
    return False


cfg, _ = load_run_config("configs/analysis_rq12_dev.yaml")
B = cfg["bootstrap"]

# ---------------------------------------------------------------- A. synthetic
lo, hi = RQ.bootstrap(np.zeros(50), B["n"], B["seed"], B["ci"], B["quantile_method"])
s = RQ.paired_summary(np.zeros(50), B, 0.10, True, 0.95)
check("A1 degenerate bootstrap: CI [0, 0], 'no change', 0 changed", (lo, hi) == (0.0, 0.0)
      and s["decision"] == "no change" and s["n_changed"] == 0 and s["degenerate"], s)
check("A2 Clopper-Pearson one-sided 95% upper bound 0/50 = 1 - 0.05^(1/50) = 5.8%",
      abs(RQ.clopper_pearson_upper(0, 50, 0.95) - (1 - 0.05 ** (1 / 50))) < 1e-12
      and round(RQ.clopper_pearson_upper(0, 50, 0.95), 3) == 0.058, RQ.clopper_pearson_upper(0, 50, 0.95))
check("A3 Clopper-Pearson 50/50 = 1, 5/50 between 0.1 and 0.25",
      RQ.clopper_pearson_upper(50, 50, 0.95) == 1.0 and 0.1 < RQ.clopper_pearson_upper(5, 50, 0.95) < 0.25)
d = np.random.default_rng(1).normal(0.3, 1.0, 50)
c1 = RQ.bootstrap(d, B["n"], B["seed"], B["ci"], B["quantile_method"])
c2 = RQ.bootstrap(d, B["n"], B["seed"], B["ci"], B["quantile_method"])
half = 1.96 * d.std(ddof=1) / np.sqrt(50)
check("A4 bootstrap reproducible and close to mean +- 1.96 sd/sqrt(n) (within 15%)", c1 == c2
      and abs((c1[1] - c1[0]) / 2 - half) / half < 0.15 and c1[0] < d.mean() < c1[1], (c1, d.mean(), half))
rng = np.random.default_rng(B["seed"])
idx = rng.integers(0, 50, size=(B["n"], 50))
manual = np.quantile([d[i].mean() for i in idx], [0.025, 0.975])
check("A5 bootstrap = explicit loop over the same resamples", np.allclose(manual, c1, rtol=0, atol=1e-12))
cases = [((0.0, 0.0), True, "no change"), ((-0.1, 0.1), True, "no change"), ((-0.1, 0.12), True, "inconclusive"),
         ((0.02, 0.3), True, "change"), ((0.02, 0.08), True, "change (within margin)"),
         ((-0.3, -0.02), True, "change"), ((-0.05, 0.2), False, "inconclusive (no margin)"),
         ((0.01, 0.05), False, "change")]
check("A6 §8.3 labels", all(RQ.decide(lo, hi, 0.10, r) == lab for (lo, hi), r, lab in cases),
      [RQ.decide(lo, hi, 0.10, r) for (lo, hi), r, _ in cases])

# per-unit averaging on a synthetic table with a known closed form
orders, R, S, units = [0, 1, 2], 3, range(0, 5), [f"u{i}" for i in range(4)]
rows = []
for o in orders:
    for view, rebs in (("exact", [RQ.NO_REBUILD]), ("hnsw_rebuilt", range(R))):
        for r in rebs:
            for s_ in S:
                for ui, u in enumerate(units):
                    for role in ("target", "paraphrase"):
                        val = 0.1 * o + 0.01 * s_ + ui + (0.5 if role == "paraphrase" else 0) + 0.001 * max(r, 0)
                        rows.append(dict(condition="X", order=o, view=view, ef=RQ.NO_EF if view == "exact" else 128,
                                         rebuild=r, s=s_, unit=u, role=role, hit=val))
T = pd.DataFrame(rows)
v = RQ.unit_values(T, "X", "exact", None, (1, 4), "both", "hit", orders, 4)
expect = np.array([0.1 * 1 + 0.01 * 2.5 + ui + 0.25 for ui in range(4)])
check("A7 unit value = mean over s, orders, variants (closed form)", np.allclose(v.to_numpy(), expect), v.to_numpy())
v = RQ.unit_values(T, "X", "hnsw_rebuilt", 128, 3, "paraphrase", "hit", orders, 4, R=3)
expect = np.array([0.1 + 0.03 + ui + 0.5 + 0.001 for ui in range(4)])
check("A8 rebuilt view: mean over rebuilds as well", np.allclose(v.to_numpy(), expect), v.to_numpy())
check("A9 refuses a missing row", raises(lambda: RQ.unit_values(T.iloc[1:], "X", "exact", None, (0, 4), "original",
                                                                  "hit", orders, 4), ValueError))
T2 = T.copy()
T2.loc[0, "hit"] = np.nan
check("A10 refuses an NA value", raises(lambda: RQ.unit_values(T2, "X", "exact", None, (0, 4), "original", "hit",
                                                                 orders, 4), ValueError))
T3 = pd.concat([T, T.iloc[[0]]]).drop(index=1)       # row 0 twice, row 1 (same cell, paraphrase) gone: same count
check("A11 refuses a duplicated row at the right count", len(RQ.select(T3, "X", "exact", None, (0, 4), "both")[0])
      == len(RQ.select(T, "X", "exact", None, (0, 4), "both")[0]) and raises(lambda: RQ.unit_values(
          T3, "X", "exact", None, (0, 4), "both", "hit", orders, 4), ValueError))
nf = RQ.pooled_noise_floor(T, "X", 3, 128, "both", "hit", orders, 0.95, "higher")
per_reb = [0.001 * r for r in range(R)]              # everything else is identical across rebuilds
diffs = [abs(a - b) for o in orders for a, b in combinations(per_reb, 2)]
check("A12 pooled noise floor = 95th percentile (higher) of pooled within-order pair differences",
      np.isclose(nf["noise_floor"], np.quantile(diffs, 0.95, method="higher")) and nf["noise_pairs"] == 9, nf)

# ---------------------------------------------------------------- B. dev outputs
raw = {c: pd.read_parquet(f"results/dev_paths/raw/{c}_o0_measures.parquet") for c in cfg["conditions"]}
C = pd.read_csv("results/dev_paths/summary/rq12_comparisons.csv")
Tr = pd.read_csv("results/dev_paths/summary/rq12_trajectories.csv")
Dc = pd.read_csv("results/dev_paths/summary/rq12_discrepancies.csv")
r1 = raw["C1"]
e = r1[(r1.view == "exact") & (r1.role == "paraphrase")]
rq1 = e[e.s == 90].hit.astype(float).mean() - e[e.s == 0].hit.astype(float).mean()
p = C.set_index("id")
check("B1 RQ1 primary = raw paraphrase exact hit s90 - s0", np.isclose(p.loc["RQ1.primary", "estimate"], rq1), rq1)
h = r1[(r1.view == "hnsw_inc") & (r1.ef == 128) & (r1.s == 90) & r1.role.isin(["target", "paraphrase"])]
x = r1[(r1.view == "exact") & (r1.s == 90) & r1.role.isin(["target", "paraphrase"])]
rq2 = (h.groupby("target_id").hit.apply(lambda z: z.astype(float).mean())
       - x.groupby("target_id").hit.apply(lambda z: z.astype(float).mean())).mean()
check("B2 RQ2 primary = raw (inc ef128 - exact) hit at s90, both variants", np.isclose(p.loc["RQ2.primary",
                                                                                            "estimate"], rq2), rq2)
M, _ = RQ.load_measures("results/dev_paths", "raw", cfg["conditions"], [0])
bad = []
for c in ("C1", "C3"):
    NF = pd.read_parquet(f"results/dev_paths/raw/{c}_o0_noise_floor.parquet")
    for r in NF.itertuples():
        g = "nontarget" if r.group == "nontarget" else r.variant
        outs = [("recall5", "recall5_floor")] + ([] if g == "nontarget" else
                                                 [("hit", "hit_floor"), ("exposure", "exposure_slots_floor")])
        for oc, col in outs:
            mine = RQ.pooled_noise_floor(M[M.condition == c], c, r.s, r.ef, g, oc, [0], 0.95, "higher")
            if not np.isclose(mine["noise_floor"], getattr(r, col), equal_nan=True):
                bad.append((c, r.s, r.ef, g, oc, mine["noise_floor"], getattr(r, col)))
check("B3 pooled noise floor on one order = the job's own noise_floor table (C1, C3)", not bad, bad[:3])
tr = Tr[(Tr.condition == "C1") & (Tr.view == "exact") & (Tr.group == "paraphrase") & (Tr.s == 37)]
raw37 = e[e.s == 37].hit.astype(float).mean()
rb = r1[(r1.view == "hnsw_rebuilt") & (r1.ef == 128) & (r1.s == 90) & r1.role.isin(["target", "paraphrase"])]
tr2 = Tr[(Tr.condition == "C1") & (Tr.view == "hnsw_rebuilt") & (Tr.ef == 128) & (Tr.group == "both") & (Tr.s == 90)]
check("B4 trajectory cells = raw means (exact s37 paraphrase; rebuilt ef128 s90 both)",
      np.isclose(tr.hit.iloc[0], raw37) and np.isclose(tr2.hit.iloc[0], rb.hit.astype(float).mean()),
      (tr.hit.iloc[0], raw37, tr2.hit.iloc[0]))
hi32 = r1[(r1.view == "hnsw_inc") & (r1.ef == 32) & (r1.role == "target")].set_index(["s", "question_id"]).hit
ex = r1[(r1.view == "exact") & (r1.role == "target")].set_index(["s", "question_id"]).hit
miss = int(((ex == 1) & (hi32.reindex(ex.index) == 0)).sum())
dc = Dc[(Dc.condition == "C1") & (Dc.view == "hnsw_inc") & (Dc.ef == 32) & (Dc.group == "original")]
check("B5 discrepancy count recomputed (C1, inc ef32, originals)", int(dc.hit_missed.iloc[0]) == miss,
      (int(dc.hit_missed.iloc[0]), miss))
check("B6 comparison table: ids unique, estimate = mean_a - mean_b, units as configured",
      C.id.is_unique and np.allclose(C.estimate, C.mean_a - C.mean_b, atol=1e-9)
      and set(C.n_units) == {5} and {"RQ1.primary", "RQ2.primary"} <= set(C.id), len(C))
ie = C[C.id.str.contains("rebuilt")]
check("B7 index-effect rows carry a noise floor and the §5.3 flag", ie.noise_floor.notna().all()
      and ie.index_effect.notna().all() and len(ie) == 2 * 3 * (3 + 2), len(ie))
orig = RQ.runinfo.sha256_file
RQ.runinfo.sha256_file = lambda path: "0" * 64
try:
    check("B8 a measures file whose SHA-256 differs from run.json is refused", raises(
        lambda: RQ.load_measures("results/dev_paths", "raw", ["C1"], [0]), RuntimeError))
finally:
    RQ.runinfo.sha256_file = orig

# ---------------------------------------------------------------- C. guard (no final file is opened)
check("C1 guard refuses while the analysis freeze is unsigned", raises(RQ.require_analysis_freeze, RuntimeError))
py = sys.executable
r = subprocess.run([py, "-m", "scripts.analyse_rq12", "configs/analysis_rq12_final.yaml"], capture_output=True,
                   text=True)
check("C2 final config refused without --confirm-analysis-freeze", r.returncode != 0
      and "confirm-analysis-freeze" in r.stderr, r.stderr.strip().splitlines()[-1:])
r = subprocess.run([py, "-m", "scripts.analyse_rq12", "configs/analysis_rq12_final.yaml",
                    "--confirm-analysis-freeze"], capture_output=True, text=True)
check("C3 final config refused with the flag while unsigned", r.returncode != 0 and "not signed" in r.stderr,
      r.stderr.strip().splitlines()[-1:])

print(f"{sum(results)}/{len(results)} checks OK")
sys.exit(0 if all(results) else 1)
