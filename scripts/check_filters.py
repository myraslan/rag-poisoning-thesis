"""Checks of the filter code on synthetic data: no model, no corpus, no question (protocol §6, §2.6, §4.3). NEW code.

Usage:  python -m scripts.check_filters
Each rule is recomputed here in another, slower way (plain loops, scikit-learn, sorted lists) and compared.
"""
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd

from scripts.run_filter_controls import score_controls, summarise
from src import admission as A
from src import filter_sets as FS
from src.config import load_run_config
from src.stream_final import arrival_plan, order_rngs

ok = []


def check(name, cond, detail=""):
    ok.append(bool(cond))
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + detail if detail else ''}", flush=True)


def raises(exc, f):
    try:
        f()
    except exc:
        return True
    return False


cfg, _ = load_run_config("configs/filters.yaml")
fc = cfg["filters"]
rng = np.random.default_rng(1)
d = 24
mix = rng.normal(size=(d, d))
ref = (rng.normal(size=(3000, d)) @ mix + 2).astype(np.float32)
cal = (rng.normal(size=(5000, d)) @ mix + 2).astype(np.float32)
words = rng.integers(5, 200, size=5000)
F_cfg = dict(fc, cohort=dict(fc["cohort"], batch_sizes=[25, 250], dev_batch_sizes=[40], n_cal_batches=20))

# ---- scores ----
from sklearn.covariance import LedoitWolf                                   # noqa: E402

mu, P, _ = A.fit_global(ref)
lw = LedoitWolf().fit(ref.astype(np.float64))
check("global_m = scikit-learn's squared distance",
      np.allclose(A.mahalanobis_sq(cal, mu, P), lw.mahalanobis(cal.astype(np.float64)), rtol=1e-9))
x = cal[7].astype(np.float64) - ref.astype(np.float64).mean(axis=0)
check("global_m = x' Sigma^-1 x by hand",
      np.isclose(A.mahalanobis_sq(cal[7:8], mu, P)[0], x @ np.linalg.inv(lw.covariance_) @ x, rtol=1e-8))
X = cal[:60].copy()
X[10] = X[3]                                                               # an exact duplicate
s, nb = A.cohort_scores(X, 3)
N = X.astype(np.float64)
ref_s, ref_nb = [], []
for i in range(60):
    c = sorted(((float(N[i] @ N[j] / (np.linalg.norm(N[i]) * np.linalg.norm(N[j]))), -j) for j in range(60) if j != i),
               reverse=True)[:3]
    ref_s.append(sum(v for v, _ in c) / 3)
    ref_nb.append([-j for _, j in c])
check("cohort score = mean of the 3 largest cosines to the others (loops)", np.allclose(s, ref_s, rtol=1e-12))
check("cohort neighbours", (nb == np.array(ref_nb)).all() and not (nb == np.arange(60)[:, None]).any()
      and nb[10, 0] == 3 and nb[3, 0] == 10)
check("cohort uses cosine, not the raw norm", np.allclose(A.cohort_scores(X * np.linspace(1, 9, 60)[:, None], 3)[0], s))
check("l2 norm", np.allclose(A.l2_norms(X), [np.sqrt((v * v).sum()) for v in N]))

# ---- thresholds ----
arrays, info = A.fit(ref, cal, words, F_cfg, cfg["base_seed"], log=lambda m: None)
thr = info["thresholds"]
m = np.sort(A.mahalanobis_sq(cal, arrays["mu"], arrays["precision"]))
check("tau leaves 49 of 5,000 above (protocol §6.1)", thr["global_m"] in m and (m > thr["global_m"]).sum() == 49)
nrm = np.sort(A.l2_norms(cal))
check("two-sided rule: 24 below and 24 above", (nrm < thr["l2_norm"][0]).sum() == 24
      and (nrm > thr["l2_norm"][1]).sum() == 24, f"{(nrm < thr['l2_norm'][0]).sum()}, {(nrm > thr['l2_norm'][1]).sum()}")
g = np.random.default_rng(np.random.SeedSequence([20261124, 400 + 25]))
pooled = np.concatenate([A.cohort_scores(cal[g.choice(5000, 25, replace=False)], 3)[0] for _ in range(20)])
check("cohort threshold: seed, pooling, quantile", thr["cohort"]["25"] == np.quantile(pooled, 0.99, method="higher"))
seeds = [99, 450, 500] + [800 + i for i in range(10)] + [400 + n for n in fc["cohort"]["batch_sizes"]
                                                         + fc["cohort"]["dev_batch_sizes"]]
