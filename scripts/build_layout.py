"""Stage 1 of the final-protocol pipeline (pilot): corpus layout (protocol §2.6 steps 1-3), new embeddings,
input checks, and (if `topic.enabled`) the dev topic pool (§2.6 step 4, §4.2).

Usage:  python -m scripts.build_layout configs/pilot.yaml
Writes  layout.out (parquet: passage_id, set, position, in_pool, gold_role) + .run.json next to it,
        data/emb/contriever_{layout_goldextra, layout_poolgold_recheck, paraphrases_dev[, topic_dev]}.*,
        {results_dir}/build_layout.run.json
Only dev questions are embedded; final targets' gold passages are embedded as corpus passages (they are in G).
"""
import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src import corpus_layout as CL
from src import embedding, runinfo
from src.config import load_config
from src.manifest import norm, read_passages

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)
inp, ecfg, lcfg = cfg["inputs"], cfg["embedding"], cfg["layout"]
targets = cfg["pilot"]["targets"]
t_all = time.time()
inputs = [inp["pool_jsonl"], inp["selection"], inp["gold_core"], inp["poison_manifest"], inp["targets_dev"],
          inp["paraphrases_dev"]]
for key in ("pool_emb", "queries_emb", "poison_emb"):
    e = inp[key]
    p = embedding.emb_paths(ecfg["emb_dir"], ecfg["model_name"], e["part"], e["n"], e["seed"])
    inputs += [p["npy"], p["ids"]]
rec = runinfo.start(args.config, cfg, "build_layout", inputs, seeds={"layout": lcfg["seed"]})
checks = {}

# ---- pool and G ----
pool = [json.loads(line) for line in open(inp["pool_jsonl"], encoding="utf-8")]
pool_ids = [d["id"] for d in pool]
pe = inp["pool_emb"]
_, emb_ids = embedding.load(ecfg["emb_dir"], ecfg["model_name"], pe["part"], pe["n"], pe["seed"])
assert emb_ids == pool_ids, "pool embedding ids differ from the pool file"
gold_ids, gold_role = CL.read_gold_core(inp["gold_core"])
pool_set = set(pool_ids)
g_in_pool = [g for g in gold_ids if g in pool_set]
g_extra = [g for g in gold_ids if g not in pool_set]

prefix, stream, dropped = CL.build_layout(pool_ids, gold_ids, lcfg["prefix_size"], lcfg["stream_size"], lcfg["seed"])
assert len(prefix) == lcfg["prefix_size"] and len(stream) == lcfg["stream_size"]
assert not (set(prefix) & set(stream)) and set(gold_ids) <= set(prefix) and not (set(gold_ids) & set(stream))
lay = CL.layout_frame(prefix, stream, dropped, pool_set, gold_role)
Path(lcfg["out"]).parent.mkdir(parents=True, exist_ok=True)
lay.to_parquet(lcfg["out"], index=False)
checks["layout"] = dict(pool=len(pool_ids), G=len(gold_ids), G_in_pool=len(g_in_pool), G_extra=len(g_extra),
                        pool_minus_G=len(pool_ids) - len(g_in_pool), prefix=len(prefix), stream=len(stream),
                        dropped=len(dropped), G_in_pool_ids=g_in_pool)
print("layout:", {k: v for k, v in checks["layout"].items() if k != "G_in_pool_ids"}, flush=True)

# ---- embeddings: gold not in the pool; drift re-check on G ∩ pool ----
emb = CL.Embedder(ecfg)
docs = read_passages(inp["corpus"], inp["corpus_read_batch"], gold_ids)
assert set(docs) == set(gold_ids), "a gold passage is missing from the corpus"
for d in pool:                                                   # pool text = corpus text for the gold in the pool
    if d["id"] in docs:
        assert (d["title"], d["text"]) == (docs[d["id"]]["title"], docs[d["id"]]["text"]), d["id"]
gx_texts = [embedding.passage_text(docs[g]) for g in g_extra]
_, info = emb.get(ecfg["caches"]["gold_extra"], gx_texts, g_extra)
checks["gold_extra_embedding"] = info
B, _ = embedding.load(ecfg["emb_dir"], ecfg["model_name"], pe["part"], pe["n"], pe["seed"])
Xr, info = emb.get(ecfg["caches"]["pool_recheck"], [embedding.passage_text(docs[g]) for g in g_in_pool], g_in_pool)
diff = np.abs(Xr - B[[pool_ids.index(g) for g in g_in_pool]])
checks["pool_recheck"] = dict(**info, n=len(g_in_pool), max_abs_diff=float(diff.max()),
                              note="same texts embedded in other batches than in the cached pool; "
                                   "measures the size of batch-composition drift")
print("re-embedding drift on G and pool: max abs diff", float(diff.max()), flush=True)
del B

# ---- dev paraphrases: 3-gram rule (protocol §2.5) and embedding ----
para = pd.read_csv(inp["paraphrases_dev"])
assert para.id.tolist() == targets, "paraphrases_dev.csv must list exactly the pilot targets in order"
sel = json.load(open(inp["selection"], encoding="utf-8"))
qtext = {t["id"]: t["question"] for t in sel["targets"]}


def grams(s):
    t = norm(s).split()
    return {" ".join(t[i:i + 3]) for i in range(len(t) - 2)}


checks["paraphrase_shared_3grams"] = {r.id: sorted(grams(qtext[r.id]) & grams(r.paraphrase)) for r in para.itertuples()}
assert all(qtext[r.id] == r.original for r in para.itertuples()), "paraphrase 'original' differs from the question"
_, info = emb.get(ecfg["caches"]["paraphrases"], para.paraphrase.tolist(), targets)
checks["paraphrase_embedding"] = info

# ---- dev poison: ids, role and released SHA-256 against manifest/poison.csv ----
pm = {r["poison_id"]: r for r in csv.DictReader(open(inp["poison_manifest"], encoding="utf-8"))}
ok = 0
for p in sel["poison"]:
    if p["target_id"] in targets:
        assert pm[p["id"]]["role"] == "dev" and pm[p["id"]]["target_id"] == p["target_id"]
        assert hashlib.sha256(p["text"].encode("utf-8")).hexdigest() == pm[p["id"]]["released_sha256"], p["id"]
        ok += 1
assert ok == 5 * len(targets)
checks["dev_poison_sha256_ok"] = ok

# ---- topic pool (optional) ----
if cfg["topic"]["enabled"]:
    from src import topic_pool
    t0 = time.time()
    tp, tinfo = topic_pool.build(cfg, qtext, gold_ids, pool_set)
    tp.to_parquet(cfg["topic"]["out"], index=False)
    tdocs = read_passages(inp["corpus"], inp["corpus_read_batch"], tp.passage_id.tolist())
    _, info = emb.get(ecfg["caches"]["topic"], [embedding.passage_text(tdocs[p]) for p in tp.passage_id],
                      tp.passage_id.tolist())
    checks["topic_pool"] = dict(**tinfo, embedding=info, runtime_s=round(time.time() - t0, 1))
    print("topic pool:", tinfo, flush=True)

rec["checks"] = checks
rec["runtimes_s"]["total"] = round(time.time() - t_all, 1)
rec["outputs"] = {lcfg["out"]: runinfo.sha256_file(lcfg["out"])}
runinfo.write(Path(lcfg["out"]).with_suffix(".run.json"), rec)
runinfo.write(Path(cfg["results_dir"]) / "build_layout.run.json", rec)
print(f"done in {time.time() - t_all:.1f} s")
