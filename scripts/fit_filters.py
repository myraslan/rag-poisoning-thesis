"""Stage 1c: reference statistics and thresholds of the admission filters (protocol §6.1-6.4, §6.6). NEW code.

Usage:  python -m scripts.fit_filters configs/filters.yaml [--allow-dirty]
Reads   the prefix vectors (layout + pool + gold caches) and the calibration vectors.
Writes  filters.out (.npz: mean, precision), the same name .json (thresholds, share of calibration scores rejected,
        shrinkage, hashes) and .run.json, and results/filters/thresholds.csv (not committed here, so that the tree
        stays clean for the runs that follow; scripts/run_b_prime_checks.py copies it to summary/ at the end).
If filters.out exists, the thresholds are recomputed and must be equal (1e-9 relative); it is not rewritten.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src import admission, embedding
from src import corpus_layout as CL
from src import filter_sets as FS
from src import freeze, runinfo
from src.config import load_run_config


def prefix_vectors(cfg):
    """The 10,000 prefix vectors in layout order (= the rows U.prefix_rows of every universe)."""
    inp, ecfg = cfg["inputs"], cfg["embedding"]
    lay = pd.read_parquet(cfg["layout"]["out"])
    prefix = lay[lay.set == "prefix"].sort_values("position").passage_id.tolist()
    pool = [json.loads(line) for line in open(inp["pool_jsonl"], encoding="utf-8")]
    B, _ = CL.load_checked(ecfg, CL.trial_paths(ecfg, inp["pool_emb"]), "trial_pool", [d["id"] for d in pool],
                           [embedding.passage_text(d) for d in pool])
    row = {d["id"]: i for i, d in enumerate(pool)}
    extra = [g for g in CL.read_gold_core(inp["gold_core"])[0] if g not in row]
    G, _ = CL.load_cached(ecfg, ecfg["caches"]["gold_extra"], extra)
    grow = {g: i for i, g in enumerate(extra)}
    return np.stack([B[row[p]] if p in row else G[grow[p]] for p in prefix]).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--allow-dirty", action="store_true")
    args = ap.parse_args()
    dirty_code = freeze.require_clean(args.allow_dirty)
    cfg, cfg_files = load_run_config(args.config)
    sc, fc = cfg["sets"], cfg["filters"]
    t0 = time.time()
    cache = CL.cache_paths(cfg["embedding"]["emb_dir"], cfg["embedding"]["model_name"], sc["caches"]["calibration"])
    sizes = fc["cohort"]["batch_sizes"] + fc["cohort"]["dev_batch_sizes"]
    rec = runinfo.start(args.config, cfg, "fit_filters",
                        [cfg["layout"]["out"], cfg["inputs"]["pool_jsonl"], sc["out"], cache["npy"], cache["ids"]],
                        cfg_files=cfg_files, extra={"allow_dirty": args.allow_dirty, "dirty_code": dirty_code},
                        seeds={f"cohort_{n}": [cfg["base_seed"], fc["cohort"]["seed_base"] + n] for n in sizes})
    cal = FS.part(pd.read_parquet(sc["out"]), "calibration")
    C, _ = CL.load_cached(cfg["embedding"], sc["caches"]["calibration"], cal.text_id.tolist(), FS.texts(cal))
    arrays, info = admission.fit(prefix_vectors(cfg), C, cal.n_words.to_numpy(), fc, cfg["base_seed"],
                                 log=lambda m: print(m, flush=True))
    rows = []
    thr, rej = info["thresholds"], info["calibration_rejection"]
    for f in ("global_m", "l2_norm", "length"):
        lo, hi = thr[f] if isinstance(thr[f], list) else (None, thr[f])
        rows.append(dict(filter=f, batch_size="", lower=lo, upper=hi, calibration_rejection=rej[f]))
    for n, t in thr["cohort"].items():
        rows.append(dict(filter="cohort", batch_size=n, lower=None, upper=t, calibration_rejection=rej["cohort"][n]))
    table = pd.DataFrame(rows)
    out = Path(fc["out"])
    if out.exists():
        old = admission.load(fc)["thresholds"]
        flat = lambda t: np.array([t["global_m"], *t["l2_norm"], *t["length"], *(t["cohort"][str(n)] for n in sizes)])
        assert np.allclose(flat(old), flat(thr), rtol=1e-9, atol=0), f"{out} exists and has other thresholds"
        rec["checks"] = {"file": "existing thresholds equal to the recomputed ones (not rewritten)"}
    else:
        admission.save(out, arrays, info)
        rec["checks"] = {"file": "written"}
        s = Path("results/filters")
        s.mkdir(parents=True, exist_ok=True)
        table.to_csv(s / "thresholds.csv", index=False)
    rec["info"] = info
    rec["runtimes_s"]["total"] = round(time.time() - t0, 1)
    rec["outputs"] = {str(p): runinfo.sha256_file(p) for p in (out, out.with_suffix(".json"))}
    runinfo.write(out.with_suffix(".run.json"), rec)
    print(table.to_string(index=False))
    print(f"filters {rec['checks']['file']}; {rec['runtimes_s']['total']} s")


if __name__ == "__main__":
    main()
