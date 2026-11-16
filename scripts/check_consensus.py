"""Stage 4c, baseline 2: which target questions get poison in the top-k of each retriever, and of all of them?

Usage (from the repo root):  python -m scripts.check_consensus configs/trial_n100000.yaml
Writes {results_dir}/summary/consensus_topk.csv (raw top-k ids + scores) and {results_dir}/summary/consensus.csv.
"""
import argparse
from pathlib import Path

import pandas as pd

from src import consensus, data, embedding
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)
dcfg, ecfg, ccfg = cfg["data"], cfg["embedding"], cfg["consensus"]
n, s = dcfg["n_benign"], dcfg["sample_seed"]
sel = data.read_selection(data.processed_paths(dcfg)["selection"])
qids = [t["id"] for t in sel["targets"]]
out = Path(cfg["results_dir"]) / "summary"
out.mkdir(parents=True, exist_ok=True)

rows = []
for r in ccfg["retrievers"]:
    B, benign_ids = embedding.load(ecfg["emb_dir"], r, "benign", n, s)
    P, poison_ids = embedding.load(ecfg["emb_dir"], r, "poison", n, s)
    Q, query_ids = embedding.load(ecfg["emb_dir"], r, "queries", n, s)
    assert query_ids == qids and poison_ids == [p["id"] for p in sel["poison"]], "embedding ids do not match the selection"
    rows += consensus.final_topk(B, P, Q, ccfg["k"], benign_ids, poison_ids,
                                 [p["target_id"] for p in sel["poison"]], qids, r)
topk = pd.DataFrame(rows)
topk.to_csv(out / "consensus_topk.csv", index=False)

df = consensus.consensus_table(topk, qids, ccfg["retrievers"])
df.astype({c: int for c in ccfg["retrievers"] + ["both"]}).to_csv(out / "consensus.csv", index=False)
print(df.to_string(index=False))
print(f"questions with poison in top-{ccfg['k']}: "
      + ", ".join(f"{c} {df[c].sum()}/{len(df)}" for c in ccfg["retrievers"] + ["both"]))
