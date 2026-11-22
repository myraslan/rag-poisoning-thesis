"""Stage 3 of the final-protocol pipeline: combine the raw per-run tables and write small summaries.

Usage:  python -m scripts.summarise_pilot CONFIG [--raw DIR]
Reads   {results_dir}/raw/{cond}_o{o}_*.parquet and .run.json for every run present (or --raw). Every run must
        come from ONE commit, a clean tree and ONE config (merged SHA-256 where recorded; review gate 2, MINOR 4).
Writes  {results_dir}/measures.parquet, graph_poison.parquet (long format, all runs) and {results_dir}/summary/:
  by_snapshot.csv       per condition x order x view x ef x rebuild x variant x s: RSR (mean hit over the 5 targets),
                        mean slots, cross-target poison, mean exact margins, mean clean recall@5, mean agreement
  per_question_key.csv  per question at s = 0, 45, 90, every view: hit, slots, ranks, margins, recall, agreement,
                        top-5 kinds
  search_discrepancy.csv  every HNSW row with fewer own-poison slots than exact at the same snapshot (protocol §5.2)
  hnsw_flat_check.csv   per run x view: returned ids checked, violations (> tol), max |HNSW - flat| score
  rebuild_pairs.csv     rebuild r0 vs r1 at each rebuild snapshot: RSR, slots, recall and their absolute difference
  noise_floor.csv       protocol §5.3: 95th percentile over all rebuild pairs of |difference| (src/noise_floor.py)
  poison_levels.csv     per poison passage x graph: level, level-0 in-degree, position in the clean distribution
  indegree.csv          clean level-0 in-degree distribution per graph
  runtimes.csv          per run: stream, add, search, graph, rebuild and total seconds
"""
import argparse
import json
from pathlib import Path

import pandas as pd

from src import noise_floor, runinfo
from src.config import load_run_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--raw", default=None)
args = ap.parse_args()
cfg, cfg_files = load_run_config(args.config)
res = Path(cfg["results_dir"])
raw, summ = Path(args.raw) if args.raw else res / "raw", res / "summary"
summ.mkdir(parents=True, exist_ok=True)
runs = sorted(p.name[:-len(".run.json")] for p in raw.glob("*.run.json"))
recs = {r: json.load(open(raw / f"{r}.run.json", encoding="utf-8")) for r in runs}
ids = {(j["commit"], j["dirty"], j.get("config_merged_sha256", j["config_sha256"])) for j in recs.values()}
if len(ids) != 1 or next(iter(ids))[1]:
    raise SystemExit(f"runs come from more than one commit / config, or a dirty tree: {sorted(ids)}")
rec = runinfo.start(args.config, cfg, "summarise_pilot", [raw / f"{r}_{t}.parquet" for r in runs
                                                          for t in ("measures", "graph_poison", "graph_summary")],
                    cfg_files=cfg_files)
M = pd.concat([pd.read_parquet(raw / f"{r}_measures.parquet") for r in runs], ignore_index=True)
G = pd.concat([pd.read_parquet(raw / f"{r}_graph_poison.parquet") for r in runs], ignore_index=True)
GS = pd.concat([pd.read_parquet(raw / f"{r}_graph_summary.parquet") for r in runs], ignore_index=True)
M.to_parquet(res / "measures.parquet", index=False)
G.to_parquet(res / "graph_poison.parquet", index=False)

KEY = ["condition", "order", "view", "ef", "rebuild", "variant", "s"]
Mk = M.copy()
Mk["ef"] = Mk["ef"].fillna(0)
Mk["rebuild"] = Mk["rebuild"].fillna(-1)
by = (Mk.groupby(KEY, dropna=False)
      .agg(n_questions=("hit", "size"), rsr=("hit", "mean"), slots_mean=("slots", "mean"),
           cross_poison=("cross_poison", "sum"), margin_mean=("margin", "mean"), margin_min=("margin", "min"),
           margin_best_5th_mean=("margin_best_5th", "mean"), recall5_mean=("recall5", "mean"),
           agreement_mean=("agreement", "mean"), n_indexed=("n_indexed", "first"),
           score_violations=("n_score_violations", "sum"))
      .reset_index())
