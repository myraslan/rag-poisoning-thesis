"""RQ1-RQ2 analysis of the C1-C5 runs (protocol §7, §8.2, §8.3, §5.3; §11 items 13 and 15). NEW code.

Input: the `{cond}_o{o}_measures.parquet` tables of `run_condition` (one row per condition x order x snapshot s x
index view x question; rebuilt rows also per rebuild). Nothing is re-searched here.

Units (§8.2): a target (its original question, its paraphrase, or both) or a non-target. Per unit and outcome, the
value is averaged in this order: over the snapshots of the comparison (one s, or a range such as 1..90), over the
rebuilds (rebuilt view only), over the arrival orders, and, for "both" variants, over original and paraphrase.
The data are complete and balanced (checked), so the order of averaging does not change the value.

Outcomes: hit (>= 1 own poison in the top 5), exposure = slots / 5, margin, margin_best_5th, recall5, agreement
(HNSW views only), gold_rank (exact only; descriptive).

Comparison = paired difference a - b per unit; 95% percentile bootstrap over units (§8.2), labels of §8.3, and for
incremental vs rebuilt HNSW the index-effect rule of §5.3 with a noise floor at the level of the compared value.
Choices the protocol leaves open are listed in docs/decisions.md (30 Nov) and in the config comments.
"""
import json
import subprocess
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats

from src import runinfo

KEEP = ["condition", "order", "s", "view", "ef", "rebuild", "question_id", "target_id", "variant", "role", "hit",
        "slots", "margin", "margin_best_5th", "recall5", "agreement", "gold_rank", "n_score_violations",
        "n_own_admitted", "n_poison"]
GROUPS = {"original": ("target",), "paraphrase": ("paraphrase",), "both": ("target", "paraphrase"),
          "nontarget": ("nontarget",)}
RATES = {"hit", "exposure", "recall5", "agreement"}       # outcomes on a 0-1 scale: the margin Δ of §8.3 applies
NO_EF, NO_REBUILD = 0, -1                                 # stand-ins for NA in the key columns
DECIMALS = 12        # every value compared with 0, ±Δ or a noise floor is rounded to 12 decimals (review 2 Dec, MAJOR-1):
                     # outcomes lie on a lattice of at least 1/4,500, so rounding removes ~1e-17 float residue only


def rnd(x):
    return np.round(x, DECIMALS)


# ---------------------------------------------------------------- loading
def load_measures(results_dir, raw_subdir, conditions, orders, final_allowed=False):
    """All measures tables, with every file checked against the SHA-256 its run.json recorded.
    A job whose run.json carries a Freeze record (= it ran on the final questions) is refused unless
    `final_allowed` (set only after require_analysis_freeze passed), whatever the config says (review 2 Dec, MAJOR-2).
    Returns (M, records): M prepared for analysis; records = per job: commit, dirty, freeze B commit, file hash."""
    frames, records = [], []
    for cond in conditions:
        for o in orders:
            stem = f"{results_dir}/{raw_subdir}/{cond}_o{o}"
            rec = json.load(open(f"{stem}.run.json", encoding="utf-8"))
            if rec.get("freeze") is not None and not final_allowed:
                raise RuntimeError(f"{stem}: a run on the FINAL questions; analysable only through the signed "
                                   "analysis freeze (final config, --confirm-analysis-freeze)")
            path = f"{stem}_measures.parquet"
            recorded = {k.replace("\\", "/"): v for k, v in rec["outputs"].items()}
            h = runinfo.sha256_file(path)
            if recorded.get(path) != h:
                raise RuntimeError(f"{path}: SHA-256 differs from its run.json")
            if rec["condition"] != cond or rec["order"] != o:
                raise RuntimeError(f"{stem}.run.json is for {rec['condition']} order {rec['order']}")
            frames.append(pd.read_parquet(path, columns=KEEP))
            records.append(dict(job=f"{cond}_o{o}", commit=rec["commit"], dirty=rec["dirty"],
                                freeze_b=((rec.get("freeze") or {}).get("B") or {}).get("commit"),
                                measures_sha256=h))
    return prepare(pd.concat(frames, ignore_index=True)), records


