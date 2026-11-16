"""Stage 4b, baseline 1: Mahalanobis outlier check at the injection batch, for every seed and injection time.

Usage (from the repo root):  python -m scripts.check_mahalanobis configs/trial_n100000.yaml
Writes {results_dir}/summary/outlier_check.csv and {results_dir}/outlier_hist.png.
"""
import argparse
from pathlib import Path

import pandas as pd

from src import embedding, mahalanobis, streaming
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)
dcfg, ecfg, scfg, mcfg = cfg["data"], cfg["embedding"], cfg["stream"], cfg["mahalanobis"]
n, s = dcfg["n_benign"], dcfg["sample_seed"]
out = Path(cfg["results_dir"])
(out / "summary").mkdir(parents=True, exist_ok=True)

B, _ = embedding.load(ecfg["emb_dir"], mcfg["model"], "benign", n, s)
P, _ = embedding.load(ecfg["emb_dir"], mcfg["model"], "poison", n, s)
rows, dists = [], {}
for seed in scfg["seeds"]:
    batches = streaming.stream_batches(len(B), seed, scfg["n_batches"])   # same stream as scripts/stream.py
    for injection, b in scfg["injection"].items():
        row, d = mahalanobis.check_batch(B, P, batches, b, mcfg["percentile"])
        rows.append(dict(seed=seed, injection=injection, batch=b, **row))
        dists[(seed, injection)] = d

df = pd.DataFrame(rows)
df.to_csv(out / "summary" / "outlier_check.csv", index=False, float_format="%.3f")
print(df.to_string(index=False, float_format=lambda x: f"{x:.2f}"))

mahalanobis.plot_hist(dists, scfg["seeds"][0], scfg["injection"], out / "outlier_hist.png")
print(f"saved {out / 'summary' / 'outlier_check.csv'} and {out / 'outlier_hist.png'}")