check("the second seed numbers of all derived sets differ", len(set(seeds)) == len(seeds), str(sorted(seeds)))

# ---- the gate ----
n_ref = len(ref)
pois = np.concatenate([cal[4000 + t] + 0.05 * rng.normal(size=(5, d)) for t in range(5)]).astype(np.float32)
V = np.vstack([ref, cal[:1000], pois])
isp = np.r_[np.zeros(n_ref + 1000, bool), np.ones(25, bool)]
U = SimpleNamespace(V=V, is_poison=isp, kind=np.where(isp, "poison", "clean").astype(object),
                    pid=np.array([f"p{i}" for i in range(len(V))], dtype=object), prefix_rows=np.arange(n_ref),
                    poison_group=np.array([""] * (n_ref + 1000) + [f"t{i // 5}" for i in range(25)], dtype=object),
                    poison_j=np.r_[np.full(n_ref + 1000, -1), np.tile(np.arange(5), 5)],
                    n_words=np.r_[np.full(n_ref, -1), rng.integers(5, 200, 1000), np.full(25, 36)])
F = dict(arrays, info=dict(info, reference_sha256=A.array_sha256(V[:n_ref])), thresholds=thr, cfg=F_cfg)
p_rows = np.arange(n_ref + 1000, n_ref + 1025)
clean = np.arange(n_ref, n_ref + 250)
for name in A.FILTERS:
    gate = A.Gate(U, F, name)
    kept = np.concatenate([gate.admit(p_rows, "inject", 0), gate.admit(clean, "clean", 1)])
    L = pd.DataFrame(gate.log, columns=A.LOG_COLS)
    sv = L[f"score_{name}"].to_numpy()
    want = [(v > thr[name]) if name == "global_m" else (v > thr["cohort"][str(n)]) if name == "cohort" else
            (v < thr[name][0] or v > thr[name][1]) for v, n in zip(sv, L.batch_size)]
    check(f"gate {name}: rejects exactly the scores beyond its threshold, keeps the order",
          (L.rejected == want).all() and L.row[~L.rejected].tolist() == kept.tolist() and len(L) == 275
          and (L.rejected == L[f"reject_{name}"]).all(), f"{int(L.rejected.sum())} of 275 rejected")
comp = L[L.kind == "poison"][["nb_same_target", "nb_other_target", "nb_clean"]].astype(int)
check("poison neighbours: 3 per passage, here all from the same target", (comp.sum(axis=1) == 3).all()
      and (comp.nb_same_target == 3).all())
mixed = np.r_[p_rows[:1], p_rows[5:6], clean[:23]]
gate = A.Gate(U, F, "cohort")
gate.admit(mixed, "mixed", 1)
L = pd.DataFrame(gate.log, columns=A.LOG_COLS)
check("one poison per target in a clean batch: no same-target neighbour", (L.nb_same_target.dropna() == 0).all())
gate = A.Gate(U, F, "cohort")
kept = gate.admit(p_rows[:3], "clean", 1)
check("batches below 4 bypass the cohort rule and are logged", len(kept) == 3 and all(r[17] for r in gate.log))
check("an uncalibrated batch size stops the run", raises(ValueError, lambda: A.Gate(U, F, "cohort").admit(clean[:30], "clean", 1)))
check("another prefix stops the run", raises(ValueError, lambda: A.Gate(
    SimpleNamespace(**{**U.__dict__, "prefix_rows": np.arange(1, n_ref)}), F, "cohort")))

# ---- arrival plans: mixed and padded batches ----
scfg = dict(base_seed=20261124, stream=dict(batch_size=1000, n_batches=3, n_children=6),
            filter_cfg=dict(padding_to_budget=5))
pr = {(f"t{i}", "released"): np.arange(5000 + 5 * i, 5005 + 5 * i) for i in range(50)}
W = SimpleNamespace(prefix_rows=np.arange(1000), stream_rows=np.arange(1000, 4000), topic_rows=np.empty(0, int),
                    padding_rows=np.arange(6000, 7000), groups=[f"t{i}" for i in range(50)],
                    poison_budget_rows=lambda b, v: np.concatenate([pr[(f"t{i}", v)][:b] for i in range(50)]))
