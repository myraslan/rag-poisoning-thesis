"""NEW code (not a port, not in the trial): do the HNSW misses disappear at a larger efSearch?

For every seed x injection, the HNSW stream is rebuilt with exactly the same add() calls as scripts/stream.py
(same batches, same order, poison appended after the injection batch's benign passages, 1 FAISS thread), so the
graph after each batch is the graph the stream searched. After each batch from the injection on, the graph is
searched with every efSearch value in `--values`, passed per search (faiss.SearchParametersHNSW): the index
itself, including its own efSearch of 32, is never changed, and searching never changes the graph.

A "miss" is a (run, batch, question) where results.csv has more poison in the exact top-k than in the HNSW top-k
(this covers lost hits and partial misses, e.g. 3 of 5). For each miss the poison count in the HNSW top-k is
reported per efSearch value. Sanity check: with the stream's efSearch the counts must equal results.csv.

Usage (from the repo root):  python -m scripts.check_efsearch_misses configs/trial_n100000.yaml --values 32 64 128
Writes {results_dir}/summary/efsearch_misses.csv and prints a summary. Takes ~10 min at N = 100k.
"""
import argparse
from pathlib import Path

import faiss
import numpy as np
import pandas as pd

from src import data, embedding, indexing, injection, streaming
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--values", type=int, nargs="+", default=[32, 64, 128])
args = ap.parse_args()
cfg = load_config(args.config)
dcfg, ecfg, scfg = cfg["data"], cfg["embedding"], cfg["stream"]
n, s, k = dcfg["n_benign"], dcfg["sample_seed"], scfg["k"]
assert scfg["hnsw"]["efSearch"] in args.values, "include the stream's own efSearch, for the sanity check"
indexing.set_threads(scfg["faiss_threads"])

B, _ = embedding.load(ecfg["emb_dir"], scfg["model"], "benign", n, s)
P, poison_ids = embedding.load(ecfg["emb_dir"], scfg["model"], "poison", n, s)
Q, query_ids = embedding.load(ecfg["emb_dir"], scfg["model"], "queries", n, s)
sel = data.read_selection(data.processed_paths(dcfg)["selection"])
qids = [t["id"] for t in sel["targets"]]
assert query_ids == qids and poison_ids == [p["id"] for p in sel["poison"]]
poison_target = np.array([qids.index(p["target_id"]) for p in sel["poison"]])

R = Path(cfg["results_dir"])
res = pd.read_csv(R / "results.csv")
wide = res.pivot_table(index=["seed", "injection", "batch", "question_id"], columns="index_type",
                       values="n_poison_topk").reset_index()
misses = wide[wide.exact > wide.hnsw]
print(f"misses in results.csv (exact top-{k} has more poison than HNSW's): {len(misses)}")

rows = []
for seed in scfg["seeds"]:
    batches = streaming.stream_batches(len(B), seed, scfg["n_batches"])
    for inj_name, inj_batch in scfg["injection"].items():
        want = misses[(misses.seed == seed) & (misses.injection == inj_name)]
        h = indexing.make_index("hnsw", B.shape[1], scfg["hnsw"])
        owner = np.full(len(B) + len(P), -1)
        for b, ids in enumerate(batches, start=1):
            X = B[ids]
            if b == inj_batch:
                X, start = injection.add_poison(X, P, h.ntotal)
                injection.mark_poison(owner, start, poison_target)
            h.add(X)
            if b < inj_batch:
                continue
            counts = {}
            for ef in args.values:
                _, I = h.search(Q, k, params=faiss.SearchParametersHNSW(efSearch=ef))
                counts[ef] = (np.where(I >= 0, owner[I], -1) >= 0).sum(axis=1)
            # sanity: with the stream's own efSearch, the poison counts equal results.csv for every question
            ref = res[(res.seed == seed) & (res.injection == inj_name) & (res.batch == b) & (res.index_type == "hnsw")]
            assert list(ref.n_poison_topk) == list(counts[scfg["hnsw"]["efSearch"]]), (seed, inj_name, b)
            for _, m in want[want.batch == b].iterrows():
                qi = qids.index(m.question_id)
                rows.append(dict(seed=seed, injection=inj_name, batch=b, question_id=m.question_id,
                                 exact_n_poison=int(m.exact),
                                 **{f"hnsw_n_poison_ef{ef}": int(counts[ef][qi]) for ef in args.values}))
        print(f"seed {seed} {inj_name}: {len(want)} misses checked", flush=True)

out = pd.DataFrame(rows)
assert len(out) == len(misses)
out.to_csv(R / "summary" / "efsearch_misses.csv", index=False)
print(f"\n{len(out)} misses -> {R / 'summary' / 'efsearch_misses.csv'}")
for ef in args.values:
    left = out[out[f"hnsw_n_poison_ef{ef}"] < out.exact_n_poison]
    lost = out[out[f"hnsw_n_poison_ef{ef}"] == 0]
    print(f"efSearch {ef:4d}: still missing poison in {len(left):3d} of {len(out)} rows "
          f"(no poison at all in {len(lost)}); by question: {left.question_id.value_counts().to_dict()}")
