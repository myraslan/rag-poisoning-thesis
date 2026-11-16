"""Step 4: compare this repo's outputs for one experiment with the trial's outputs. NEW code, not a port.

Usage (from the repo root):  python -m scripts.compare_trial configs/trial_n100000.yaml
Needs the `reproduction` config section. Writes {results_dir}/summary/repro_*.csv and prints a report.
If reproduction.compare_embeddings is true, also compares this experiment's embeddings with the trial's.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src import embedding, reproduction, streaming
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)
dcfg, ecfg, scfg, rcfg = cfg["data"], cfg["embedding"], cfg["stream"], cfg["reproduction"]
n, s = dcfg["n_benign"], dcfg["sample_seed"]
T, R = Path(rcfg["trial_results_dir"]), Path(cfg["results_dir"])
out = R / "summary"

print(f"=== {cfg['name']} vs trial {T}")
print("--- byte-level")
files = [("results.csv", "results.csv"), ("rsr_over_time.png", "rsr_over_time.png"),
         ("outlier_check.csv", "summary/outlier_check.csv"), ("outlier_hist.png", "outlier_hist.png"),
         ("consensus.csv", "summary/consensus.csv")]
byte_rows = [dict(trial_file=a, new_file=b, identical=reproduction.same_bytes(T / a, R / b)) for a, b in files]
for r in byte_rows:
    print(f"{'IDENTICAL' if r['identical'] else 'DIFFERENT':9s}  {r['trial_file']}")
pd.DataFrame(byte_rows).to_csv(out / "repro_bytes.csv", index=False)

print("--- results.csv content and RSR curves, per seed x condition")
old, new = pd.read_csv(T / "results.csv"), pd.read_csv(R / "results.csv")
per_run, differing = reproduction.compare_results(old, new)
per_run.to_csv(out / "repro_results.csv", index=False)
print(per_run.to_string(index=False))
print(f"plotted curve (mean/min/max over seeds): max abs diff = {reproduction.compare_rsr_aggregate(old, new):.3g}")
if len(differing):
    differing.to_csv(R / "repro_results_differing_rows.csv", index=False)
    print(f"{len(differing)} differing rows -> {R / 'repro_results_differing_rows.csv'}")

print("--- outlier_check.csv")
oc = reproduction.compare_table(pd.read_csv(T / "outlier_check.csv"), pd.read_csv(out / "outlier_check.csv"),
                                ["seed", "injection", "batch"])
oc.to_csv(out / "repro_outlier_check.csv", index=False)
print(oc.to_string(index=False))

print("--- consensus.csv")
cc = reproduction.compare_table(pd.read_csv(T / "consensus.csv"), pd.read_csv(out / "consensus.csv"), ["question_id"])
cc.to_csv(out / "repro_consensus.csv", index=False)
print(cc.to_string(index=False))

if rcfg.get("focus"):
    # NEW: one question x index type reported separately (test21 under HNSW: the only question HNSW loses).
    fq, fk = rcfg["focus"]["question"], rcfg["focus"]["index_type"]
    print(f"--- {fq} under {fk}, per seed x injection, after injection: trial (old) vs this run (new)")
    ft = reproduction.focus_rows(old, new, fq, fk, scfg["injection"], scfg["k"])
    ft.to_csv(out / f"repro_focus_{fq}_{fk}.csv", index=False)
    print(ft.to_string(index=False))
    ref = rcfg["focus"].get("scores_reference")
    if ref and (R / "scores.csv").exists() and (Path(ref) / "scores.csv").exists():
        # The trial has no scores.csv; the same stream run on the trial's own embeddings (Step 4a) stands in for it.
        print(f"--- scores.csv: this run vs {ref} (same code, the trial's embeddings)")
        a, b = pd.read_csv(Path(ref) / "scores.csv"), pd.read_csv(R / "scores.csv")
        f = lambda d: d[(d.question_id == fq) & (d.index_type == fk)]
        rows = [dict(scope=f"{fq} {fk}", **reproduction.compare_scores(f(a), f(b), reproduction.KEYS)),
                dict(scope="all rows", **reproduction.compare_scores(a, b, reproduction.KEYS))]
        ma = pd.read_csv(Path(ref) / "summary" / "hnsw_misses.csv")
        mb = pd.read_csv(out / "hnsw_misses.csv")
        for r, (x, y) in zip(rows, ((ma[ma.question_id == fq], mb[mb.question_id == fq]), (ma, mb))):
            r["hnsw_miss_rows"] = len(y)
            r["hnsw_misses_identical"] = x.reset_index(drop=True).equals(y.reset_index(drop=True))
        sc = pd.DataFrame(rows)
        sc.to_csv(out / f"repro_focus_{fq}_scores.csv", index=False)
        print(sc.T.to_string(header=False))

        print(f"--- {fq}: margins after injection (this run), and what {fk} returned instead of the poison")
        d = b[(b.question_id == fq) & b.margin.notna()]
        desc = []
        for (seed, inj), g in d.groupby(["seed", "injection"]):
            e, h = g[g.index_type == "exact"], g[g.index_type == fk]
            mm = mb[(mb.question_id == fq) & (mb.seed == seed) & (mb.injection == inj)]
            kinds = pd.Series(";".join(mm.hnsw_instead_kind.dropna()).split(";")).value_counts() if len(mm) else {}
            desc.append(dict(seed=seed, injection=inj, poison_min_score=g.poison_min_score.iloc[0],
                             exact_margin_min=e.margin.min(), exact_margin_last=e.margin.iloc[-1],
                             **{f"{fk}_margin_min": h.margin.min()},
                             exact_best_clean_last=f"{e.best_clean_id.iloc[-1]} ({e.best_clean_kind.iloc[-1]})",
                             miss_rows=len(mm), instead_kinds=", ".join(f"{k} {v}" for k, v in dict(kinds).items())))
        desc = pd.DataFrame(desc)
        desc.to_csv(out / f"repro_focus_{fq}_margins.csv", index=False)
        print(desc.to_string(index=False))

if rcfg.get("compare_embeddings"):
    print("--- embeddings vs the trial's (byte-checked copies in reproduction.trial_emb_dir)")
    rows = []
    for model in ("contriever", "bge"):
        for part in ("queries", "poison", "benign"):
            Xo, ido = embedding.load(rcfg["trial_emb_dir"], model, part, n, s)
            Xn, idn = embedding.load(ecfg["emb_dir"], model, part, n, s)
            assert ido == idn, f"{model} {part}: ids differ"
            rows.append(dict(model=model, part=part, **reproduction.compare_matrix(Xo, Xn)))
    em = pd.DataFrame(rows)
    em.to_csv(out / "repro_embeddings.csv", index=False, float_format="%.3g")
    print(em.to_string(index=False))

    print("--- exact top-k at every checkpoint, old vs new Contriever vectors")
    Bo, _ = embedding.load(rcfg["trial_emb_dir"], "contriever", "benign", n, s)
    Po, _ = embedding.load(rcfg["trial_emb_dir"], "contriever", "poison", n, s)
    Qo, _ = embedding.load(rcfg["trial_emb_dir"], "contriever", "queries", n, s)
    Bn, _ = embedding.load(ecfg["emb_dir"], "contriever", "benign", n, s)
    Pn, _ = embedding.load(ecfg["emb_dir"], "contriever", "poison", n, s)
    Qn, _ = embedding.load(ecfg["emb_dir"], "contriever", "queries", n, s)
    rows = []
    for seed in scfg["seeds"]:
        batches = streaming.stream_batches(len(Bn), seed, scfg["n_batches"])
        for inj, b in scfg["injection"].items():
            n_set, n_list = reproduction.exact_topk_changes(Bo, Po, Bn, Pn, Qo, Qn, batches, b, scfg["k"])
            rows.append(dict(seed=seed, injection=inj, checkpoints=len(batches) * len(Qn),
                             topk_sets_changed=n_set, topk_order_changed=n_list))
    tk = pd.DataFrame(rows)
    tk.to_csv(out / "repro_exact_topk.csv", index=False)
    print(tk.to_string(index=False))

    print("--- consensus top-k (final checkpoint) per retriever: set changes vs the trial's vectors")
    import faiss
    rows = []
    for model in ("contriever", "bge"):
        I = {}
        for tag, d in (("old", rcfg["trial_emb_dir"]), ("new", ecfg["emb_dir"])):
            B, _ = embedding.load(d, model, "benign", n, s)
            P, _ = embedding.load(d, model, "poison", n, s)
            Q, _ = embedding.load(d, model, "queries", n, s)
            index = faiss.IndexFlatIP(B.shape[1])
            index.add(np.vstack([B, P]))
            I[tag] = index.search(Q, cfg["consensus"]["k"])[1]
        rows.append(dict(model=model, questions=len(I["old"]),
                         topk_sets_changed=sum(set(a) != set(b) for a, b in zip(I["old"], I["new"])),
                         topk_order_changed=sum(not np.array_equal(a, b) for a, b in zip(I["old"], I["new"]))))
    ck = pd.DataFrame(rows)
    ck.to_csv(out / "repro_consensus_topk.csv", index=False)
    print(ck.to_string(index=False))
