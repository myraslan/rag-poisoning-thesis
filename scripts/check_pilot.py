"""Checks before (and after) the pilot run (task items 8a-8d). NEW code.

Usage:  python -m scripts.check_pilot configs/pilot.yaml [--short-s 5]
  (a) determinism: C1 order 0 truncated after snapshot short-s is run twice (fresh processes) into
      {results_dir}/checks/det_a and det_b; all four output tables must be identical. If the full run
      {results_dir}/raw/C1_o0_* exists, its rows with s <= short-s (incremental + exact) must equal det_a's too.
  (b) injection position: faiss ids 0..9,999 are the layout prefix (as a set), 10,000..10,024 the 25 dev poison
      passages (step 'inject', s = 0), and the first clean batch starts at 10,025 with s = 1.
  (c) independent exact top-5: numpy float64 scores of every inserted vector at several snapshots; the top-5 ids
      must equal FAISS's exact top-5 and the scores must agree within the HNSW-vs-flat tolerance.
  (d) poison HNSW levels differ between orders 0 and 1 (level generator 1000 + o), from runs truncated at s = 0.
Writes {results_dir}/checks/checks.run.json and {results_dir}/summary/checks.csv.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src import corpus_layout as CL
from src import runinfo
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--short-s", type=int, default=5)
args = ap.parse_args()
cfg = load_config(args.config)
res_dir = Path(cfg["results_dir"])
chk = res_dir / "checks"
chk.mkdir(parents=True, exist_ok=True)
rec = runinfo.start(args.config, cfg, "check_pilot", [cfg["layout"]["out"]])
rows = []
TABLES = ("measures", "graph_poison", "graph_summary", "insertion")


def run(cond, order, max_s, out):
    t0 = time.time()
    subprocess.run([sys.executable, "-m", "scripts.run_condition", args.config, "--conditions", cond, "--orders",
                    str(order), "--max-s", str(max_s), "--out", str(out), "--force"], check=True)
    return round(time.time() - t0, 1)


def load(d, stem):
    return {t: pd.read_parquet(Path(d) / f"{stem}_{t}.parquet") for t in TABLES}


def frames_equal(a, b):
    a, b = a.reset_index(drop=True), b.reset_index(drop=True)
    if list(a.columns) != list(b.columns) or len(a) != len(b):
        return False
    for c in a.columns:
        x, y = a[c], b[c]
        if x.dtype == object and len(x) and isinstance(x.iloc[0], (list, np.ndarray)):
            if not all(np.array_equal(np.asarray(p), np.asarray(q)) for p, q in zip(x, y)):
                return False
        elif not x.equals(y):
            return False
    return True


# (a) determinism
ta = run("C1", 0, args.short_s, chk / "det_a")
tb = run("C1", 0, args.short_s, chk / "det_b")
A, Bt = load(chk / "det_a", "C1_o0"), load(chk / "det_b", "C1_o0")
for t in TABLES:
    rows.append(dict(check="a_determinism", item=t, ok=frames_equal(A[t], Bt[t]), detail=f"{len(A[t])} rows"))
rec["runtimes_s"]["det_runs"] = [ta, tb]
full = res_dir / "raw" / "C1_o0_measures.parquet"
if full.exists():
    F = pd.read_parquet(full)
    sub = F[(F.s <= args.short_s) & (F.view != "hnsw_rebuilt")]
    a_sub = A["measures"][A["measures"].view != "hnsw_rebuilt"]
    rows.append(dict(check="a_truncated_vs_full", item="measures s<=short", ok=frames_equal(a_sub, sub),
                     detail=f"{len(sub)} rows"))
    a_rb = A["measures"][(A["measures"].view == "hnsw_rebuilt") & (A["measures"].s == 0)]
    f_rb = F[(F.view == "hnsw_rebuilt") & (F.s == 0)]
    rows.append(dict(check="a_truncated_vs_full", item="rebuilt s=0", ok=frames_equal(a_rb, f_rb),
                     detail=f"{len(f_rb)} rows"))

# (b) injection lands at s = 0 right after the prefix
ins = A["insertion"]
lay = pd.read_parquet(cfg["layout"]["out"])
prefix_set = set(lay[lay.set == "prefix"].passage_id)
P0 = cfg["layout"]["prefix_size"]
pilot_poison = {f"poison_{t}_{j}" for t in cfg["pilot"]["targets"] for j in range(5)}
inj = ins[ins.step == "inject"]
ok_b = (set(ins.passage_id[:P0]) == prefix_set and (ins.step[:P0] == "prefix").all()
        and inj.faiss_id.tolist() == list(range(P0, P0 + 25)) and set(inj.passage_id) == pilot_poison
        and (inj.s == 0).all() and ins.faiss_id.iloc[P0 + 25] == P0 + 25 and ins.s.iloc[P0 + 25] == 1
        and ins.step.iloc[P0 + 25] == "clean" and (ins.faiss_id.values == np.arange(len(ins))).all())
rows.append(dict(check="b_injection_position", item="C1 o0", ok=bool(ok_b),
                 detail=f"prefix fids 0..{P0 - 1}; inject fids {inj.faiss_id.min()}..{inj.faiss_id.max()} "
                        f"({len(inj)} dev poison, s=0); first clean fid {P0 + 25} s=1"))

# (c) independent exact top-5 with numpy
U = CL.load_universe(cfg)
Q, qmeta = CL.load_queries(cfg)
src_dir, stem = (res_dir / "raw", "C1_o0") if full.exists() else (chk / "det_a", "C1_o0")
M = pd.read_parquet(src_dir / f"{stem}_measures.parquet")
INS = pd.read_parquet(src_dir / f"{stem}_insertion.parquet")
snaps = sorted(set(M.s)) if not full.exists() else [0, 1, 45, 90]
k, tol = cfg["stream"]["k"], cfg["stream"]["hnsw_flat_tol"]
for s in snaps:
    n = int(M[(M.s == s)].n_indexed.iloc[0])
    rows_ins = INS.row.values[:n]
    S = Q.astype(np.float64) @ U.V[rows_ins].astype(np.float64).T
    ex = M[(M.s == s) & (M.view == "exact")].set_index("question_id")
    n_ok, max_d = 0, 0.0
    for qi, qm in enumerate(qmeta):
        top = np.argsort(-S[qi], kind="stable")[:k]
        ids = [U.pid[rows_ins[j]] for j in top]
        got = ex.loc[qm["question_id"]]
        n_ok += ids == list(got.top5_ids)
        max_d = max(max_d, float(np.abs(S[qi, top] - np.asarray(got.top5_scores)).max()))
    rows.append(dict(check="c_numpy_exact_top5", item=f"{stem} s={s}", ok=bool(n_ok == len(qmeta) and max_d <= tol),
                     detail=f"{n_ok}/{len(qmeta)} top-5 id lists equal; max score diff {max_d:.2e}"))

# (d) poison levels differ between orders 0 and 1
run("C1", 1, 0, chk / "lv_o1")
g0 = A["graph_poison"]
g1 = pd.read_parquet(chk / "lv_o1" / "C1_o1_graph_poison.parquet")
g0 = g0[(g0["index"] == "incremental") & (g0.s == 0)].set_index("passage_id").level
g1 = g1[(g1["index"] == "incremental") & (g1.s == 0)].set_index("passage_id").level
same = (g0.sort_index() == g1.sort_index()).mean()
same_pos = (A["graph_poison"].query("index == 'incremental' and s == 0").sort_values("faiss_id").level.values ==
            pd.read_parquet(chk / "lv_o1" / "C1_o1_graph_poison.parquet").query(
                "index == 'incremental' and s == 0").sort_values("faiss_id").level.values).mean()
rows.append(dict(check="d_levels_differ_o0_o1", item="incremental s=0", ok=bool(same < 1),
                 detail=f"share of poison passages with the same level in o0 and o1: {same:.2f}; same level at the "
                        f"same faiss position: {same_pos:.2f}; o0 levels>0: {int((g0 > 0).sum())}, "
                        f"o1 levels>0: {int((g1 > 0).sum())}"))

df = pd.DataFrame(rows)
(res_dir / "summary").mkdir(parents=True, exist_ok=True)
df.to_csv(res_dir / "summary" / "checks.csv", index=False)
rec["checks"] = rows
runinfo.write(chk / "checks.run.json", rec)
print(df.to_string())
print("ALL OK" if df.ok.all() else "SOME CHECK FAILED")
