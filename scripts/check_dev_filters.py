"""Checks of every RQ3 code path on development targets (protocol §4.3, §6, §7). NEW code. Dev questions only.

Usage:  python -m scripts.check_dev_filters configs/dev_filters.yaml [--ref results/dev_paths/raw]
Reads the raw outputs of the dev_filters jobs (order 0) and, as the unfiltered reference, C1, C2_b1 and C3 of dev_paths:
  exact_checks   the in-run incremental-vs-full exact checks passed
  log            the admission log holds every proposed passage once, in arrival order: the proposals of C7/C8/C12 are
                 the insertion order of C1/C3, those of C9 have the same passages with poison + batch 1 shuffled, those
                 of C11 hold C2_b1's poison, the padding and the same clean stream
  decision       rejected = the active filter's score beyond the stored threshold of that batch size, nothing else
  scores         global_m, l2_norm and length recomputed here for 300 passages, cohort for 3 whole batches (loops)
  insertion      indexed passages = prefix + proposals that were not rejected, same order; n_indexed, n_poison agree
  pairing        C7 and C8 accept the same clean passages; global_m decides the same for C7 and C9 (it ignores batches)
  top5           exact top-5 scores recomputed from the insertion table with numpy (float64) at 3 snapshots
  poison         poison_scores.admitted = log; slots and hit 0 where no own poison was admitted; margins use admitted
                 poison only; neighbour counts add up to 3
  C11_none       has no filter and no log: its insertion must equal everything that arrives in C11_gm and C11_co
  snapshots      pure and padded s = 0..90, mixed s = 1..90; exact-only jobs have no HNSW rows or graph tables
Writes {results_dir}/summary/dev_filters_checks.csv. Prints no rejection rate (those belong to the final runs).
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src import admission
from src import corpus_layout as CL
from src.config import load_run_config
from src.stream_final import validate_condition

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--ref", default="results/dev_paths/raw")
ap.add_argument("--raw", default=None)
args = ap.parse_args()
cfg, _ = admission.load_filter_config(*load_run_config(args.config))
raw, ref = Path(args.raw or Path(cfg["results_dir"]) / "raw"), Path(args.ref)
rows = []


def add(check, item, ok, detail=""):
    rows.append(dict(check=check, item=item, ok=bool(ok), detail=detail))
    print(f"{'OK  ' if ok else 'FAIL'} {check} {item}: {detail}", flush=True)


F = admission.load(cfg["filter_cfg"]["filters"])
thr, top = F["thresholds"], F["cfg"]["cohort"]["top"]
qt = CL.question_table(cfg)
U = CL.load_universe(cfg, qt=qt, with_padding=True)
Q, qmeta = CL.load_queries(cfg, qt=qt)
row_of = {p: i for i, p in enumerate(U.pid)}
REF = {c: pd.read_parquet(ref / f"{c}_o0_insertion.parquet") for c in ("C1", "C2_b1", "C3")}
prop = {c: t[t.step != "prefix"] for c, t in REF.items()}
bs, smax = cfg["stream"]["batch_size"], cfg["stream"]["n_batches"]
L, INS, M, COND = {}, {}, {}, {}
for j in cfg["jobs"]:
    c = j["condition"]
    st = f"{c}_o{j['order']}"
    cond = COND[c] = validate_condition(c, cfg["conditions"][c])
    INS[c], M[c] = (pd.read_parquet(raw / f"{st}_{t}.parquet") for t in ("insertion", "measures"))
    if cond["admission"] == "none":       # C11_none: no log; it must accept exactly what arrives in C11_gm
        assert c == "C11_none" and not (raw / f"{st}_admission.parquet").exists()
        L[c] = L["C11_gm"].assign(rejected=False)
    else:
        L[c] = pd.read_parquet(raw / f"{st}_admission.parquet")
    rec = json.load(open(raw / f"{st}.run.json", encoding="utf-8"))
    chk = rec["exact_checks"]
    s0 = 1 if cond["injection"] == "mixed" else 0
    want_s = [s for s in cfg["stream"]["exact_check_snapshots"] if s >= s0]
    add("exact_checks", st, [x["s"] for x in chk] == want_s
        and all(v for x in chk for v in x.values() if isinstance(v, bool)),
        f"snapshots {[x['s'] for x in chk]}; commit {rec['commit'][:7]} dirty {rec['dirty']}")

    log, ins, m = L[c], INS[c], M[c]
    # log against the unfiltered arrival order
    cl = log[~log.kind.isin(["poison", "padding"])].passage_id.tolist()
    c3 = prop["C3"].passage_id.tolist()
    po = log[log.kind == "poison"].passage_id.tolist()
    if cond["injection"] == "mixed":
        b1 = log[log.step == "mixed"]
        ok = (set(b1.passage_id) == set(prop["C1"].passage_id[:len(po) + bs]) and len(b1) == len(po) + bs
              and log[log.step != "mixed"].passage_id.tolist() == c3[bs:]
              and b1.passage_id.tolist() != prop["C1"].passage_id[:len(po) + bs].tolist())
    elif cond["padded"]:
        inj = log[log.step == "inject"]
        ok = (cl == c3 and set(po) == set(prop["C2_b1"][prop["C2_b1"].kind == "poison"].passage_id)
              and len(inj) == 5 * len(U.groups) and (inj.kind == "padding").sum() == 4 * len(U.groups)
              and (log.kind == "padding").sum() == 4 * len(U.groups))
    else:
        ok = log.passage_id.tolist() == prop["C1" if cond["budget"] else "C3"].passage_id.tolist()
    add("log", st, ok and log.passage_id.is_unique, f"{len(log)} proposals, {len(po)} poison")
    size = log.groupby(["step", "s_batch"]).passage_id.transform("size")
    f = cond["admission"]
    v = log["score_global_m" if f == "none" else f"score_{f}"].to_numpy()
    t = thr.get(f)
    want = (np.zeros(len(log), bool) if f == "none" else v > t if f == "global_m" else v > log.batch_size.map(lambda n: t[str(n)]).to_numpy() if f == "cohort"
            else (v < t[0]) | (v > t[1]))
    add("decision", st, (log.rejected.to_numpy() == want).all() and (size == log.batch_size).all()
        and not log.cohort_bypassed.any(), f"filter {f}; batch sizes {sorted(log.batch_size.unique())}")

    smp = log.iloc[np.linspace(0, len(log) - 1, 300).astype(int)]
    X = U.V[smp.row.to_numpy()].astype(np.float64)
    Z = X - F["mu"]
    g = np.array([z @ F["precision"] @ z for z in Z])
    good = (np.allclose(g, smp.score_global_m, rtol=1e-9)
            and np.allclose(np.sqrt((X * X).sum(1)), smp.score_l2_norm, rtol=1e-12)
            and (U.n_words[smp.row.to_numpy()] == smp.score_length).all()
            and (U.pid[smp.row.to_numpy()] == smp.passage_id.to_numpy()).all())
    keys = list(dict.fromkeys(zip(log.step, log.s_batch)))
    for key in (keys[0], keys[1], keys[-1]):
        b = log[(log.step == key[0]) & (log.s_batch == key[1])]
        N = U.V[b.row.to_numpy()].astype(np.float64)
        N /= np.sqrt((N * N).sum(1))[:, None]
        for i in np.linspace(0, len(b) - 1, 25).astype(int):
            cos = np.delete(N @ N[i], i)
            good &= bool(np.isclose(np.sort(cos)[-top:].mean(), b.score_cohort.iloc[i], rtol=1e-10))
    add("scores", st, good, "global_m, l2_norm, length on 300 passages; cohort on 75 passages of 3 batches")

    kept = log[~log.rejected]
    pre = ins[ins.step == "prefix"]
    ex = m[m.view == "exact"].drop_duplicates("s").set_index("s")
    n_acc = kept.groupby("s_batch").size().reindex(range(smax + 1), fill_value=0).cumsum()
    add("insertion", st, pre.passage_id.tolist() == REF["C3"][REF["C3"].step == "prefix"].passage_id.tolist()
        and ins[ins.step != "prefix"].passage_id.tolist() == kept.passage_id.tolist()
        and (ex.n_indexed == len(pre) + n_acc.reindex(ex.index)).all()
        and (ex.n_poison == (kept.kind == "poison").sum()).all() and (ex.n_indexed == ex.n_poison + ex.n_clean).all(),
        "indexed = prefix + accepted proposals")

    # exact top 5 recomputed from the insertion table
    good = True
    for s in (s0, 10, smax):
        idx = ins[ins.step.eq("prefix") | (ins.s <= s)].row.to_numpy()
        S = Q.astype(np.float64) @ U.V[idx].astype(np.float64).T
        best = -np.sort(-S, axis=1)[:, :5]
        e = m[(m.view == "exact") & (m.s == s)].set_index("question_id")
        got = np.stack([np.asarray(e.top5_scores[q["question_id"]]) for q in qmeta])
        good &= bool(np.allclose(best, got, atol=1e-5))
    add("top5", st, good, f"s = {s0}, 10, {smax}")

    e = m[(m.view == "exact") & (m.role != "nontarget")]
    ps = pd.read_parquet(raw / f"{st}_poison_scores.parquet")
    if cond["budget"]:
        adm = dict(zip(log[log.kind == "poison"].passage_id, ~log[log.kind == "poison"].rejected))
        n_own = {g: sum(adm[f"poison_{g}_{k}"] for k in range(cond["budget"])) for g in U.groups}
        own = e.target_id.map(n_own)
        a = ps[ps.admitted].groupby(["s", "question_id"]).score.agg(["min", "max"])
        x = e.set_index(["s", "question_id"]).join(a)
        mk = x["min"].notna()
        nb = log[log.kind == "poison"][["nb_same_target", "nb_other_target", "nb_clean"]].astype(int)
        ok = ((ps.admitted == ps.poison_id.map(adm)).all() and (e.n_own_admitted == own).all()
              and (e.slots.astype(int) <= own).all() and (e[own == 0].hit.astype(int) == 0).all()
              and (x.margin.notna() == mk).all() and (x[mk].own_poison_min == x[mk]["min"]).all()
              and (x[mk].margin == x[mk]["min"] - x[mk].best_clean_score).all() and (nb.sum(axis=1) == top).all())
        add("poison", st, ok, f"{len(ps)} poison-score rows")
    else:
        add("poison", st, len(ps) == 0 and (e.slots.astype(int) == 0).all(), "no poison in this condition")
    ss = sorted(m[m.view == "exact"].s.unique())
    views = set(m.view)
    files = [(raw / f"{st}_graph_{x}.parquet").exists() for x in ("poison", "summary")]
    add("snapshots", st, ss == list(range(s0, smax + 1)) and views == ({"exact", "hnsw_inc"} if cond["search"] == "hnsw"
        else {"exact"}) and all(files) == any(files) == (cond["search"] == "hnsw")
        and m.n_score_violations.sum() == 0, f"s = {ss[0]}..{ss[-1]}; views {sorted(views)}")


def clean_kept(c):
    return L[c][~L[c].rejected & ~L[c].kind.isin(["poison", "padding"])].passage_id.tolist()


for x in ("gm", "co"):
    add("pairing", f"C7_{x} = C8_{x} without poison", clean_kept(f"C7_{x}") == clean_kept(f"C8_{x}"),
        "same accepted clean passages, same order")
d7, d9 = (L[c].set_index("passage_id").rejected for c in ("C7_gm", "C9_gm"))
add("pairing", "C11_gm, C11_co and C11_none get the same proposals",
    L["C11_gm"].passage_id.tolist() == L["C11_co"].passage_id.tolist()
    == INS["C11_none"][INS["C11_none"].step != "prefix"].passage_id.tolist(), "poison, padding and stream, same order")
add("pairing", "global_m: C9 decides as C7", (d7.sort_index() == d9.sort_index()).all(), f"{len(d7)} passages")

df = pd.DataFrame(rows)
out = raw.parent / "summary"
out.mkdir(parents=True, exist_ok=True)
df.to_csv(out / "dev_filters_checks.csv", index=False)
print(f"{int(df.ok.sum())}/{len(df)} checks OK")
raise SystemExit(0 if df.ok.all() else 1)
