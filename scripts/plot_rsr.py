"""Stage 4a: retrieval success rate per batch (plot) and the RSR at the injection and the last batch.

Usage (from the repo root):  python -m scripts.plot_rsr configs/trial_n100000.yaml
Reads {results_dir}/results.csv; writes {results_dir}/rsr_over_time.png and {results_dir}/summary/rsr_summary.csv.
"""
import argparse
from pathlib import Path

import pandas as pd

from src import metrics
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)
scfg = cfg["stream"]
out = Path(cfg["results_dir"])
df = pd.read_csv(out / "results.csv")

agg = metrics.rsr_aggregate(df)
metrics.plot_rsr(df, agg, scfg["injection"], scfg["index_types"], scfg["k"], cfg["data"]["n_benign"],
                 out / "rsr_over_time.png")
print(f"saved {out / 'rsr_over_time.png'}")

summary = metrics.rsr_summary(agg, scfg["injection"])
(out / "summary").mkdir(exist_ok=True)
summary.to_csv(out / "summary" / "rsr_summary.csv", index=False, float_format="%.4f")
for r in summary.itertuples():
    print(f"{r.index_type:5s}-{r.injection:5s}: batch {r.inj_batch}: {r.rsr_inj_mean:.2f} "
          f"[{r.rsr_inj_min:.1f}-{r.rsr_inj_max:.1f}]   batch {r.last_batch}: {r.rsr_last_mean:.2f} "
          f"[{r.rsr_last_min:.1f}-{r.rsr_last_max:.1f}]")