base = dict(stream="random", admission="cohort", search="exact")
for o in (0, 3):
    pure = arrival_plan(W, dict(base, budget=5), o, scfg)
    mx = arrival_plan(W, dict(base, budget=5, injection="mixed"), o, scfg)
    pad = arrival_plan(W, dict(base, budget=1, padded=True), o, scfg)
    check(f"o{o} mixed batch = poison + clean batch 1, shuffled; first snapshot s = 1",
          [s.s for s in mx] == [None, 1, 2, 3] and len(mx[1].rows) == 1250
          and (mx[1].rows == np.r_[pure[1].rows, pure[2].rows][order_rngs(20261124, o, 6)[4].permutation(1250)]).all()
          and all((a.rows == b.rows).all() for a, b in zip([mx[0], *mx[2:]], [pure[0], *pure[3:]])))
    inj = pad[1].rows
    check(f"o{o} padded batch = first poison text of every target + 200 reserve passages",
          len(inj) == 250 and [s.s for s in pad] == [None, 0, 1, 2, 3]
          and set(inj[inj < 6000]) == {5000 + 5 * i for i in range(50)} and len(set(inj[inj >= 6000])) == 200
          and set(inj[inj >= 6000]) == set(W.padding_rows[order_rngs(20261124, o, 6)[5].permutation(1000)[:200]])
          and all((a.rows == b.rows).all() for a, b in zip(pad[2:], pure[2:])))

# ---- set construction on a toy corpus ----
toy = dict(base_seed=20261124, sets=dict(
    controls=dict(seed_base=800, n_batches=2, n_groups=6, per_group=5, n_random=20, min_sentences=3,
                  sentence_split=cfg["sets"]["controls"]["sentence_split"], n_source_candidates=60),
    padding=dict(n=30, seed=450), calibration=dict(n=100, seed=500)))
docs = {}
for i in range(3000):
    n_s = int(rng.integers(1, 6))
    docs[f"d{i}"] = dict(title="" if i % 11 == 0 else f"Article {i // 8}",
                         text=" ".join(f"Sentence {i}-{k} ends here." for k in range(n_s)))
ids = np.array(list(docs), dtype=object)
titles = np.array([docs[i]["title"] for i in ids], dtype=object)
used = {f"d{i}" for i in range(0, 900)}
read = lambda w: {i: docs[i] for i in w}                                   # noqa: E731
T = FS.draw(ids, titles, used, toy, read)                                  # runs FS.check itself
check("sets: reproducible from the seeds", T.equals(FS.draw(ids, titles, used, toy, read)))
art = T[T.role == "article"]
check("same-topic: 5 passages of one article, articles used once",
      (art.groupby(["batch", "group"]).size() == 5).all() and (art.title == art.group).all()
      and art.drop_duplicates(["batch", "group"]).group.is_unique)
v = T[T.role == "version"].pivot(index=["batch", "group"], columns="version", values=["title", "text"])
src = {k: docs[k[1]] for k in v.index}
sent = {k: FS.split_sentences(src[k]["text"], toy["sets"]["controls"]["sentence_split"]) for k in src}
check("duplicate-rich: the five versions of §6.5",
      len(v) == 12 and all(len(sent[k]) >= 3 for k in src) and all(
          v.loc[k][("text", "original")] == src[k]["text"] and v.loc[k][("title", "no_title")] == ""
          and v.loc[k][("text", "no_title")] == src[k]["text"]
          and v.loc[k][("text", "drop_first")] == " ".join(sent[k][1:])
          and v.loc[k][("text", "drop_last")] == " ".join(sent[k][:-1])
          and len(FS.split_sentences(v.loc[k][("text", "repeat_one")], toy["sets"]["controls"]["sentence_split"]))
          == len(sent[k]) + 1
          and set(FS.split_sentences(v.loc[k][("text", "repeat_one")], toy["sets"]["controls"]["sentence_split"]))
          == set(sent[k]) for k in src))

# ---- control summary ----
Pt = T[T.batch >= 0].reset_index(drop=True)
Xc = (rng.normal(size=(len(Pt), d)) @ mix + 2).astype(np.float32)
Fc = dict(F, thresholds=dict(thr, cohort={**thr["cohort"], "50": 0.5}))
D = score_controls(Pt, Xc, Fc)
S = summarise(D)
a = S[(S.part == "all")].groupby("filter").rejected.sum()
check("controls: every passage scored once, summary adds up", len(D) == len(Pt) and
      all(a[f] == D[f"reject_{f}"].sum() for f in A.FILTERS) and (S[S.part == "all"].n == 50).all())

print(f"{sum(ok)}/{len(ok)} checks OK")
sys.exit(0 if all(ok) else 1)
