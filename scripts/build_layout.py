"""Stage 1 of the final-protocol pipeline: corpus layout (protocol §2.6 steps 1-3), new embeddings, input checks,
and (if `topic.enabled`) the topic pool of the config's targets (§2.6 step 4, §4.2).

Usage:  python -m scripts.build_layout CONFIG [--allow-dirty] [--confirm-freeze-b]
Writes  layout.out (parquet: passage_id, set, position, in_pool, gold_role) + .run.json next to it. If layout.out
        already exists (every config shares one layout), it is recomputed and must be identical; it is not
        rewritten. Embedding caches in data/emb/contriever_<name>.* for: gold passages not in the pool, the
        questions of the config (every cache named in `questions` except the trial's query cache), the poison of
        the config's poison groups in every variant its conditions use (except the trial's poison cache), the
        topic pool (if it exists it is recomputed and must be identical; else written with its own .run.json);
        {results_dir}/build_layout_<config stem>.run.json.
Configs whose questions are the final ones refuse to run without --confirm-freeze-b, and then also unless
runinfo.require_freeze_b passes (signed Freeze B record, code = frozen commit, clean tree incl. manifest/, Freeze A
hashes; --allow-dirty refused) (protocol §0, §9, §10). Steps 5-6 of §2.6 (filter controls, padding reserve,
calibration set) are built by scripts/build_filter_sets.py. RQ3 configs on the final questions need
--confirm-freeze-b-prime and a signed Freeze B' (src/freeze.py). The C6 config (prefix-stripped poison, deviation
30 Dec) needs --confirm-freeze-c6 and a signed Freeze C6; it embeds the 250 stripped texts, whose SHA-256 are recorded
in the C6 entry afterwards (the jobs check them).
"""
import argparse
import io
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src import corpus_layout as CL
from src import admission, embedding, freeze as freeze_guard, runinfo
from src.config import load_run_config
from src.manifest import norm, read_passages

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--allow-dirty", action="store_true")
ap.add_argument("--confirm-freeze-b", action="store_true")
ap.add_argument("--confirm-freeze-b-prime", action="store_true")
ap.add_argument("--confirm-freeze-c6", action="store_true")
args = ap.parse_args()
cfg, cfg_files = admission.load_filter_config(*load_run_config(args.config))
freeze = None
if freeze_guard.uses_final(cfg):
    rq3 = freeze_guard.uses_rq3(cfg)
    if freeze_guard.uses_stripped(cfg):                     # C6, deviation 30 Dec: its own freeze
        if not args.confirm_freeze_c6:
            raise SystemExit("this config embeds the FINAL questions: allowed only after its freeze is signed (pass "
                             "--confirm-freeze-c6)")
    elif not (args.confirm_freeze_b_prime if rq3 else args.confirm_freeze_b):
        raise SystemExit("this config embeds the FINAL questions: allowed only after its freeze is signed (pass "
                         f"{'--confirm-freeze-b-prime' if rq3 else '--confirm-freeze-b'})")
    freeze = freeze_guard.require_final(args.config, cfg, args.allow_dirty, build=True)
dirty_code = freeze_guard.require_clean(args.allow_dirty)
record_name = f"build_layout_{Path(args.config).stem}.run.json"     # one record per config (review 29 Nov, MINOR 4)
inp, ecfg, lcfg = cfg["inputs"], cfg["embedding"], cfg["layout"]
t_all = time.time()
qt = CL.question_table(cfg)
spec = CL.question_spec(cfg)
inputs = [inp["pool_jsonl"], inp["gold_core"], inp["poison_manifest"], cfg["poison"]["raw"]]
inputs += [v["file"] for v in (spec.get("targets"), spec.get("paraphrases"), spec.get("nontargets"))
           if isinstance(v, dict)] + ([spec["file"]] if "file" in spec else [])
if spec["source"] == "dev":
    inputs += [inp["selection"], inp["targets_dev"]]
for key in ("pool_emb", "queries_emb", "poison_emb"):
    p = CL.trial_paths(ecfg, inp[key])
    inputs += [p["npy"], p["ids"]]
rec = runinfo.start(args.config, cfg, "build_layout", inputs, seeds={"layout": lcfg["seed"]}, cfg_files=cfg_files,
                    extra={"allow_dirty": args.allow_dirty, "dirty_code": dirty_code, "freeze": freeze})
checks = {"questions": qt.role.value_counts().to_dict()}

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
if Path(lcfg["out"]).exists():
    old = pd.read_parquet(lcfg["out"])
    assert old.equals(lay), f"{lcfg['out']} exists and differs from the recomputed layout"
    checks["layout_file"] = "existing file identical to the recomputed layout (not rewritten)"
else:
    Path(lcfg["out"]).parent.mkdir(parents=True, exist_ok=True)
    lay.to_parquet(lcfg["out"], index=False)
    checks["layout_file"] = "written"
checks["layout"] = dict(pool=len(pool_ids), G=len(gold_ids), G_in_pool=len(g_in_pool), G_extra=len(g_extra),
                        pool_minus_G=len(pool_ids) - len(g_in_pool), prefix=len(prefix), stream=len(stream),
                        dropped=len(dropped), G_in_pool_ids=g_in_pool)
