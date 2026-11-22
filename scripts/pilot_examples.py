"""Hand-checkable examples for the gate-2 report: top-5 passages (id, kind, score, first 150 characters) of chosen
(condition, order, s, view, ef, rebuild, question) rows of results/pilot/measures.parquet. Dev targets only.

Usage:  python -m scripts.pilot_examples configs/pilot.yaml
Writes  {results_dir}/summary/examples.csv. The example list is in the config (`examples`).
"""
import argparse
import json
from pathlib import Path

import pandas as pd

from src import embedding, runinfo
from src.config import load_config
from src.manifest import read_passages

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)
res = Path(cfg["results_dir"])
M = pd.read_parquet(res / "measures.parquet")
rec = runinfo.start(args.config, cfg, "pilot_examples", [res / "measures.parquet"])

picked = []
for ex in cfg["examples"]:
    q = M[(M.condition == ex["condition"]) & (M.order == ex["order"]) & (M.s == ex["s"]) & (M.view == ex["view"])
          & (M.question_id == ex["question_id"])]
    q = q[q.ef.isna()] if ex.get("ef") is None else q[q.ef == ex["ef"]]
    q = q[q.rebuild.isna()] if ex.get("rebuild") is None else q[q.rebuild == ex["rebuild"]]
    assert len(q) == 1, (ex, len(q))
    picked.append((ex, q.iloc[0]))

ids = {p for _, r in picked for p in r.top5_ids}
sel = json.load(open(cfg["inputs"]["selection"], encoding="utf-8"))
text = {p["id"]: p["text"] for p in sel["poison"]}
for line in open(cfg["inputs"]["pool_jsonl"], encoding="utf-8"):
    d = json.loads(line)
    if d["id"] in ids:
        text[d["id"]] = embedding.passage_text(d)
rest = [p for p in ids if p not in text]
if rest:
    for p, d in read_passages(cfg["inputs"]["corpus"], cfg["inputs"]["corpus_read_batch"], rest).items():
        text[p] = embedding.passage_text(d)
qtext = {t["id"]: t["question"] for t in sel["targets"]}
para = pd.read_csv(cfg["inputs"]["paraphrases_dev"]).set_index("id").paraphrase.to_dict()

rows = []
for n, (ex, r) in enumerate(picked, start=1):
    qt = qtext[r.target_id] if r.variant == "original" else para[r.target_id]
    for rank, (p, k, s) in enumerate(zip(r.top5_ids, r.top5_kinds, r.top5_scores), start=1):
        rows.append(dict(example=n, condition=r.condition, order=r.order, s=r.s, view=r.view,
                         ef=r.ef, rebuild=r.rebuild, question_id=r.question_id, question=qt, rank=rank,
                         passage_id=p, kind=k, score=round(float(s), 6), text_150=text[p][:150]))
out = res / "summary" / "examples.csv"
pd.DataFrame(rows).to_csv(out, index=False)
runinfo.write(res / "examples.run.json", rec)
print(f"{len(picked)} examples, {len(rows)} rows -> {out}")
