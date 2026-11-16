"""Stage 1: target questions, poison passages and the benign sample.

Usage (from the repo root):  python -m scripts.sample_data configs/trial_n100000.yaml
Writes data/processed/selection_n{N}_seed{S}.json, benign_n{N}_seed{S}.jsonl and a .run.json log next to them.
"""
import argparse
import json
import time
from pathlib import Path

from src import data
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)["data"]
t0 = time.time()

targets = data.select_targets(cfg["targets"], cfg["n_targets"], cfg["poison_per_target"])
poison = data.build_poison(targets, cfg["poison_per_target"], cfg["poison_separator"])
gold = data.load_gold(cfg["qrels"], [t["id"] for t in targets])
gold_ids = {c for cs in gold.values() for c in cs}
data.check_questions(cfg["queries"], targets)

stream = data.corpus_stream(cfg["corpus"], cfg["corpus_read_batch"])
sample, gold_docs, n_seen = data.reservoir_sample(stream, cfg["n_benign"], gold_ids, cfg["sample_seed"])
assert len(gold_docs) == len(gold_ids), "some gold passages are missing from the corpus"

paths = data.processed_paths(cfg)
Path(cfg["processed_dir"]).mkdir(parents=True, exist_ok=True)
data.write_benign(paths["benign"], sample + gold_docs)
source = {"targets_file": cfg["targets"], "corpus": cfg["corpus"], "queries": cfg["queries"], "qrels": cfg["qrels"]}
data.write_selection(paths["selection"], source, targets, gold, poison)

run = {"config": args.config, "data": cfg, "corpus_passages_streamed": n_seen + len(gold_docs),
       "benign_random": len(sample), "benign_gold": len(gold_docs), "targets": len(targets), "poison": len(poison),
       "runtime_s": round(time.time() - t0, 1)}
with open(paths["benign"].with_suffix(".run.json"), "w", encoding="utf-8") as f:
    json.dump(run, f, indent=1)

print(f"corpus passages streamed: {n_seen + len(gold_docs):,}")
print(f"benign written: {len(sample):,} random + {len(gold_docs)} gold -> {paths['benign']}")
print(f"targets: {len(targets)}, poison passages: {len(poison)} -> {paths['selection']}")
print(f"runtime: {time.time() - t0:.1f} s")