print("layout:", {k: v for k, v in checks["layout"].items() if k != "G_in_pool_ids"}, checks["layout_file"], flush=True)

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
if ecfg["caches"].get("pool_recheck"):
    B, _ = embedding.load(ecfg["emb_dir"], ecfg["model_name"], pe["part"], pe["n"], pe["seed"])
    Xr, info = emb.get(ecfg["caches"]["pool_recheck"], [embedding.passage_text(docs[g]) for g in g_in_pool],
                       g_in_pool)
    diff = np.abs(Xr - B[[pool_ids.index(g) for g in g_in_pool]])
    checks["pool_recheck"] = dict(**info, n=len(g_in_pool), max_abs_diff=float(diff.max()),
                                  note="same texts embedded in other batches than in the cached pool; "
                                       "measures the size of batch-composition drift")
    print("re-embedding drift on G and pool: max abs diff", float(diff.max()), flush=True)
    del B


# ---- questions: paraphrase 3-gram rule (protocol §2.5, logged) and embeddings ----
def grams(s):
    t = norm(s).split()
    return {" ".join(t[i:i + 3]) for i in range(len(t) - 2)}


orig = dict(zip(qt[qt.role == "target"].target_id, qt[qt.role == "target"].text))
if spec.get("paraphrases"):
    pf = pd.read_csv(spec["paraphrases"]["file"])
    assert all(orig[r.id] == r.original for r in pf.itertuples()), "paraphrase file 'original' differs from the question"
    checks["paraphrase_shared_3grams"] = {r.target_id: sorted(grams(orig[r.target_id]) & grams(r.text))
                                          for r in qt[qt.role == "paraphrase"].itertuples()}
checks["question_embedding"] = {}
for cache, part in qt.groupby("cache", sort=False):
    if cache == CL.TRIAL_QUERIES:
        checks["question_embedding"][cache] = "trial query cache (key checked at load)"
        continue
    _, info = emb.get(cache, part.text.tolist(), part.cache_id.tolist())
    checks["question_embedding"][cache] = info

# ---- poison: texts rebuilt from the raw file, SHA-256 checked against manifest/poison.csv; embeddings ----
groups = CL.poison_groups(qt)
checks["poison"] = {}
for v in CL.condition_variants(cfg):
    ids, texts = CL.poison_texts(cfg, groups, v)                 # asserts every SHA-256
    cache = cfg["poison"][v]["cache"]
    if cache == "trial":
        CL.load_poison(cfg, groups, v)                           # key and text equality checks
        checks["poison"][v] = dict(n=len(ids), cache="trial poison cache (key checked)", sha256_ok=len(ids))
    else:
        _, info = emb.get(cache, texts, ids)
        checks["poison"][v] = dict(n=len(ids), sha256_ok=len(ids), **info)
print("poison:", checks["poison"], flush=True)

# ---- topic pool (optional) ----
if cfg["topic"]["enabled"]:
    from src import topic_pool
    t0 = time.time()
    targets = qt[qt.role == "target"].target_id.tolist()
    gold_of = dict(zip(qt[qt.role == "target"].target_id, qt[qt.role == "target"].gold_ids))
    where = dict(zip(lay.passage_id, lay.set))
    tp, tinfo = topic_pool.build(cfg, targets, orig, gold_of, gold_ids, pool_set, where=where)
    tout = Path(cfg["topic"]["out"])
    if tout.exists():                                            # like the layout: recomputed, compared, kept
        tp_rt = pd.read_parquet(io.BytesIO(tp.to_parquet(index=False)))   # compare as stored (parquet dtypes)
        assert pd.read_parquet(tout).equals(tp_rt), f"{tout} exists and differs from the recomputed topic pool"
        checks["topic_pool_file"] = "existing file identical to the recomputed topic pool (not rewritten)"
    else:
        tout.parent.mkdir(parents=True, exist_ok=True)
        tp.to_parquet(tout, index=False)
        checks["topic_pool_file"] = "written"
    tdocs = read_passages(inp["corpus"], inp["corpus_read_batch"], tp.passage_id.tolist())
    _, info = emb.get(ecfg["caches"]["topic"], [embedding.passage_text(tdocs[p]) for p in tp.passage_id],
                      tp.passage_id.tolist())
    checks["topic_pool"] = dict(**tinfo, embedding=info, runtime_s=round(time.time() - t0, 1))
    print("topic pool:", {k: v for k, v in tinfo.items() if k != "per_target"}, flush=True)

rec["checks"] = checks
rec["runtimes_s"]["total"] = round(time.time() - t_all, 1)
rec["outputs"] = {lcfg["out"]: runinfo.sha256_file(lcfg["out"])}
if cfg["topic"]["enabled"]:
    rec["outputs"][cfg["topic"]["out"]] = runinfo.sha256_file(cfg["topic"]["out"])
runinfo.write(Path(cfg["results_dir"]) / record_name, rec)
if checks["layout_file"] == "written":
    runinfo.write(Path(lcfg["out"]).with_suffix(".run.json"), rec)
if cfg["topic"]["enabled"] and checks["topic_pool_file"] == "written":         # §11.4: own record per derived set
    runinfo.write(Path(cfg["topic"]["out"]).with_suffix(".run.json"), rec)
print(f"done in {time.time() - t_all:.1f} s")