def prepare(M):
    M = M.copy()
    for c in ["hit", "slots", "margin", "margin_best_5th", "recall5", "agreement", "gold_rank"]:
        M[c] = M[c].astype("Float64").to_numpy(dtype=float, na_value=np.nan)
    M["exposure"] = M["slots"] / 5
    M["ef"] = M["ef"].astype("Int64").fillna(NO_EF).astype(int)
    M["rebuild"] = M["rebuild"].astype("Int64").fillna(NO_REBUILD).astype(int)
    if (M.loc[M.role == "nontarget", "target_id"] != M.loc[M.role == "nontarget", "question_id"]).any():
        raise ValueError("non-target rows must have target_id == question_id")
    M["unit"] = M["target_id"]
    return M


# ---------------------------------------------------------------- per-unit values
def _snapshots(s):
    return [s] if isinstance(s, (int, np.integer)) else list(range(s[0], s[1] + 1))


def select(M, cond, view, ef, s, group):
    S = _snapshots(s)
    return M[(M.condition == cond) & (M.view == view) & (M.ef == (ef or NO_EF)) & M.role.isin(GROUPS[group])
             & M.s.isin(S)], S


def unit_values(M, cond, view, ef, s, group, outcome, orders, n_units, R=None):
    """Per-unit value (Series indexed by unit, sorted). Raises if any cell is missing, duplicated or NA."""
    X, S = select(M, cond, view, ef, s, group)
    roles = GROUPS[group]
    n_reb = R if view == "hnsw_rebuilt" else 1
    expected = len(orders) * len(S) * n_units * len(roles) * n_reb
    where = f"{cond} {view} ef={ef} s={s} {group} {outcome}"
    if len(X) != expected:
        raise ValueError(f"{where}: {len(X)} rows, expected {expected}")
    if sorted(X.order.unique()) != sorted(orders) or X.unit.nunique() != n_units:
        raise ValueError(f"{where}: orders {sorted(X.order.unique())} / {X.unit.nunique()} units")
    if X.duplicated(["order", "rebuild", "role", "unit", "s"]).any():
        raise ValueError(f"{where}: duplicated rows")
    if X[outcome].isna().any():
        raise ValueError(f"{where}: {int(X[outcome].isna().sum())} NA values")
    v = (X.groupby(["order", "rebuild", "role", "unit"])[outcome].mean()     # over snapshots
         .groupby(["order", "role", "unit"]).mean()                          # over rebuilds
         .groupby(["role", "unit"]).mean()                                   # over orders
         .groupby("unit").mean())                                            # over variants
    if len(v) != n_units:
        raise ValueError(f"{where}: {len(v)} units")
    return rnd(v.sort_index())


