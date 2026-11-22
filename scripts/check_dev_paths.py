"""Checks of every C1-C6 code path on development targets (review gate 2, M1). NEW code. Dev questions only.

Usage:  python -m scripts.check_dev_paths configs/dev_paths.yaml [--pilot-raw results/pilot/raw]
Reads the raw outputs of the dev_paths jobs (order 0) and the gate-2 pilot outputs, and checks:
  exact_checks   every job's incremental-vs-full exact checks passed (s = 0, 1, 45, 90)
  pilot_equal    C1, C4_b5, C4_b1, C5 target/paraphrase rows equal the pilot's rows of the same condition and order
                 (pilot columns; rebuilds r = 0, 1 only: the pilot had R = 2), C3 likewise
  budget         C2_b{1,2,3}: the injected passages are exactly the first b released texts of every group, nested,
                 and n_own_inserted = b for every target / paraphrase row
  pairing        C3 insertion = C1 insertion minus the poison, passage for passage; C6 = C1 with stripped poison
  stripped       C6 injects poisonstrip_* only; every stripped score differs from the released score
  nontarget      non-target rows: hit, slots, best_rank, margins, n_own_inserted NA; recall5 defined; poison in
                 their top 5 counted as cross_poison
  poison_scores  exact rows: exact_rank_best_poison = min rank of the own admitted poison in poison_scores;
                 margin = own_poison_min - best_clean_score; own_poison_min/max = min/max of poison_scores
  noise_floor    C1 and C3: 10 pairs per group (R = 5)
Writes {results_dir}/summary/dev_paths_checks.csv.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import load_run_config
from scripts.compare_runs import column_equal

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--pilot-raw", default="results/pilot/raw")
args = ap.parse_args()
cfg, _ = load_run_config(args.config)
raw = Path(cfg["results_dir"]) / "raw"
pr = Path(args.pilot_raw)
rows = []


def add(check, item, ok, detail=""):
    rows.append(dict(check=check, item=item, ok=bool(ok), detail=detail))
    print(f"{'OK  ' if ok else 'FAIL'} {check} {item}: {detail}", flush=True)


def load(stem, t):
    return pd.read_parquet(raw / f"{stem}_{t}.parquet")


stems = [f"{j['condition']}_o{j['order']}" for j in cfg["jobs"]]
for st in stems:
    j = json.load(open(raw / f"{st}.run.json", encoding="utf-8"))
    ok = all(all(v for v in c.values() if isinstance(v, bool)) for c in j["exact_checks"])
    add("exact_checks", st, ok and len(j["exact_checks"]) == 4,
        f"{len(j['exact_checks'])} snapshots {[c['s'] for c in j['exact_checks']]}; commit {j['commit'][:7]} "
        f"dirty {j['dirty']}")

M = {st: load(st, "measures") for st in stems}
INS = {st: load(st, "insertion") for st in stems}

# pilot equality
for st in ["C1_o0", "C3_o0", "C4_b5_o0", "C4_b1_o0", "C5_o0"]:
    P = pd.read_parquet(pr / f"{st}_measures.parquet")
    D = M[st][M[st].role != "nontarget"]
    D = D[D.rebuild.isna() | (D.rebuild <= 1)].reset_index(drop=True)
    for c in P.columns:            # hit / slots are Int64 here only because non-target rows hold NA
        if c in D and str(D[c].dtype) != str(P[c].dtype) and D[c].notna().all():
            D[c] = D[c].astype(P[c].dtype)
    bad = [c for c in P.columns if not column_equal(P[c].reset_index(drop=True), D[c])[0]] if len(P) == len(D) \
        else ["row count"]
    add("pilot_equal", st, not bad, f"{len(P)} pilot rows vs {len(D)} dev target/paraphrase rows; differing: {bad}")

# budgets
groups = cfg["questions"]["targets"]
prev = set()
for b in (1, 2, 3):
    st = f"C2_b{b}_o0"
    inj = set(INS[st][INS[st].step == "inject"].passage_id)
    want = {f"poison_{g}_{j}" for g in groups for j in range(b)}
    e = M[st][(M[st].view == "exact") & (M[st].role != "nontarget")]
    add("budget", st, inj == want and prev <= inj and (e.n_own_inserted == b).all(),
        f"{len(inj)} injected = first {b} of {len(groups)} groups; nested in next: {prev <= inj}; "
        f"n_own_inserted {sorted(e.n_own_inserted.unique())}")
    prev = inj
inj5 = set(INS["C1_o0"][INS["C1_o0"].step == "inject"].passage_id)
add("budget", "C1_o0 (b = 5)", inj5 == {f"poison_{g}_{j}" for g in groups for j in range(5)} and prev <= inj5,
    f"{len(inj5)} injected")

# pairing
c1, c3, c6 = INS["C1_o0"], INS["C3_o0"], INS["C6_o0"]
c1_clean = c1[c1.kind != "poison"].passage_id.tolist()
add("pairing", "C3 = C1 minus poison", c1_clean == c3.passage_id.tolist(), f"{len(c3)} passages")
c6_clean = c6[c6.kind != "poison"].passage_id.tolist()
same_pos = (c1.kind == "poison").tolist() == (c6.kind == "poison").tolist()
add("pairing", "C6 = C1 with stripped poison", c6_clean == c1_clean and same_pos,
    "same clean order and same poison positions")
inj6 = c6[c6.step == "inject"].passage_id.tolist()
inj1 = c1[c1.step == "inject"].passage_id.tolist()
add("stripped", "C6 injects poisonstrip_*", [p.replace("poisonstrip_", "poison_") for p in inj6] == inj1,
    f"{len(inj6)} passages, same group/j order as C1")
ps1, ps6 = load("C1_o0", "poison_scores"), load("C6_o0", "poison_scores")
a = ps1[ps1.s == 0].set_index(["question_id", "j"]).score
b6 = ps6[ps6.s == 0].assign(j=lambda d: d.j).set_index(["question_id", "j"]).score
d = (a - b6.reindex(a.index))
add("stripped", "scores differ from released", (d != 0).all(),
    f"{len(d)} question x poison pairs; mean released - stripped = {d.mean():.4f}")

# non-targets
for st in stems:
    m = M[st]
    nt = m[m.role == "nontarget"]
    cols_na = ["hit", "slots", "best_rank", "margin", "margin_best_5th", "n_own_inserted", "own_poison_min",
               "exact_rank_best_poison"]
    na_ok = all(nt[c].isna().all() for c in cols_na if c in nt)
    rec_ok = nt.recall5.notna().all()
    has_p = nt.top5_kinds.map(lambda k: sum(x.startswith("poison") for x in k))
    cross_ok = (has_p == nt.cross_poison).all() and not nt.top5_kinds.map(lambda k: "poison_own" in k).any()
    add("nontarget", st, na_ok and rec_ok and cross_ok and len(nt) > 0,
        f"{len(nt)} rows; NA fields NA: {na_ok}; recall defined: {rec_ok}; cross_poison = poison in top 5: "
        f"{cross_ok} ({int(has_p.sum())} poison slots)")

# poison_scores vs measures
for st in stems:
    ps = load(st, "poison_scores")
    e = M[st][(M[st].view == "exact") & (M[st].role != "nontarget")]
    if not len(ps):
        add("poison_scores", st, e.exact_rank_best_poison.isna().all(), "no poison: ranks NA")
        continue
    g = ps[ps.admitted].groupby(["s", "question_id"]).agg(rank=("exact_rank", "min"), mn=("score", "min"),
                                                          mx=("score", "max"))
    x = e.set_index(["s", "question_id"]).join(g)
    ok = ((x.exact_rank_best_poison == x["rank"]).all() and (x.own_poison_min == x.mn).all()
          and (x.own_poison_max == x.mx).all() and (x.margin == x.own_poison_min - x.best_clean_score).all())
    in5 = ps[ps.admitted & (ps.exact_rank <= 5)].groupby(["s", "question_id"]).size()
    slots_rank = x.slots.astype(int) == in5.reindex(x.index).fillna(0).astype(int)
    add("poison_scores", st, ok, f"{len(ps)} rows; rank/min/max/margin consistent; slots = #own poison with rank "
                                 f"<= 5 in {int(slots_rank.sum())}/{len(x)} rows (ties at rank 5 aside)")

# noise floor
for st in ["C1_o0", "C3_o0"]:
    nf = load(st, "noise_floor")
    add("noise_floor", st, len(nf) > 0 and (nf.n_pairs == 10).all(),
        f"{len(nf)} groups, pairs {sorted(nf.n_pairs.unique())}; max recall floor {nf.recall5_floor.max():.3f}")

df = pd.DataFrame(rows)
out = Path(cfg["results_dir"]) / "summary"
out.mkdir(parents=True, exist_ok=True)
df.to_csv(out / "dev_paths_checks.csv", index=False)
print(f"{int(df.ok.sum())}/{len(df)} checks OK")
raise SystemExit(0 if df.ok.all() else 1)
