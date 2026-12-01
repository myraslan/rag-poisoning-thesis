"""RQ1-RQ2 analysis of the C1-C5 runs (protocol §7, §8.2, §8.3, §5.3). NEW code. Logic in src/rq_analysis.py.

Usage:  python -m scripts.analyse_rq12 configs/analysis_rq12_dev.yaml
        python -m scripts.analyse_rq12 configs/analysis_rq12_final.yaml --confirm-analysis-freeze
Writes  {results_dir}/summary/rq12_comparisons.csv   every paired comparison (estimate, 95% CI, counts, §8.3 label,
                                                      §5.3 noise floor and index-effect flag where it applies)
        {results_dir}/summary/rq12_trajectories.csv  per condition x view x ef x group x s: means over units
        {results_dir}/summary/rq12_cumulative.csv    cumulative exposure (§7) with one-sample CIs
        {results_dir}/summary/rq12_discrepancies.csv search discrepancies (§5.2)
        {results_dir}/summary/rq12.run.json
A config with `final: true` refuses to run without --confirm-analysis-freeze, and then also unless
rq_analysis.require_analysis_freeze passes (signed entry in docs/freeze_record.json, analysis code = frozen commit,
clean tree, installed numpy/pandas/scipy/pyarrow = lock file). The guard runs before any final file is opened; a
non-final config may not point at results/final, and any job whose run.json records a Freeze (a run on the final
questions) is refused unless the guard passed. Every measures file must have the SHA-256 recorded in
its run.json; final jobs must come from one clean commit with the signed Freeze B record.
"""
import argparse
import json
import time
from pathlib import Path

from src import rq_analysis as RQ
from src import runinfo
from src.config import load_run_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--confirm-analysis-freeze", action="store_true")
args = ap.parse_args()
cfg, cfg_files = load_run_config(args.config)
freeze = None
if cfg["final"]:
    if not args.confirm_analysis_freeze:
        raise SystemExit("this config analyses the FINAL results: pass --confirm-analysis-freeze (after the analysis "
                         "freeze is signed)")
    freeze = RQ.require_analysis_freeze()
elif Path(cfg["results_dir"]).resolve().is_relative_to(Path("results/final").resolve()):
    raise SystemExit("results/final can only be analysed with a final config (review 2 Dec, MAJOR-2)")
dirty_code = runinfo.require_clean(allow_dirty=not cfg["final"])   # dev runs may be dirty (recorded)

t0 = time.time()
M, records = RQ.load_measures(cfg["results_dir"], cfg["raw_subdir"], cfg["conditions"], cfg["orders"],
                              final_allowed=freeze is not None)
chk = RQ.checks(M, cfg, records)
if cfg["final"]:
    frozen_b = json.load(open(runinfo.FREEZE_RECORD, encoding="utf-8"))["B"]["commit"]
    if chk["any_dirty"] or len(chk["commits"]) != 1 or chk["freeze_b_commits"] != [frozen_b]:
        raise RuntimeError(f"final jobs not from one clean commit under Freeze B: {chk}")
inputs = [f"{cfg['results_dir']}/{cfg['raw_subdir']}/{r['job']}_measures.parquet" for r in records]
rec = runinfo.start(args.config, cfg, "analyse_rq12", inputs, seeds={"bootstrap": cfg["bootstrap"]["seed"]},
                    cfg_files=cfg_files, extra={"dirty_code": dirty_code, "freeze_analysis": freeze, "jobs": records})

out = Path(cfg["results_dir"]) / "summary"
out.mkdir(parents=True, exist_ok=True)
tables = {"comparisons": RQ.run_comparisons(M, cfg), "trajectories": RQ.trajectories(M, cfg),
          "cumulative": RQ.cumulative_exposure(M, cfg), "discrepancies": RQ.discrepancies(M, cfg)}
rec["outputs"] = {}
for name, T in tables.items():
    p = out / f"rq12_{name}.csv"
    T.to_csv(p, index=False, float_format="%.6g", lineterminator="\n")
    rec["outputs"][str(p)] = runinfo.sha256_file(p)
rec["checks"] = chk
rec["runtimes_s"]["total"] = round(time.time() - t0, 1)
runinfo.write(out / "rq12.run.json", rec)

C = tables["comparisons"]
print(f"{len(C)} comparisons, {len(tables['trajectories'])} trajectory rows; score violations "
      f"{chk['score_violations_total']}; {time.time() - t0:.0f} s")
cols = ["id", "n_units", "mean_a", "mean_b", "estimate", "ci_lo", "ci_hi", "n_changed", "cp_upper_changed", "decision"]
print(C[C.tier.str.startswith("primary")][cols + [c for c in ("noise_floor", "index_effect") if c in C]]
      .to_string(index=False))
