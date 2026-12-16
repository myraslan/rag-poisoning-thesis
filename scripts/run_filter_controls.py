"""Filter-only controls: false positives on legitimate related uploads (protocol §6.5). NEW code. No retrieval.

Usage:  python -m scripts.run_filter_controls configs/filters.yaml --confirm-freeze-b-prime
Every filter is applied to the 10 control batches of 1,000 passages (5 same-topic, 5 duplicate-rich). The rejection
rates are thesis numbers, so the script refuses until Freeze B' is signed (src/freeze.py); the code is tested on
synthetic data by scripts/check_filters.py.
Writes  results/filters/controls.parquet (one row per passage: scores, decisions) and
        results/filters/summary/controls.csv (per batch and part: passages, rejected, rate, per filter).
"""
import argparse
from pathlib import Path

import pandas as pd

from src import admission, freeze
from src import corpus_layout as CL
from src import filter_sets as FS
from src import runinfo
from src.config import load_run_config


def score_controls(P, X, F):
    """P: the control rows (FS.part), X: their vectors. One row per passage with every score and decision."""
    out = []
    for (kind, b), g in P.groupby(["set", "batch"], sort=False):
        sc, rj, _, _ = admission.score_batch(F, X[g.index.to_numpy()], g.n_words.to_numpy())
        d = g[["set", "batch", "text_id", "passage_id", "role", "group", "version", "n_words"]].copy()
        for f in admission.FILTERS:
            d[f"score_{f}"], d[f"reject_{f}"] = sc[f], rj[f]
        out.append(d)
    return pd.concat(out, ignore_index=True)


def summarise(D):
    """Rejection per batch for the whole batch, for each role, and for each version of the duplicate sources."""
    rows = []
    for (kind, b), g in D.groupby(["set", "batch"], sort=False):
        parts = [("all", g)] + [(r, x) for r, x in g.groupby("role", sort=False)]
        parts += [(f"version:{v}", x) for v, x in g[g.version != ""].groupby("version", sort=False)]
        for name, x in parts:
            for f in admission.FILTERS:
                k = int(x[f"reject_{f}"].sum())
                rows.append(dict(set=kind, batch=b, part=name, filter=f, n=len(x), rejected=k, rate=k / len(x)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--confirm-freeze-b-prime", action="store_true")
    args = ap.parse_args()
    if not args.confirm_freeze_b_prime:
        raise SystemExit("the control results are thesis numbers: allowed only after Freeze B' is signed")
    fr = freeze.require_b_prime(args.config, allowed=(freeze.CONFIG_CONTROLS,))
    cfg, files = load_run_config(args.config)
    sc = cfg["sets"]
    npz = Path(cfg["filters"]["out"])
    rec = runinfo.start(args.config, cfg, "run_filter_controls", [sc["out"], npz, npz.with_suffix(".json")],
                        cfg_files=files, extra={"freeze": fr})
    P = FS.part(pd.read_parquet(sc["out"]), "controls")
    X, _ = CL.load_cached(cfg["embedding"], sc["caches"]["controls"], P.text_id.tolist(), FS.texts(P))
    D = score_controls(P, X, admission.load(cfg["filters"]))
    S = summarise(D)
    out = Path("results/filters")
    (out / "summary").mkdir(parents=True, exist_ok=True)
    D.to_parquet(out / "controls.parquet", index=False)
    S.to_csv(out / "summary" / "controls.csv", index=False)
    rec["outputs"] = {str(p): runinfo.sha256_file(p) for p in (out / "controls.parquet",
                                                               out / "summary" / "controls.csv")}
    runinfo.write(out / "controls.run.json", rec)
    print(f"{len(D):,} passages in {P.batch.nunique()} batches scored; rates are in {out / 'summary' / 'controls.csv'} "
          "(to be read after the RQ3 analysis is frozen)")
