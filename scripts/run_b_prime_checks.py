"""Everything that has to run on the project machine before Freeze B' can be signed (protocol §0). NEW code.

Usage (repo root, clean tree):
    .venv\\Scripts\\python.exe -m scripts.run_b_prime_checks            # all steps, ~2.5 h on the laptop
    .venv\\Scripts\\python.exe -m scripts.run_b_prime_checks --only sets dev
Steps, in order; the first failure stops the script; finished stream jobs are skipped when it is started again (sets
and data are recomputed and compared, a few minutes). Do not commit, pull or add files until all steps have passed. The
last step writes summary CSVs that git sees; to repeat only that step use --only check.
  code    schema and synthetic checks (seconds)
  sets    filter sets, their embeddings (GPU, ~6 min), reference statistics and thresholds (~2 min)
  data    independent check of the real sets and thresholds; writes the hashes for the freeze record (~2 min)
  dev     the 11 RQ3 development jobs (~35 min)
  regdev  the 6 dev_paths jobs repeated with this code (~55 min)
  regfin  final C1 o0 and C3 o0 repeated with this code (~40 min). They repeat accepted Freeze B results and are only
          compared with them; no filter touches a final question
  check   that every output was made by exactly this code (check_outputs), check_dev_filters, and the bit-for-bit comparisons with the Freeze B outputs
Output of every command: logs/b_prime/<step>_<n>.log. Result tables: results/{filters,dev_filters,b_prime}/summary/.
"""
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

from src import freeze, runinfo
from src.config import load_run_config

REG = "results/b_prime"


def job(config, n, *extra):
    return ["scripts.run_condition", config, "--job", str(n), *extra]


def number(config, condition, order):
    return load_run_config(config)[0]["jobs"].index({"condition": condition, "order": order})


def steps():
    dev, devp, fin = "configs/dev_filters.yaml", "configs/dev_paths.yaml", "configs/final_c01_c03.yaml"
    all_cfg = [fin, "configs/final_c04_c05.yaml", "configs/final_c07_c09.yaml", "configs/final_exact_c11_c12.yaml",
               devp, dev]
    stems = [f"{j['condition']}_o{j['order']}" for j in load_run_config(devp)[0]["jobs"]]
    return {
        "code": [["scripts.check_condition_schema", *all_cfg], ["scripts.check_filters"]],
        "sets": [["scripts.build_filter_sets", "configs/filters.yaml"], ["scripts.fit_filters", "configs/filters.yaml"]],
        "data": [["scripts.check_filter_data", "configs/filters.yaml"]],
        "dev": [job(dev, n) for n in range(len(load_run_config(dev)[0]["jobs"]))],
        "regdev": [job(devp, n, "--out", f"{REG}/raw_dev_paths") for n in range(len(stems))],
        "regfin": [job(fin, number(fin, c, 0), "--b-prime-regression", "--out", f"{REG}/raw_final")
                   for c in ("C1", "C3")],
        "check": [["scripts.check_outputs", "results/dev_filters/raw", f"{REG}/raw_dev_paths", f"{REG}/raw_final",
                   "--expect", "11", "6", "2", "--out", f"{REG}/summary/provenance.csv"],
                  ["scripts.check_dev_filters", dev],
                  ["scripts.compare_runs", "results/dev_paths/raw", f"{REG}/raw_dev_paths", *stems, "--all-tables",
                   "--out", f"{REG}/summary/regression_dev_paths.csv"],
                  ["scripts.compare_runs", "results/final/raw", f"{REG}/raw_final", "C1_o0", "C3_o0", "--all-tables",
                   "--out", f"{REG}/summary/regression_final.csv"]],
    }


def main():
    plan = steps()
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", choices=list(plan), default=list(plan))
    args = ap.parse_args()
    freeze.require_clean()
    state = runinfo.git_state()
    if state["dirty"] and not set(args.only) <= {"code", "check"}:
        raise SystemExit("git status must be empty, otherwise the jobs are recorded as dirty and cannot be resumed. "
                         f"Files: {state['dirty_files']}. If they are only the summary CSVs of the check step, the "
                         "jobs are done: use --only check")
    logs = Path("logs/b_prime")
    logs.mkdir(parents=True, exist_ok=True)
    t_all = time.time()
    for name in [s for s in plan if s in args.only]:
        for n, cmd in enumerate(plan[name]):
            t0, log = time.time(), logs / f"{name}_{n}.log"
            print(f"[{time.strftime('%H:%M')}] {name} {n + 1}/{len(plan[name])}: {' '.join(cmd)}", flush=True)
            with open(log, "w", encoding="utf-8") as f:
                code = subprocess.run([sys.executable, "-m", *cmd], stdout=f, stderr=subprocess.STDOUT).returncode
            last = [x for x in log.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()][-1:]
            print(f"        {'ok' if code == 0 else 'FAILED'} in {time.time() - t0:.0f} s; {''.join(last)[:160]}",
                  flush=True)
            if code:
                raise SystemExit(f"stopped: see {log}")
    thr = Path("results/filters/thresholds.csv")
    if "check" in args.only and thr.exists():
        (thr.parent / "summary").mkdir(exist_ok=True)
        shutil.copy(thr, thr.parent / "summary" / "thresholds.csv")
    print(f"all requested steps passed in {(time.time() - t_all) / 60:.0f} min")


if __name__ == "__main__":
    main()