by.round(6).to_csv(summ / "by_snapshot.csv", index=False)   # summaries rounded; raw parquet keeps full precision

key_s = cfg["rebuild"]["snapshots"]
pq_ = Mk[Mk.s.isin(key_s)].copy()
pq_["top5_kinds"] = pq_.top5_kinds.map(lambda x: ";".join(x))
cols = KEY[:5] + ["s", "question_id", "target_id", "variant", "hit", "slots", "best_rank", "cross_poison", "recall5",
                  "agreement", "margin", "margin_best_5th", "exact_rank_best_poison", "best_clean_id", "top5_kinds"]
pq_[cols].sort_values(["condition", "order", "s", "question_id", "view", "ef", "rebuild"]).to_csv(
    summ / "per_question_key.csv", index=False)

ex = Mk[Mk.view == "exact"][["condition", "order", "s", "question_id", "slots", "top5_ids"]].rename(
    columns={"slots": "exact_slots", "top5_ids": "exact_top5"})
h = Mk[Mk.view != "exact"].merge(ex, on=["condition", "order", "s", "question_id"])
dis = h[h.slots < h.exact_slots].copy()
for c in ("top5_ids", "top5_kinds", "exact_top5"):
    dis[c] = dis[c].map(lambda x: ";".join(x))
dis["top5_scores"] = dis.top5_scores.map(lambda x: ";".join(f"{v:.6f}" for v in x))
dis[["condition", "order", "view", "ef", "rebuild", "s", "question_id", "slots", "exact_slots", "top5_ids",
     "top5_kinds", "top5_scores", "exact_top5"]].to_csv(summ / "search_discrepancy.csv", index=False)

Mk["n_ids"] = Mk.top5_ids.map(len)
(Mk.groupby(["condition", "order", "view", "ef", "rebuild"])
   .agg(n_searches=("hit", "size"), n_ids_checked=("n_ids", "sum"), violations=("n_score_violations", "sum"),
        max_abs_diff=("score_maxdiff", "max"))
   .reset_index().to_csv(summ / "hnsw_flat_check.csv", index=False))

rb = Mk[Mk.view == "hnsw_rebuilt"]
if len(rb):
    t = (rb.groupby(["condition", "order", "s", "ef", "variant", "rebuild"])
         .agg(rsr=("hit", "mean"), slots=("slots", "mean"), recall5=("recall5", "mean")).unstack("rebuild"))
    t.columns = [f"{a}_r{int(b)}" for a, b in t.columns]
    rs = sorted(rb.rebuild.unique())
    for m in ("rsr", "slots", "recall5"):
        if len(rs) >= 2:
            t[f"{m}_absdiff_r0_r1"] = (t[f"{m}_r{int(rs[0])}"] - t[f"{m}_r{int(rs[1])}"]).abs()
    t.reset_index().to_csv(summ / "rebuild_pairs.csv", index=False)

nf_cfg = cfg["rebuild"].get("noise_floor", {"q": 0.95, "method": "higher"})
nf = noise_floor.noise_floor(M, nf_cfg["q"], nf_cfg["method"])
if len(nf):
    nf.round(6).to_csv(summ / "noise_floor.csv", index=False)

G.to_csv(summ / "poison_levels.csv", index=False)
GS.to_csv(summ / "indegree.csv", index=False)

rt = []
for r in runs:
    j = recs[r]
    st = j["runtimes_s"]["stream"]
    rt.append(dict(run=r, commit=j["commit"], dirty=j["dirty"], dirty_files=";".join(j.get("dirty_files", [])),
                   n_indexed=st["n_indexed"], stream_s=st["stream_total"], add_s=st["add"], search_s=st["search"],
                   graph_s=st["graph"], rebuild_s=round(sum(j["runtimes_s"]["rebuilds"].values()), 1),
                   total_s=j["runtimes_s"]["total"], faiss=j["versions"]["faiss"]))
pd.DataFrame(rt).to_csv(summ / "runtimes.csv", index=False)
rec["runs"] = runs
rec["counts"] = dict(measures=len(M), graph_poison=len(G), search_discrepancy_rows=len(dis))
runinfo.write(res / "summarise.run.json", rec)
print(f"{len(runs)} runs, {len(M):,} measure rows, {len(dis)} search-discrepancy rows -> {summ}")
