"""Were these outputs made by exactly the code at HEAD? (second review, 16 Dec, finding 2). NEW code.

Usage:  python -m scripts.check_outputs DIR [DIR ...] --expect N [N ...] [--out CSV]
For every run.json in each DIR: clean tree, full length (no --max-s), every recorded output AND input file still has its
SHA-256, and code, configs and requirements at its commit equal those at HEAD. --expect: number of jobs per DIR.
Without this check the comparisons of scripts/run_b_prime_checks.py could pass on outputs of older code.
"""
import argparse
import json
import sys
from functools import cache
from pathlib import Path

import pandas as pd

from src import freeze, runinfo

sha = cache(lambda p: runinfo.sha256_file(p) if Path(p).exists() else None)
same = cache(freeze.same_code)
ap = argparse.ArgumentParser()
ap.add_argument("dirs", nargs="+")
ap.add_argument("--expect", nargs="+", type=int, required=True)
ap.add_argument("--out")
args = ap.parse_args()
if len(args.expect) != len(args.dirs):
    raise SystemExit("--expect needs one number per directory")
freeze.require_clean()
rows, ok = [], True
for d, n in zip(args.dirs, args.expect):
    recs = sorted(Path(d).glob("*.run.json"))
    if len(recs) != n:
        ok = False
        print(f"FAIL {d}: {len(recs)} jobs, expected {n}")
    for p in recs:
        j = json.load(open(p, encoding="utf-8"))
        bad = [f for f, h in {**j["input_sha256"], **j["outputs"]}.items() if sha(f) != h]
        c = dict(clean=not j["dirty"], full_length=j.get("max_s") is None, files_unchanged=not bad,
                 same_code=same(j["commit"]), has_outputs=len(j["outputs"]) >= 3)
        rows.append(dict(dir=d, job=p.name[:-len(".run.json")], commit=j["commit"], **c, ok=all(c.values())))
        if not all(c.values()):
            ok = False
            print(f"FAIL {p}: {[k for k, v in c.items() if not v]} {bad}")
df = pd.DataFrame(rows)
if args.out:
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
print(f"{int(df.ok.sum()) if len(df) else 0}/{len(df)} jobs made by the code at HEAD {runinfo.git_state()['commit'][:7]}")
sys.exit(0 if ok else 1)
