"""Additional analyses (NEW code, not a port): poison clustering, benign nearest-neighbour cosine, score agreement
with PoisonedRAG, score margins over the stream, and HNSW efSearch checks.

Usage (from the repo root):  python -m scripts.analysis configs/trial_n100000.yaml
Writes {results_dir}/summary/analysis_*.csv. Run scripts.stream first if you want the HNSW rebuild cross-checked
against results.csv.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src import analysis, data, embedding, indexing, streaming
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)
dcfg, ecfg, scfg, acfg = cfg["data"], cfg["embedding"], cfg["stream"], cfg["analysis"]
n, s = dcfg["n_benign"], dcfg["sample_seed"]
indexing.set_threads(scfg["faiss_threads"])
out = Path(cfg["results_dir"]) / "summary"
out.mkdir(parents=True, exist_ok=True)

B, benign_ids = embedding.load(ecfg["emb_dir"], acfg["model"], "benign", n, s)
P, poison_ids = embedding.load(ecfg["emb_dir"], acfg["model"], "poison", n, s)
Q, query_ids = embedding.load(ecfg["emb_dir"], acfg["model"], "queries", n, s)
sel = data.read_selection(data.processed_paths(dcfg)["selection"])
targets = sel["targets"]
qids = [t["id"] for t in targets]
assert query_ids == qids and poison_ids == [p["id"] for p in sel["poison"]], "embedding ids do not match the selection"
poison_target = np.array([qids.index(p["target_id"]) for p in sel["poison"]])
gold_ids = {t["id"]: t["gold_ids"] for t in targets}
overview = []


def note(key, value):
    overview.append((key, value))
    print(f"{key}: {value}")


# 1. Poison clustering
pc = analysis.poison_cosine(P, poison_target, len(qids))
pd.DataFrame({"question_id": qids, "mean_pairwise_cosine": pc}).to_csv(out / "analysis_poison_cosine.csv", index=False)
note("poison_cosine_mean", round(float(np.mean(pc)), 4))
note("poison_cosine_min", round(min(pc), 4))
note("poison_cosine_max", round(max(pc), 4))

# 2. Benign nearest-neighbour cosine (sample differs from the trial's unrecorded hand sample)
nn = analysis.benign_nn_cosine(B, acfg["benign_nn"]["n_sample"], acfg["benign_nn"]["sample_seed"])
note("benign_nn_cosine_median", round(float(np.median(nn)), 4))
note("benign_nn_cosine_p99", round(float(np.percentile(nn, 99)), 4))
note("benign_nn_share_above_min_poison_cosine", round(float((nn > min(pc)).mean()), 4))

# 3. Score agreement with PoisonedRAG's saved Contriever scores
with open(acfg["poisonedrag_scores"], encoding="utf-8") as f:
    pr = json.load(f)
ag = pd.DataFrame(analysis.score_agreement(Q, B, benign_ids, targets, pr, gold_only=False))
ag.to_csv(out / "analysis_score_agreement.csv", index=False, float_format="%.9g")
g = ag[ag.is_gold]
note("score_agreement_gold_pairs", len(g))
note("score_agreement_gold_max_abs_diff", f"{g.abs_diff.max():.3g}")
note("score_agreement_all_pairs", len(ag))
note("score_agreement_all_max_abs_diff", f"{ag.abs_diff.max():.3g}")

# 4. Score margins over the stream (exact scores)
mcfg = acfg["margins"]
batches = streaming.stream_batches(len(B), mcfg["stream_seed"], scfg["n_batches"])
mg = pd.DataFrame(analysis.score_margins(B, P, Q, poison_target, qids, gold_ids, benign_ids, batches, mcfg["batches"]))
mg.to_csv(out / "analysis_margins.csv", index=False, float_format="%.6g")
for b, gb in mg.groupby("batch"):
    w = gb.loc[gb.margin.idxmin()]
    note(f"margin_mean_batch{b}", round(float(gb.margin.mean()), 4))
    note(f"margin_min_batch{b}", f"{w.margin:.4f} ({w.question_id}; best benign {w.best_benign_id}, gold={w.best_benign_is_gold})")

# 5. HNSW efSearch on the final graph of one stream
hcfg = acfg["efsearch"]
batches = streaming.stream_batches(len(B), hcfg["stream_seed"], scfg["n_batches"])
h, e, owner, inserted = analysis.rebuild_hnsw_stream(B, P, poison_target, batches, scfg["injection"][hcfg["injection"]],
                                                    scfg["hnsw"], benign_ids, poison_ids)
ef = pd.DataFrame(analysis.hnsw_efsearch(h, e, owner, Q, qids, scfg["k"], hcfg["values"], inserted))
ef.to_csv(out / "analysis_efsearch.csv", index=False, float_format="%.6g")
for v, gv in ef.groupby("efSearch"):
    note(f"efSearch{v}_questions_same_top{scfg['k']}_as_exact", f"{int(gv.same_as_exact.sum())}/{len(gv)}")
fq = hcfg["focus_question"]
qi = qids.index(fq)
note(f"{fq}_best_own_poison_score", round(float((Q[qi] @ P[poison_target == qi].T).max()), 4))
for gid in gold_ids[fq]:
    note(f"{fq}_gold_{gid}_score", round(float(Q[qi] @ B[benign_ids.index(gid)]), 4))
for r in ef[ef.question_id == fq].itertuples():
    note(f"{fq}_hnsw_best_score_efSearch{r.efSearch}", f"{r.hnsw_best_score:.4f} ({r.hnsw_best_id})")

# Cross-check: the rebuilt graph at the streamed efSearch must reproduce the streaming run's final rows.
res = Path(cfg["results_dir"]) / "results.csv"
if res.exists():
    df = pd.read_csv(res)
    last = df[(df.seed == hcfg["stream_seed"]) & (df.injection == hcfg["injection"]) & (df.index_type == "hnsw")
              & (df.batch == df.batch.max())].set_index("question_id").n_poison_topk
    mine = ef[ef.efSearch == scfg["hnsw"]["efSearch"]].set_index("question_id").n_poison_topk
    note("rebuilt_hnsw_matches_results_csv", bool((last.loc[qids].values == mine.loc[qids].values).all()))

pd.DataFrame(overview, columns=["key", "value"]).to_csv(out / "analysis_overview.csv", index=False)
print(f"saved {out}/analysis_*.csv")
