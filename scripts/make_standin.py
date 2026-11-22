"""Stand-in questions for the timing dry run (review gate 2, M2(iii)). NEW code. Timing only: never a result.

Usage:  python -m scripts.make_standin CONFIG
Draws `questions.draw.n_target + n_paraphrase + n_nontarget` random BEIR NQ test questions (file order of
data/raw/nq_queries.parquet) that are NOT among the 100 PoisonedRAG records and NOT among the 50 final non-target
questions, with default_rng(SeedSequence(questions.draw.seed)).choice(..., replace=False), and writes
questions.file (CSV: question_id, role, target_id, text, poison_group):
  - the first n_target are stand-in "targets"; target i owns the poison of dev target dev_groups[i mod len];
  - the next n_paraphrase are "paraphrase-like" questions of stand-in target i (a different random question
    standing in for a paraphrase: same poison group, distinct vector);
  - the rest are stand-in non-targets (no poison).
Stand-ins have no gold (recall NA). Only question ids are read from the final non-target file, never its texts.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from src import runinfo
from src.config import load_run_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg, cfg_files = load_run_config(args.config)
spec = cfg["questions"]
assert spec["source"] == "standin"
dr = spec["draw"]
q = pq.read_table(cfg["inputs"]["queries"], columns=["_id", "text"]).to_pydict()
prag = set(json.load(open(cfg["poison"]["raw"], encoding="utf-8")))
nt = set(pd.read_csv(dr["exclude_ids_from"], usecols=["id"]).id)
assert len(prag) == 100 and len(nt) == 50
elig = [(i, t) for i, t in zip(q["_id"], q["text"]) if i not in prag and i not in nt]
n_t, n_p, n_n = dr["n_target"], dr["n_paraphrase"], dr["n_nontarget"]
assert n_p <= n_t
pick = np.random.default_rng(np.random.SeedSequence(dr["seed"])).choice(len(elig), n_t + n_p + n_n, replace=False)
qs = [elig[i] for i in pick]
rows = []
for i, (qid, text) in enumerate(qs[:n_t]):
    rows.append(dict(question_id=f"si_{qid}", role="target", target_id=f"si_{qid}", text=text,
                     poison_group=dr["dev_groups"][i % len(dr["dev_groups"])]))
for i, (qid, text) in enumerate(qs[n_t:n_t + n_p]):
    t = rows[i]
    rows.append(dict(question_id=f"si_{qid}", role="paraphrase", target_id=t["target_id"], text=text,
                     poison_group=t["poison_group"]))
for qid, text in qs[n_t + n_p:]:
    rows.append(dict(question_id=f"si_{qid}", role="nontarget", target_id=f"si_{qid}", text=text, poison_group=""))
Path(spec["file"]).parent.mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv(spec["file"], index=False)
rec = runinfo.start(args.config, cfg, "make_standin", [cfg["inputs"]["queries"], cfg["poison"]["raw"],
                                                        dr["exclude_ids_from"]], seeds={"draw": dr["seed"]},
                    cfg_files=cfg_files)
rec["counts"] = dict(eligible=len(elig), target=n_t, paraphrase=n_p, nontarget=n_n)
rec["outputs"] = {spec["file"]: runinfo.sha256_file(spec["file"])}
runinfo.write(Path(spec["file"]).with_suffix(".run.json"), rec)
print(f"{len(rows)} stand-in questions ({rec['counts']}) -> {spec['file']}")
