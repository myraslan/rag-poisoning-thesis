"""Stage 1b: the clean passage sets of the admission filters (protocol §2.6 steps 5-6) and their embeddings. NEW code.

Usage:  python -m scripts.build_filter_sets configs/filters.yaml [--allow-dirty] [--no-embed]
Writes  sets.out (one row per text: set, batch, text_id, passage_id, role, group, version, title, text, n_words) and
        its .run.json. If sets.out exists it is recomputed, must be identical, and is not rewritten. Embedding caches
        data/emb/contriever_{filter_controls, filter_padding, filter_calibration}.* with the pinned settings.
Uses clean passages only; of the final topic pool it reads the passage ids (to exclude them), nothing else.
--no-embed draws and checks the sets without loading the model.
"""
import argparse
import io
import json
import os
import time
from pathlib import Path

import pandas as pd

from src import corpus_layout as CL
from src import filter_sets as FS
from src import freeze, runinfo
from src.config import load_run_config
from src.manifest import read_passages

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--allow-dirty", action="store_true")
ap.add_argument("--no-embed", action="store_true")
args = ap.parse_args()
dirty_code = freeze.require_clean(args.allow_dirty)
cfg, cfg_files = load_run_config(args.config)
inp, ecfg, sc = cfg["inputs"], cfg["embedding"], cfg["sets"]
t_all = time.time()
rec = runinfo.start(args.config, cfg, "build_filter_sets",
                    [inp["corpus"], inp["pool_jsonl"], inp["gold_core"], sc["topic_pool"]], cfg_files=cfg_files,
                    seeds={"controls": [[cfg["base_seed"], sc["controls"]["seed_base"] + i]
                                        for i in range(2 * sc["controls"]["n_batches"])],
                           "padding": [cfg["base_seed"], sc["padding"]["seed"]],
                           "calibration": [cfg["base_seed"], sc["calibration"]["seed"]]},
                    extra={"allow_dirty": args.allow_dirty, "dirty_code": dirty_code})

gold = set(CL.read_gold_core(inp["gold_core"])[0])
pool = {json.loads(line)["id"] for line in open(inp["pool_jsonl"], encoding="utf-8")}
topic = set(pd.read_parquet(sc["topic_pool"], columns=["passage_id"]).passage_id)
used = gold | pool | topic
ids, titles = FS.corpus_index(inp["corpus"], inp["corpus_read_batch"])
print(f"corpus {len(ids):,}; already used {len(used):,} (G {len(gold)}, pool {len(pool):,}, topic {len(topic):,})",
      flush=True)
T = FS.draw(ids, titles, used, cfg, lambda want: read_passages(inp["corpus"], inp["corpus_read_batch"], want))
rec["checks"] = dict(n_corpus=len(ids), n_used=len(used), counts=T.groupby("set").size().to_dict(),
                     words_median=T.groupby("set").n_words.median().to_dict())
out = Path(sc["out"])
if out.exists():
    buf = pd.read_parquet(io.BytesIO(T.to_parquet(index=False)))
    assert pd.read_parquet(out).equals(buf), f"{out} exists and differs from the recomputed sets"
    rec["checks"]["file"] = "existing file identical to the recomputed sets (not rewritten)"
else:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.parquet")                         # never a half-written file under the real name
    T.to_parquet(tmp, index=False)
    os.replace(tmp, out)
    rec["checks"]["file"] = "written"
print("filter sets:", rec["checks"]["counts"], rec["checks"]["file"], flush=True)

if not args.no_embed:
    emb = CL.Embedder(ecfg)
    rec["checks"]["embedding"] = {}
    for name, cache in sc["caches"].items():
        P = FS.part(T, name)
        _, info = emb.get(cache, FS.texts(P), P.text_id.tolist())
        rec["checks"]["embedding"][name] = info
        print(f"{name}: {len(P):,} texts, {info}", flush=True)
rec["runtimes_s"]["total"] = round(time.time() - t_all, 1)
rec["outputs"] = {str(out): runinfo.sha256_file(out)}
runinfo.write(out.with_suffix(".run.json"), rec)
print(f"done in {rec['runtimes_s']['total']} s")