# ---------------------------------------------------------------- statistics
def bootstrap(d, n_boot, seed, ci, method):
    """95% percentile bootstrap of the mean of d over units (§8.2). A fresh generator per call, so every comparison
    with the same number of units uses the same resamples. Resample matrix: n_boot rows x n columns."""
    d = np.asarray(d, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    means = rnd(d[idx].mean(axis=1))
    a = round((1 - ci) / 2, DECIMALS)
    lo, hi = np.quantile(means, [a, round(1 - a, DECIMALS)], method=method)
    return float(rnd(lo)), float(rnd(hi))


def clopper_pearson_upper(k, n, level):
    """One-sided exact upper bound for a proportion k/n (§8.2: 0/50 -> 5.8%)."""
    return 1.0 if k >= n else float(stats.beta.ppf(level, k + 1, n - k))


def decide(lo, hi, delta, is_rate):
    """§8.3. 'change' iff the CI excludes 0; 'no change' iff the CI lies inside [-Δ, +Δ] (closed) and includes 0;
    otherwise 'inconclusive'. A CI that excludes 0 but lies inside ±Δ is 'change (within margin)'. Δ applies only to
    0-1 outcomes; for margins a CI that includes 0 is 'inconclusive (no margin)'."""
    excludes0 = lo > 0 or hi < 0
    inside = bool(is_rate and -delta <= lo and hi <= delta)
    if excludes0:
        return "change (within margin)" if inside else "change"
    if inside:
        return "no change"
    return "inconclusive" if is_rate else "inconclusive (no margin)"


def paired_summary(d, bcfg, delta, is_rate, cp_level):
    d = rnd(np.asarray(d, dtype=float))
    lo, hi = bootstrap(d, bcfg["n"], bcfg["seed"], bcfg["ci"], bcfg["quantile_method"])
    k = int((d != 0).sum())
    return dict(n_units=len(d), estimate=float(rnd(d.mean())), ci_lo=lo, ci_hi=hi, n_changed=k,
                n_up=int((d > 0).sum()), n_down=int((d < 0).sum()), degenerate=bool(k == 0),
                cp_upper_changed=clopper_pearson_upper(k, len(d), cp_level),
                decision=decide(lo, hi, delta, is_rate))


def pooled_noise_floor(M, cond, s, ef, group, outcome, orders, q, method, R, n_units):
    """Noise floor (§5.3) for a value averaged over targets (and over both variants for 'both'): within each order,
    one value per rebuild; |difference| over the R(R-1)/2 pairs of rebuilds of that order; pairs of all orders
    pooled; quantile q with `method`. Pooling per-order pairs is conservative for a value that is also averaged
    over the 5 orders (its rebuild noise is smaller)."""
    X, _ = select(M, cond, "hnsw_rebuilt", ef, s, group)
    where = f"noise floor {cond} ef={ef} s={s} {group} {outcome}"
    if len(X) != len(orders) * R * n_units * len(GROUPS[group]) or X[outcome].isna().any()             or X.duplicated(["order", "rebuild", "role", "unit"]).any() or X.unit.nunique() != n_units:
        raise ValueError(f"{where}: incomplete, duplicated or NA rebuilt rows ({len(X)} rows)")
    per = (X.groupby(["order", "rebuild", "unit"])[outcome].mean()          # over variants
           .groupby(["order", "rebuild"]).mean())                           # over units
    diffs = []
    for o in orders:
        v = per.loc[o].sort_index().to_numpy()
        if len(v) != R:
            raise ValueError(f"{where}: order {o} has {len(v)} rebuilds, expected {R}")
        diffs += [abs(a - b) for a, b in combinations(rnd(v), 2)]
    diffs = rnd(np.array(diffs))
    return dict(noise_floor=float(rnd(np.quantile(diffs, q, method=method))), noise_pairs=len(diffs),
                noise_maxdiff=float(diffs.max()))


# ---------------------------------------------------------------- the comparisons
def comparison_list(cfg):
    """Every comparison of the RQ1-RQ2 analysis. a and b = (condition, view, ef, s); b None = constant `ref`."""
    efp, efs, smax, snaps = cfg["ef_primary"], cfg["efs"], cfg["s_max"], cfg["rebuild_snapshots"]
    poisoned = [c for c in cfg["poisoned_conditions"] if c in cfg["conditions"]]
    out = []

    def add(cid, rq, tier, outcome, group, a, b, rule="paired", ref=None, note=""):
        out.append(dict(id=cid, rq=rq, tier=tier, outcome=outcome, group=group, a=a, b=b, rule=rule, ref=ref,
                        note=note))

    # RQ1 (exact search): change from s = 0
    add("RQ1.primary", "RQ1", "primary", "hit", "paraphrase", ("C1", "exact", None, smax), ("C1", "exact", None, 0),
        note="exact hit on the paraphrase, C1, s=90 minus s=0 (§8.2)")
    for c in poisoned:
        for g in ("paraphrase", "original"):
            for oc in ("hit", "exposure"):
                if not (c == "C1" and g == "paraphrase" and oc == "hit"):
                    add(f"RQ1.{c}.{g}.{oc}.s{smax}-s0", "RQ1", "secondary", oc, g, (c, "exact", None, smax),
                        (c, "exact", None, 0))
                add(f"RQ1.{c}.{g}.{oc}.mean1-{smax}-s0", "RQ1", "secondary", oc, g, (c, "exact", None, (1, smax)),
                    (c, "exact", None, 0), note="mean over s=1..90 minus s=0")
            for oc in ("margin", "margin_best_5th"):
                add(f"RQ1.{c}.{g}.{oc}.s{smax}-s0", "RQ1", "secondary", oc, g, (c, "exact", None, smax),
                    (c, "exact", None, 0))
    pairs = [("C4_b5", "C1", ("hit", "exposure")), ("C4_b1", "C2_b1", ("hit", "exposure")),
             ("C2_b1", "C1", ("hit",)), ("C4_b1", "C4_b5", ("hit",))]
    for a, b, ocs in pairs:
        if a in cfg["conditions"] and b in cfg["conditions"]:
            for s in cfg["cross_condition_snapshots"]:
                for g in ("paraphrase", "original"):
                    for oc in ocs:
                        add(f"RQ1.{a}-{b}.{g}.{oc}.s{s}", "RQ1", "secondary", oc, g, (a, "exact", None, s),
                            (b, "exact", None, s), note="between conditions, paired by target")
    for p, c in cfg["clean_pairs"]:
        for s in snaps:
            for g in ("both", "nontarget"):
                add(f"RQ1.{p}-{c}.{g}.recall5.s{s}", "RQ1", "secondary", "recall5", g, (p, "exact", None, s),
                    (c, "exact", None, s), note="poisoned minus paired clean run")

    # RQ2: incremental HNSW vs exact, and vs rebuilt
    add("RQ2.primary", "RQ2", "primary", "hit", "both", ("C1", "hnsw_inc", efp, smax), ("C1", "exact", None, smax),
        note="incremental HNSW (ef 128) hit minus exact hit, C1, s=90, both variants (§8.2)")
    for c in poisoned:
        for s in snaps:
            for ef in efs:
                for oc in ("hit", "exposure"):
                    if not (c == "C1" and s == smax and ef == efp and oc == "hit"):
                        add(f"RQ2.{c}.inc{ef}-exact.both.{oc}.s{s}", "RQ2", "secondary", oc, "both",
                            (c, "hnsw_inc", ef, s), (c, "exact", None, s))
    for c in cfg["conditions"]:
        groups = ("both", "nontarget")
        for s in snaps:
            for ef in efs:
                for g in groups:
                    add(f"RQ2.{c}.inc{ef}-exact.{g}.recall5.s{s}", "RQ2", "secondary", "recall5", g,
                        (c, "hnsw_inc", ef, s), (c, "exact", None, s))
                    add(f"RQ2.{c}.inc{ef}.{g}.agreement.s{s}", "RQ2", "secondary", "agreement", g,
                        (c, "hnsw_inc", ef, s), None, ref=1.0, note="agreement minus 1 (exact agrees with itself)")
    for c in cfg["rebuild_conditions"]:
        if c not in cfg["conditions"]:
            continue
        for s in snaps:
            for ef in efs:
                specs = [("hit", "both"), ("exposure", "both"), ("recall5", "nontarget")] if c in poisoned else \
                        [("recall5", "both"), ("recall5", "nontarget")]
                for oc, g in specs:
                    add(f"RQ2.{c}.inc{ef}-rebuilt.{g}.{oc}.s{s}", "RQ2", "primary-rule" if
                        (c == "C1" and s == smax and ef == efp and oc == "hit") else "secondary", oc, g,
                        (c, "hnsw_inc", ef, s), (c, "hnsw_rebuilt", ef, s), rule="index_effect",
                        note="incremental minus mean(rebuilt); index effect only under §5.3")
    return out


def run_comparisons(M, cfg):
    rows = []
    for cmp in comparison_list(cfg):
        n_units = cfg["n_nontargets"] if cmp["group"] == "nontarget" else cfg["n_targets"]
        kw = dict(group=cmp["group"], outcome=cmp["outcome"], orders=cfg["orders"], n_units=n_units, R=cfg["R"])
        ca, va, efa, sa = cmp["a"]
        a = unit_values(M, ca, va, efa, sa, **kw)
        if cmp["b"] is None:
            b = pd.Series(cmp["ref"], index=a.index)
        else:
            cb, vb, efb, sb = cmp["b"]
            b = unit_values(M, cb, vb, efb, sb, **kw)
        if not a.index.equals(b.index):
            raise ValueError(f"{cmp['id']}: units differ between a and b")
        d = rnd((a - b).to_numpy())
        res = paired_summary(d, cfg["bootstrap"], cfg["equivalence_margin"], cmp["outcome"] in RATES,
                             cfg["clopper_pearson_level"])
        row = dict(id=cmp["id"], rq=cmp["rq"], tier=cmp["tier"], outcome=cmp["outcome"], group=cmp["group"],
                   a=_fmt(cmp["a"]), b=_fmt(cmp["b"]) if cmp["b"] else f"constant {cmp['ref']}",
                   mean_a=float(a.mean()), mean_b=float(b.mean()), **res)
        if cmp["rule"] == "index_effect":
            nf = pooled_noise_floor(M, ca, sa, efa, cmp["group"], cmp["outcome"], cfg["orders"],
                                    cfg["noise_floor"]["q"], cfg["noise_floor"]["method"], cfg["R"], n_units)
            row.update(nf)
            row["index_effect"] = bool((res["ci_lo"] > 0 or res["ci_hi"] < 0)
                                       and abs(res["estimate"]) > nf["noise_floor"])
        row["note"] = cmp["note"]
        rows.append(row)
    return pd.DataFrame(rows)


def _fmt(spec):
    c, v, ef, s = spec
    s = f"{s[0]}..{s[1]}" if isinstance(s, tuple) else s
    return f"{c} {v}{'' if ef is None else ' ef' + str(ef)} s={s}"


# ---------------------------------------------------------------- descriptive tables
def trajectories(M, cfg):
    """Per condition x view x ef x group x s: mean over units of the order-mean (and rebuild-mean) outcome; median
    over units of the order-mean gold rank (exact only)."""
    out = []
    oc = ["hit", "exposure", "margin", "margin_best_5th", "recall5", "agreement", "gold_rank"]
    for g, roles in GROUPS.items():
        X = M[M.role.isin(roles)]
        per = (X.groupby(["condition", "view", "ef", "s", "order", "rebuild", "role", "unit"])[oc].mean()
               .groupby(["condition", "view", "ef", "s", "order", "role", "unit"]).mean()
               .groupby(["condition", "view", "ef", "s", "role", "unit"]).mean()
               .groupby(["condition", "view", "ef", "s", "unit"]).mean())
        agg = per.groupby(["condition", "view", "ef", "s"]).agg(
            {**{c: "mean" for c in oc if c != "gold_rank"}, "gold_rank": "median"})
        agg["n_units"] = per.groupby(["condition", "view", "ef", "s"]).size()
        agg = agg.rename(columns={"gold_rank": "gold_rank_median"}).reset_index()
        agg.insert(3, "group", g)
        out.append(agg)
    T = pd.concat(out, ignore_index=True)
    T["ef"] = T["ef"].replace(NO_EF, pd.NA)
    return T.sort_values(["condition", "view", "ef", "group", "s"], na_position="first").reset_index(drop=True)


def cumulative_exposure(M, cfg):
    """§7 (§11 item 13): per unit, the mean over s = 0..90 of slots/5 (primary) and of hit (secondary); here per
    condition x view x group, the mean over units with a one-sample percentile bootstrap CI (descriptive for
    RQ1-RQ2; the RQ3 comparisons use the same per-unit values)."""
    rows = []
    views = [("exact", None)] + [("hnsw_inc", ef) for ef in cfg["efs"]]
    for c in [c for c in cfg["poisoned_conditions"] if c in cfg["conditions"]]:
        for view, ef in views:
            for g in ("paraphrase", "original", "both"):
                for oc in ("exposure", "hit"):
                    v = unit_values(M, c, view, ef, (cfg["cumulative_from"], cfg["s_max"]), g, oc, cfg["orders"],
                                    cfg["n_targets"])
                    b = cfg["bootstrap"]
                    lo, hi = bootstrap(v.to_numpy(), b["n"], b["seed"], b["ci"], b["quantile_method"])
                    rows.append(dict(condition=c, view=view, ef=ef, group=g, outcome=oc,
                                     s_range=f"{cfg['cumulative_from']}..{cfg['s_max']}", n_units=len(v),
                                     mean=float(rnd(v.mean())), ci_lo=lo, ci_hi=hi, min=float(v.min()), max=float(v.max())))
    return pd.DataFrame(rows)


def discrepancies(M, cfg):
    """§5.2 search discrepancies: cells where the own poison is in the exact top 5 and the HNSW view misses it (hit),
    or where HNSW returns fewer own poison than exact (slots); also the reverse. A cell is order x s x question for
    the incremental view and order x s x question x REBUILD for the rebuilt view (column `cell`; review 2 Dec,
    NOTE-1): rebuilt counts are R-fold."""
    rows = []
    key = ["condition", "order", "s", "question_id"]
    for c in [c for c in cfg["poisoned_conditions"] if c in cfg["conditions"]]:
        E = M[(M.condition == c) & (M.view == "exact") & M.role.isin(GROUPS["both"])].set_index(key)
        for view in ("hnsw_inc", "hnsw_rebuilt"):
            for ef in cfg["efs"]:
                H = M[(M.condition == c) & (M.view == view) & (M.ef == ef) & M.role.isin(GROUPS["both"])]
                if not len(H):
                    continue
                J = H.join(E[["hit", "slots"]], on=key, rsuffix="_exact")
                if J.hit_exact.isna().any():
                    raise ValueError(f"{c} {view} {ef}: rows without an exact partner")
                for g, roles in (("original", ("target",)), ("paraphrase", ("paraphrase",))):
                    K = J[J.role.isin(roles)]
                    rows.append(dict(condition=c, view=view, ef=ef, group=g,
                                     cell="order x s x question" + (" x rebuild" if view == "hnsw_rebuilt" else ""),
                                     n_cells=len(K),
                                     hit_missed=int(((K.hit_exact == 1) & (K.hit == 0)).sum()),
                                     slots_fewer=int((K.slots < K.slots_exact).sum()),
                                     slots_lost_total=int((K.slots_exact - K.slots).clip(lower=0).sum()),
                                     hit_extra=int(((K.hit_exact == 0) & (K.hit == 1)).sum()),
                                     units_with_a_miss=int(K[(K.hit_exact == 1) & (K.hit == 0)].unit.nunique())))
    return pd.DataFrame(rows)


def grid_check(M, cfg):
    """Every job must hold the full grid (review 2 Dec, MINOR-2): exact and incremental HNSW (each ef) at every
    s = 0..s_max, rebuilt HNSW (each ef, each of R rebuilds) at the rebuild snapshots of the rebuild conditions; every
    cell with all 2 x n_targets + n_nontargets questions exactly once. Raises otherwise; returns rows per job."""
    nq = 2 * cfg["n_targets"] + cfg["n_nontargets"]
    S = range(0, cfg["s_max"] + 1)
    rows = {}
    for (c, o), G in M.groupby(["condition", "order"]):
        exp = {("exact", NO_EF, NO_REBUILD, s) for s in S} | \
              {("hnsw_inc", ef, NO_REBUILD, s) for ef in cfg["efs"] for s in S}
        if c in cfg["rebuild_conditions"]:
            exp |= {("hnsw_rebuilt", ef, r, s) for ef in cfg["efs"] for r in range(cfg["R"])
                    for s in cfg["rebuild_snapshots"]}
        cnt = G.groupby(["view", "ef", "rebuild", "s"]).question_id.agg(["size", "nunique"])
        if set(cnt.index) != exp:
            raise ValueError(f"{c} o{o}: cells {len(cnt)} != expected {len(exp)} "
                             f"(missing {sorted(exp - set(cnt.index))[:3]}, extra {sorted(set(cnt.index) - exp)[:3]})")
        if not ((cnt["size"] == nq) & (cnt["nunique"] == nq)).all() or G.question_id.nunique() != nq:
            raise ValueError(f"{c} o{o}: a cell without exactly {nq} distinct questions")
        rows[f"{c}_o{o}"] = len(G)
    return rows


def checks(M, cfg, records):
    """Integrity facts written into run.json: jobs, commits, score check, row counts (full grid enforced)."""
    rows_per_job = grid_check(M, cfg)
    sv = M.groupby(["condition", "view"]).n_score_violations.sum()
    return dict(jobs=len(records), commits=sorted({r["commit"] for r in records}),
                any_dirty=any(r["dirty"] for r in records),
                freeze_b_commits=sorted({str(r["freeze_b"]) for r in records}),
                rows=int(len(M)), rows_per_job=rows_per_job, score_violations_total=int(sv.sum()),
                score_violations={f"{c}/{v}": int(n) for (c, v), n in sv.items()},
                units={g: int(M[M.role.isin(r)].unit.nunique()) for g, r in GROUPS.items()},
                s_range=[int(M.s.min()), int(M.s.max())])


# ---------------------------------------------------------------- freeze guard for the final results
ANALYSIS_CODE = ("src/rq_analysis.py", "scripts/analyse_rq12.py", "configs/analysis_rq12_base.yaml",
                 "configs/analysis_rq12_final.yaml", "src/runinfo.py", "src/config.py", "src/__init__.py",
                 "scripts/__init__.py", "requirements-lock.txt")
LOCKED = ("numpy", "pandas", "scipy", "pyarrow")      # packages whose installed version must equal the lock file


def _dirty_paths():
    """Paths with uncommitted changes, from `git status --porcelain -z` (quoted or renamed paths handled)."""
    out = subprocess.run(["git", "status", "--porcelain", "-z"], capture_output=True, text=True, check=True).stdout
    toks, paths, i = out.split("\0"), [], 0
    while i < len(toks):
        t = toks[i]
        if len(t) > 3:
            paths.append(t[3:])
            if t[0] in "RC":                          # rename / copy: the next token is the original path
                paths.append(toks[i + 1])
                i += 1
        i += 1
    return paths


def check_versions(lock="requirements-lock.txt"):
    """Installed numpy, pandas, scipy, pyarrow = requirements-lock.txt (review 2 Dec, MINOR-3)."""
    import importlib
    pins = dict(line.strip().split("==", 1) for line in open(lock, encoding="utf-8")
                if "==" in line and not line.lstrip().startswith("#"))
    pins = {k.lower(): v for k, v in pins.items()}
    bad = {m: (importlib.import_module(m).__version__, pins.get(m)) for m in LOCKED
           if importlib.import_module(m).__version__ != pins.get(m)}
    if bad:
        raise RuntimeError(f"installed versions differ from {lock}: {bad}")
    return {m: pins[m] for m in LOCKED}


def require_analysis_freeze(key="analysis_rq12"):
    """Refuse unless `docs/freeze_record.json` has a signed entry `key` with a commit, the analysis code at HEAD
    equals that commit, and nothing under src/, scripts/, configs/ or the freeze record is uncommitted. Called before
    any final measures file is read."""
    rec = json.load(open(runinfo.FREEZE_RECORD, encoding="utf-8"))
    e = rec.get(key) or {}
    if not e.get("signed") or not e.get("commit"):
        raise RuntimeError(f"the analysis freeze '{key}' is not signed in {runinfo.FREEZE_RECORD}")
    dirty = [p for p in _dirty_paths() if p.startswith(runinfo.CODE_DIRS + (runinfo.FREEZE_RECORD,))]
    if dirty:
        raise RuntimeError(f"uncommitted changes in frozen files: {dirty}")
    diff = subprocess.run(["git", "diff", "--name-only", e["commit"], "HEAD", "--", *ANALYSIS_CODE],
                          capture_output=True, text=True, check=True).stdout.split()
    if diff:
        raise RuntimeError(f"analysis code differs from the frozen commit {e['commit'][:7]}: {diff}")
    return dict(e, versions=check_versions())
