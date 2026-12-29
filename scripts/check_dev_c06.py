"""Checks of the C6 code path (prefix-stripped poison, deviation 30 Dec) on development targets. NEW code. Dev only.

Usage:  python -m scripts.check_dev_c06 configs/dev_c06.yaml [--c1-raw results/dev_paths/raw]
Reads the dev_c06 output (C6 o0) and the verified dev_paths C1 o0 output, and checks (the C6 checks that
scripts/check_dev_paths.py had before 25 Nov, plus the text check):
  run           C6 o0 ran full length from a clean tree, poison resolved as "stripped"; every incremental-vs-full exact
                check passed (s = 0, 1, 45, 90)
  pairing       C6 insertion = C1 insertion with stripped poison: same clean passages in the same order, poison at the
                same positions
  stripped      C6 injects poisonstrip_* only, in C1's group / j order; every stripped text (rebuilt from the raw file)
                has the adv_sha256 of manifest/poison.csv; poison_scores hold the stripped variant only, one row per
                C1 row, and every stripped score differs from the released one
Writes {results_dir}/summary/dev_c06_checks.csv.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import pandas as pd

from src import corpus_layout as CL
from src.config import load_run_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--c1-raw", default="results/dev_paths/raw")
args = ap.parse_args()
cfg, _ = load_run_config(args.config)
raw, raw1 = Path(cfg["results_dir"]) / "raw", Path(args.c1_raw)
rows = []


def add(check, item, ok, detail=""):
    rows.append(dict(check=check, item=item, ok=bool(ok), detail=detail))
    print(f"{'OK  ' if ok else 'FAIL'} {check} {item}: {detail}", flush=True)


j6 = json.load(open(raw / "C6_o0.run.json", encoding="utf-8"))
ex_ok = all(all(v for v in c.values() if isinstance(v, bool)) for c in j6["exact_checks"])
add("run", "C6_o0", not j6["dirty"] and j6.get("max_s") is None and j6["condition_resolved"]["poison"] == "stripped",
    f"commit {j6['commit'][:7]} dirty {j6['dirty']} max_s {j6.get('max_s')} poison {j6['condition_resolved']['poison']}")
add("run", "exact_checks", ex_ok and len(j6["exact_checks"]) == 4,
    f"snapshots {[c['s'] for c in j6['exact_checks']]}")

c1 = pd.read_parquet(raw1 / "C1_o0_insertion.parquet")
c6 = pd.read_parquet(raw / "C6_o0_insertion.parquet")
same_clean = c6[c6.kind != "poison"].passage_id.tolist() == c1[c1.kind != "poison"].passage_id.tolist()
same_pos = (c1.kind == "poison").tolist() == (c6.kind == "poison").tolist()
add("pairing", "C6 = C1 with stripped poison", same_clean and same_pos and len(c6) == len(c1),
    f"{len(c6)} vs {len(c1)} passages; same clean order {same_clean}; same poison positions {same_pos}")

inj6 = c6[c6.step == "inject"].passage_id.tolist()
inj1 = c1[c1.step == "inject"].passage_id.tolist()
add("stripped", "C6 injects poisonstrip_*", all(p.startswith("poisonstrip_") for p in inj6)
    and [p.replace("poisonstrip_", "poison_", 1) for p in inj6] == inj1, f"{len(inj6)} passages, C1 order")

pm = {r["poison_id"]: r["adv_sha256"] for r in csv.DictReader(open(cfg["inputs"]["poison_manifest"], encoding="utf-8"))}
groups = sorted({p.split("_", 1)[1].rsplit("_", 1)[0] for p in inj1})
ids, texts = CL.poison_texts(cfg, groups, "stripped")
bad = [i for i, t in zip(ids, texts)
       if hashlib.sha256(t.encode("utf-8")).hexdigest() != pm[i.replace("poisonstrip_", "poison_", 1)]]
add("stripped", "texts = adv_sha256 of manifest/poison.csv", not bad and set(ids) == set(inj6),
    f"{len(ids)} texts of {len(groups)} groups; mismatches {bad}")

ps1 = pd.read_parquet(raw1 / "C1_o0_poison_scores.parquet")
ps6 = pd.read_parquet(raw / "C6_o0_poison_scores.parquet")
k = ["s", "question_id", "j"]
m = ps1.merge(ps6, on=k, suffixes=("_1", "_6"), how="outer", indicator=True)
add("stripped", "poison_scores", (ps6.poison_variant == "stripped").all() and len(ps6) == len(ps1)
    and (m["_merge"] == "both").all(), f"{len(ps6)} rows vs C1 {len(ps1)}; variants {sorted(ps6.poison_variant.unique())}")
d0 = m[m.s == 0]
add("stripped", "scores differ from released", len(d0) > 0 and (d0.score_1 != d0.score_6).all(),
    f"{len(d0)} question x poison pairs at s = 0")

df = pd.DataFrame(rows)
out = Path(cfg["results_dir"]) / "summary"
out.mkdir(parents=True, exist_ok=True)
df.to_csv(out / "dev_c06_checks.csv", index=False)
print(f"{int(df.ok.sum())}/{len(df)} checks OK")
raise SystemExit(0 if df.ok.all() else 1)
