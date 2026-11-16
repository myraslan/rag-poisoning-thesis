"""Stage 3: stream benign batches into the HNSW and the exact index, inject the poison early or late, and after
every batch record whether poison reaches the top-k of each target question.

Usage (from the repo root):  python -m scripts.stream configs/trial_n100000.yaml
Writes {results_dir}/results.csv, {results_dir}/insertion/seed{S}_{injection}.csv.gz and {results_dir}/stream.run.json.
"""
import argparse
import json
import time
from pathlib import Path

import faiss
import numpy as np
import pandas as pd

from src import data, embedding, indexing, metrics, streaming
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)
dcfg, ecfg, scfg = cfg["data"], cfg["embedding"], cfg["stream"]
n, s = dcfg["n_benign"], dcfg["sample_seed"]
indexing.set_threads(scfg["faiss_threads"])

B, benign_ids = embedding.load(ecfg["emb_dir"], scfg["model"], "benign", n, s)    # benign passages
P, poison_ids = embedding.load(ecfg["emb_dir"], scfg["model"], "poison", n, s)    # 50 poison passages
Q, query_ids = embedding.load(ecfg["emb_dir"], scfg["model"], "queries", n, s)    # 10 target questions
sel = data.read_selection(data.processed_paths(dcfg)["selection"])
qids = [t["id"] for t in sel["targets"]]
assert query_ids == qids and poison_ids == [p["id"] for p in sel["poison"]], "embedding ids do not match the selection"
poison_target = np.array([qids.index(p["target_id"]) for p in sel["poison"]])     # which question each poison targets

out = Path(cfg["results_dir"])
(out / "insertion").mkdir(parents=True, exist_ok=True)
runs = []


def save_insertion(seed, injection_name, log, runtime_s):
    # NEW: log the insertion order (faiss id -> passage id, batch) of every run, plus its seed and runtime.
    t = pd.DataFrame(streaming.insertion_table(log, benign_ids, poison_ids),
                     columns=["faiss_id", "batch", "passage_id", "kind"])
    t.to_csv(out / "insertion" / f"seed{seed}_{injection_name}.csv.gz", index=False)
    runs.append(dict(seed=seed, injection=injection_name, runtime_s=runtime_s, n_inserted=len(t)))


t_all = time.time()
rows, cross_hits = streaming.run_all(B, P, Q, poison_target, qids, scfg, on_run_done=save_insertion)
df = metrics.results_frame(rows)
df.to_csv(out / "results.csv", index=False)
with open(out / "stream.run.json", "w", encoding="utf-8") as f:
    json.dump({"config": args.config, "stream": scfg, "faiss": faiss.__version__, "numpy": np.__version__,
               "runs": runs, "cross_hits": cross_hits, "rows": len(df), "runtime_s": round(time.time() - t_all, 1)},
              f, indent=1)
print(f"{len(df):,} rows -> {out / 'results.csv'}; total {time.time() - t_all:.1f} s")
print(f"top-k slots taken by poison aimed at a DIFFERENT question: {cross_hits}")
