"""Stage 2 of the final-protocol pipeline: streams (+ rebuilds + graph diagnostics) per condition x order.

Usage:  python -m scripts.run_condition configs/pilot.yaml [--conditions C1 C3] [--orders 0 1]
                                                           [--max-s 5 --out DIR] [--force]
Default conditions/orders: the config's `run` section. A (condition, order) whose outputs exist is skipped
(resumable) unless --force. --max-s truncates every stream after snapshot max-s (used by the determinism check).
Writes, per condition x order, into {results_dir}/raw/ (or --out):
  {cond}_o{o}_measures.parquet       one row per question x snapshot x view (exact / hnsw_inc / hnsw_rebuilt) x ef
  {cond}_o{o}_graph_poison.parquet   per poison passage: level, level-0 in-degree vs clean (incremental + rebuilt)
  {cond}_o{o}_graph_summary.parquet  clean in-degree distribution per graph
  {cond}_o{o}_insertion.parquet      faiss id -> universe row, passage id, kind, step, snapshot
  {cond}_o{o}.run.json
"""
import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src import corpus_layout as CL
from src import embedding, indexing, rebuild, runinfo, stream_final
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--conditions", nargs="*")
ap.add_argument("--orders", nargs="*", type=int)
ap.add_argument("--max-s", type=int, default=None)
ap.add_argument("--out", default=None)
ap.add_argument("--force", action="store_true")
args = ap.parse_args()
cfg = load_config(args.config)
conds = args.conditions or cfg["run"]["conditions"]
orders = args.orders if args.orders is not None else cfg["run"]["orders"]
out = Path(args.out or Path(cfg["results_dir"]) / "raw")
out.mkdir(parents=True, exist_ok=True)
indexing.set_threads(cfg["stream"]["faiss_threads"])

ecfg, inp = cfg["embedding"], cfg["inputs"]
with_topic = any(cfg["conditions"][c]["stream"] == "topic" for c in conds)
inputs = [cfg["layout"]["out"]]
for key in ("pool_emb", "queries_emb", "poison_emb"):
    e = inp[key]
    p = embedding.emb_paths(ecfg["emb_dir"], ecfg["model_name"], e["part"], e["n"], e["seed"])
    inputs += [p["npy"], p["ids"]]
for name in ["gold_extra", "paraphrases"] + (["topic"] if with_topic else []):
    p = CL.cache_paths(ecfg["emb_dir"], ecfg["model_name"], ecfg["caches"][name])
    inputs += [p["npy"], p["ids"]]
inputs += [inp["selection"], inp["gold_core"], inp["targets_dev"], inp["paraphrases_dev"]]
if with_topic:
    inputs.append(cfg["topic"]["out"])

t0 = time.time()
U = CL.load_universe(cfg, with_topic=with_topic)
Q, qmeta = CL.load_queries(cfg)
t_load = round(time.time() - t0, 1)
print(f"universe {U.info} loaded in {t_load} s; questions: {[q['question_id'] for q in qmeta]}", flush=True)
GRAPH_POISON_COLS = ["condition", "order", "s", "index", "rebuild", "faiss_id", "passage_id", "target_id", "level",
                     "indeg0", "clean_frac_below", "clean_frac_le"]
INT_COLS = ["ef", "rebuild", "best_rank", "exact_rank_best_poison", "n_own_inserted", "wide_tie_reorder"]

for c in conds:
    cond = cfg["conditions"][c]
    for o in orders:
        stem = out / f"{c}_o{o}"
        if Path(f"{stem}.run.json").exists() and not args.force:
            print(f"{c} o{o}: outputs exist, skipped", flush=True)
            continue
        print(f"{c} o{o}: {cond}", flush=True)
        sc = cfg["stream"]
        rec = runinfo.start(args.config, cfg, "run_condition", inputs, extra={"condition": c, "order": o,
                                                                              "max_s": args.max_s})
        rec["seeds"] = {"order_children": f"SeedSequence([{cfg['base_seed']}, {o}]).spawn({sc['n_children']})",
                        "hnsw_level_incremental": sc["level_seed_incremental"] + o,
                        "rebuild_perm": [[cfg["base_seed"], o, cfg["rebuild"]["perm_offset"] + r]
                                         for r in range(cfg["rebuild"]["R"])],
                        "rebuild_level": [cfg["rebuild"]["level_seed_base"] + 100 * o + r
                                          for r in range(cfg["rebuild"]["R"])]}
        rec["runtimes_s"]["load_universe"] = t_load
        t_c = time.time()
        res = stream_final.run_stream(U, Q, qmeta, c, cond, o, cfg, max_s=args.max_s,
                                      log=lambda m: print(m, flush=True))
        rec["runtimes_s"]["stream"] = res["runtimes"]
        meas = stream_final.Measurer(U, Q, qmeta, sc["k"], sc["hnsw_flat_tol"])
        rb = rebuild.run_rebuilds(U, Q, meas, res["snapshots"], c, o, cfg, log=lambda m: print(m, flush=True))
        rec["runtimes_s"]["rebuilds"] = rb["runtimes"]
        m = pd.DataFrame(res["measures"] + rb["measures"])
        m = m.astype({col: "Int64" for col in INT_COLS if col in m})
        m.to_parquet(f"{stem}_measures.parquet", index=False)
        gp = pd.DataFrame(res["graph_poison"] + rb["graph_poison"], columns=GRAPH_POISON_COLS)  # empty without poison
        gp.astype({"rebuild": "Int64"}).to_parquet(f"{stem}_graph_poison.parquet", index=False)
        pd.DataFrame(res["graph_summary"] + rb["graph_summary"]).astype({"rebuild": "Int64"}).to_parquet(
            f"{stem}_graph_summary.parquet", index=False)
        ins = pd.DataFrame(res["insertion"], columns=["faiss_id", "row", "passage_id", "kind", "step", "s"])
        ins.astype({"s": "Int64"}).to_parquet(f"{stem}_insertion.parquet", index=False)
        rec["runtimes_s"]["total"] = round(time.time() - t_c, 1)
        rec["counts"] = dict(measures=len(m), n_indexed=res["runtimes"]["n_indexed"],
                             hnsw_flat_violations=int(m.n_score_violations.sum()),
                             hnsw_flat_maxdiff=float(m.score_maxdiff.max()),
                             wide_tie_reorders=int(m.wide_tie_reorder.fillna(0).sum()))
        rec["outputs"] = {f"{stem}_{s}.parquet": runinfo.sha256_file(f"{stem}_{s}.parquet")
                          for s in ("measures", "graph_poison", "graph_summary", "insertion")}
        runinfo.write(f"{stem}.run.json", rec)
        print(f"{c} o{o}: done in {rec['runtimes_s']['total']} s; {rec['counts']}", flush=True)
