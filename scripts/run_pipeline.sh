#!/usr/bin/env bash
# Run the whole trial pipeline for one experiment config, in the trial's stage order (replaces the trial's run_all.sh).
# Usage (from the repo root, Git Bash on Windows):  bash scripts/run_pipeline.sh configs/trial_n100000.yaml
# Every stage is skipped or cheap if its inputs are already there: fetch checks hashes, embed uses its cache.
# Not for the repro4a_* configs: their emb_dir holds copies of the trial's embeddings, which the embed stage would
# recompute and overwrite (see docs/reproduction.md, "How to rerun").
case "$CFG" in *repro4a*) echo "refusing: repro4a configs must not run the embed stage (see docs/reproduction.md)" >&2; exit 1;; esac
set -euo pipefail
CFG=${1:?usage: bash scripts/run_pipeline.sh configs/<experiment>.yaml}
PY=${PY:-.venv/Scripts/python.exe}       # on Linux/macOS: PY=.venv/bin/python bash scripts/run_pipeline.sh ...

"$PY" -m scripts.fetch_data configs/data_sources.yaml          # raw files, pinned + SHA-256
"$PY" -m scripts.sample_data "$CFG"                            # Stage 1: selection + benign sample
"$PY" -m scripts.embed "$CFG" --model contriever               # Stage 2: Contriever embeddings (cached)
"$PY" -m scripts.stream "$CFG"                                 # Stage 3: results.csv + insertion logs
"$PY" -m scripts.plot_rsr "$CFG"                               # Stage 4a: rsr_over_time.png, summary/rsr_summary.csv
"$PY" -m scripts.check_mahalanobis "$CFG"                      # Stage 4b: summary/outlier_check.csv, outlier_hist.png
"$PY" -m scripts.embed "$CFG" --model bge                      # BGE-small embeddings (cached)
"$PY" -m scripts.check_consensus "$CFG"                        # Stage 4c: summary/consensus*.csv
"$PY" -m scripts.analysis "$CFG"                               # NEW: summary/analysis_*.csv
