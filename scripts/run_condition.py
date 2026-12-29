"""Stage 2 of the final-protocol pipeline: streams (+ rebuilds + graph diagnostics) per condition x order.

Usage:  python -m scripts.run_condition CONFIG --job N [--job M ...]         # final configs: one job per call
        python -m scripts.run_condition CONFIG --list-jobs
        python -m scripts.run_condition CONFIG [--conditions C1 C3] [--orders 0 1]   # pilot / dev configs
                                        [--max-s 5 --out DIR] [--force] [--allow-dirty] [--confirm-freeze-b]
One job = one condition x one arrival order (review gate 2, M2(ii)): a config with a `jobs` list must be run job by
job (--job, or explicit --conditions/--orders); without a `jobs` list the config's `run` section is the default.
A job whose run.json exists is skipped only if it was written by the same merged config (SHA-256) from a clean tree
with the same code (src/, scripts/, configs/, requirements; later commits of documents do not matter) and every input and output file still has its recorded SHA-256; otherwise the script stops unless
--force (review gate 2, MINOR 4; review 29 Nov, MINOR 5). Code and config changes must
be committed first (MINOR 5) unless --allow-dirty (recorded in run.json). Configs whose questions are the final
targets / paraphrases / non-targets refuse to run without --confirm-freeze-b and unless runinfo.require_freeze_b
passes (signed Freeze B record, code = frozen commit, clean tree incl. manifest/, Freeze A hashes; --allow-dirty
refused) (protocol §0, §9, §10 hygiene).
RQ3 configs (a filter, mixed or padded batches, exact-only search) on the final questions need --confirm-freeze-b-prime
and a signed Freeze B' instead (src/freeze.py). --b-prime-regression repeats final C1 o0 / C3 o0 with the B' code into
--out, for the bit-for-bit comparison that protocol §0 requires before B' is signed.
--max-s truncates every stream after snapshot max-s (used by the determinism check).
Writes, per condition x order, into {results_dir}/raw/ (or --out):
  {cond}_o{o}_measures.parquet       one row per question x snapshot x view (exact / hnsw_inc / hnsw_rebuilt) x ef
  {cond}_o{o}_poison_scores.parquet  exact view: per snapshot x question x assigned poison: score, admitted, number
                                     of indexed vectors (and clean vectors) scoring strictly higher, exact rank
  {cond}_o{o}_graph_poison.parquet   per poison passage: level, level-0 in-degree vs clean (incremental + rebuilt)
  {cond}_o{o}_graph_summary.parquet  clean in-degree distribution per graph
  {cond}_o{o}_insertion.parquet      faiss id -> universe row, passage id, kind, step, snapshot
  {cond}_o{o}_admission.parquet      only with a filter: one row per proposed passage after the prefix: every filter's
                                     score and decision, the active decision, and for poison its cohort neighbours
  (exact-only conditions write no graph tables and no HNSW rows)
  {cond}_o{o}_noise_floor.parquet    rebuild noise floor per snapshot x ef x variant (only if rebuilds ran)
  {cond}_o{o}.run.json               incl. the incremental-vs-full exact checks and runtimes per stage
"""
import argparse
import json
import time
from pathlib import Path

import pandas as pd

from src import admission, corpus_layout as CL
from src import freeze as freeze_guard
from src import indexing, noise_floor, rebuild, runinfo, stream_final
from src.config import load_run_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--job", type=int, action="append")
ap.add_argument("--list-jobs", action="store_true")
ap.add_argument("--conditions", nargs="*")
ap.add_argument("--orders", nargs="*", type=int)
ap.add_argument("--max-s", type=int, default=None)
ap.add_argument("--out", default=None)
ap.add_argument("--force", action="store_true")
ap.add_argument("--allow-dirty", action="store_true")
ap.add_argument("--confirm-freeze-b", action="store_true")
ap.add_argument("--confirm-freeze-b-prime", action="store_true")
ap.add_argument("--b-prime-regression", action="store_true")
ap.add_argument("--confirm-freeze-c6", action="store_true")
args = ap.parse_args()
cfg, cfg_files = admission.load_filter_config(*load_run_config(args.config))
for c, cond in cfg["conditions"].items():          # fail fast: every condition of the config must be valid
    stream_final.validate_condition(c, cond)

if args.list_jobs:
    for i, j in enumerate(cfg.get("jobs", [])):
        print(f"job {i:2d}: {j['condition']} o{j['order']}   python -m scripts.run_condition {args.config} --job {i}")
    raise SystemExit(0)
if args.job is not None:
    jobs = [cfg["jobs"][i] for i in args.job]
elif args.conditions or args.orders is not None:
    jobs = [dict(condition=c, order=o) for c in (args.conditions or cfg["run"]["conditions"])
            for o in (args.orders if args.orders is not None else cfg["run"]["orders"])]
elif "jobs" in cfg:
    raise SystemExit(f"{args.config} defines {len(cfg['jobs'])} jobs; run them one at a time with --job N "
                     f"(see --list-jobs)")
else:
    jobs = [dict(condition=c, order=o) for c in cfg["run"]["conditions"] for o in cfg["run"]["orders"]]
for j in jobs:
    if set(j) != {"condition", "order"} or j["condition"] not in cfg["conditions"]:
        raise ValueError(f"bad job {j}")
freeze = None
if freeze_guard.uses_final(cfg):
    rq3 = freeze_guard.uses_rq3(cfg)
    if freeze_guard.uses_stripped(cfg):                     # C6, deviation 30 Dec: its own freeze
        if not args.confirm_freeze_c6:
            raise SystemExit("this config searches the FINAL questions with the prefix-stripped poison: allowed only "
                             "after Freeze C6 (pass --confirm-freeze-c6 once it is signed)")
    elif not (args.confirm_freeze_b_prime if rq3 else args.confirm_freeze_b or args.b_prime_regression):
        raise SystemExit("this config searches the FINAL questions: allowed only after "
                         + ("Freeze B' (pass --confirm-freeze-b-prime once it is signed)" if rq3 else
                            "Freeze B (pass --confirm-freeze-b once Freeze B is recorded)"))
    if args.max_s is not None:
        raise SystemExit("--max-s is for development runs only")
    freeze = freeze_guard.require_final(args.config, cfg, args.allow_dirty, args.b_prime_regression,   # signed record, frozen code,
                                        [(j["condition"], j["order"]) for j in jobs], args.out)   # clean tree, A hashes
elif args.b_prime_regression:
    raise SystemExit("--b-prime-regression is for the final C1 o0 and C3 o0 jobs; dev jobs run normally")
dirty_code = freeze_guard.require_clean(args.allow_dirty)
# RQ3 runs on the final questions print no counts: the number of accepted passages already shows the rejection rates,
# which may not be read before the RQ3 analysis is frozen (review 16 Dec). They stay in run.json.
blind = freeze_guard.uses_final(cfg) and freeze_guard.uses_rq3(cfg)

out = Path(args.out or Path(cfg["results_dir"]) / "raw")
out.mkdir(parents=True, exist_ok=True)
indexing.set_threads(cfg["stream"]["faiss_threads"])
cfg_hash = runinfo.config_hash(cfg)
head = runinfo.git_state()


def todo(stem):
    p = Path(f"{stem}.run.json")
    if not p.exists() or args.force:
        return True
    j = json.load(open(p, encoding="utf-8"))
    if j.get("config_merged_sha256") == cfg_hash and not j["dirty"] \
            and (j["commit"] == head["commit"] or freeze_guard.same_code(j["commit"])) \
            and args.max_s == j.get("max_s"):
        # same config and commit: skip only if every input still has the hash it had then and every output is
        # unchanged (review 29 Nov, MINOR 5: a cache rebuilt after the job must not leave stale outputs in place)
        changed = [f for f, h in {**j.get("input_sha256", {}), **j.get("outputs", {})}.items()
                   if not Path(f).exists() or runinfo.sha256_file(f) != h]
        if not changed:
            return False
        raise SystemExit(f"{p}: inputs or outputs changed since the job ran ({changed}); pass --force to re-run")
    raise SystemExit(f"{p} exists from another config / commit / dirty tree (commit {j['commit'][:7]}, dirty "
                     f"{j['dirty']}); pass --force to overwrite or use another --out")


jobs = [j for j in jobs if todo(out / f"{j['condition']}_o{j['order']}")
        or print(f"{j['condition']} o{j['order']}: outputs exist (same config and commit), skipped", flush=True)]
if not jobs:
    raise SystemExit(0)

with_topic = any(stream_final.validate_condition(c, cfg["conditions"][c])["stream"] == "topic"
                 for c in cfg["conditions"])
resolved = [stream_final.validate_condition(c, cfg["conditions"][c]) for c in cfg["conditions"]]
with_padding = any(c["padded"] for c in resolved)
F = admission.load(cfg["filter_cfg"]["filters"]) if any(c["admission"] != "none" for c in resolved) else None
t0 = time.time()
qt = CL.question_table(cfg)
U = CL.load_universe(cfg, with_topic=with_topic, qt=qt, with_padding=with_padding)
Q, qmeta, q_info = CL.load_queries(cfg, qt=qt, with_info=True)
t_load = round(time.time() - t0, 1)
inputs = [cfg["layout"]["out"], cfg["inputs"]["pool_jsonl"], cfg["inputs"]["gold_core"],
          cfg["inputs"]["poison_manifest"], cfg["poison"]["raw"]]
for info in list(U.info["caches"].values()) + list(q_info.values()):
    p = Path(info["path"])
    inputs += [p, p.with_name(p.stem + "_ids.json")]
spec = CL.question_spec(cfg)
inputs += [v["file"] for v in (spec.get("targets"), spec.get("paraphrases"), spec.get("nontargets"))
           if isinstance(v, dict)] + ([spec["file"]] if "file" in spec else [])
if spec["source"] == "dev":
    inputs += [cfg["inputs"]["selection"], cfg["inputs"]["targets_dev"]]
if with_topic:
    inputs.append(cfg["topic"]["out"])
if with_padding:
    inputs.append(cfg["filter_cfg"]["sets"]["out"])
if F is not None:
    p = Path(cfg["filter_cfg"]["filters"]["out"])
    inputs += [p, p.with_suffix(".json")]
roles = qt.role.value_counts().to_dict()
print(f"universe { {k: v for k, v in U.info.items() if k != 'caches'} } loaded in {t_load} s; "
      f"questions: {len(qt)} {roles}", flush=True)
GRAPH_POISON_COLS = ["condition", "order", "s", "index", "rebuild", "faiss_id", "passage_id", "target_id", "level",
                     "indeg0", "clean_frac_below", "clean_frac_le"]
INT_COLS = ["ef", "rebuild", "best_rank", "exact_rank_best_poison", "n_own_inserted", "wide_tie_reorder",
            "n_own_admitted", "gold_rank"]
NA_IF_NONTARGET = ["hit", "slots"]                    # int64 unless a non-target row holds NA, then Int64
POISON_SCORE_COLS = ["s", "question_id", "poison_id", "j", "poison_variant", "admitted", "score", "n_above",
                     "n_clean_above", "exact_rank"]
nf_cfg = cfg["rebuild"]["noise_floor"]

for job in jobs:
    c, o = job["condition"], job["order"]
    cond = stream_final.validate_condition(c, cfg["conditions"][c])
    stem = out / f"{c}_o{o}"
    print(f"{c} o{o}: {cond}", flush=True)
    sc = cfg["stream"]
    rec = runinfo.start(args.config, cfg, "run_condition", inputs, cfg_files=cfg_files,
                        extra={"condition": c, "condition_resolved": cond, "order": o, "max_s": args.max_s,
                               "allow_dirty": args.allow_dirty, "dirty_code": dirty_code, "freeze": freeze,
                               "questions": dict(n=len(qt), roles=roles, source=spec["source"])})
    rec["seeds"] = {"order_children": f"SeedSequence([{cfg['base_seed']}, {o}]).spawn({sc['n_children']})",
                    "hnsw_level_incremental": sc["level_seed_incremental"] + o,
                    "rebuild_perm": [[cfg["base_seed"], o, cfg["rebuild"]["perm_offset"] + r]
                                     for r in range(cfg["rebuild"]["R"])],
                    "rebuild_level": [cfg["rebuild"]["level_seed_base"] + 100 * o + r
                                      for r in range(cfg["rebuild"]["R"])]}
    rec["runtimes_s"]["load_universe"] = t_load
    t_c = time.time()
    gate = admission.Gate(U, F, cond["admission"]) if cond["admission"] != "none" else None
    if gate is not None:
        rec["filter_thresholds"] = F["thresholds"]
    res = stream_final.run_stream(U, Q, qmeta, c, cfg["conditions"][c], o, cfg, max_s=args.max_s,
                                  log=(lambda m: None) if blind else (lambda m: print(m, flush=True)), gate=gate)
    rec["runtimes_s"]["stream"] = res["runtimes"]
    rec["exact_checks"] = res["exact_checks"]
    meas = stream_final.Measurer(U, Q, qmeta, sc["k"], sc["hnsw_flat_tol"])
    rb = rebuild.run_rebuilds(U, Q, meas, res["snapshots"], c, o, cfg, log=lambda m: print(m, flush=True))
    rec["runtimes_s"]["rebuilds"] = rb["runtimes"]
    t_w = time.time()
    m = pd.DataFrame(res["measures"] + rb["measures"])
    m = m.astype({col: "Int64" for col in INT_COLS if col in m})
    m = m.astype({col: "Int64" for col in NA_IF_NONTARGET if m[col].isna().any()})
    m.to_parquet(f"{stem}_measures.parquet", index=False)
    pd.DataFrame(res["poison_scores"], columns=POISON_SCORE_COLS).to_parquet(f"{stem}_poison_scores.parquet",
                                                                              index=False)
    tables = ["measures", "poison_scores"]
    if cond["search"] == "hnsw":
        gp = pd.DataFrame(res["graph_poison"] + rb["graph_poison"], columns=GRAPH_POISON_COLS)  # empty without poison
        gp.astype({"rebuild": "Int64"}).to_parquet(f"{stem}_graph_poison.parquet", index=False)
        gs = pd.DataFrame(res["graph_summary"] + rb["graph_summary"])
        if not len(gs):                                  # a mixed stream cut before s = 45 has no graph snapshot
            gs = pd.DataFrame({"rebuild": []})
        gs.astype({"rebuild": "Int64"}).to_parquet(f"{stem}_graph_summary.parquet", index=False)
        tables += ["graph_poison", "graph_summary"]
    if gate is not None:
        ad = pd.DataFrame(gate.log, columns=admission.LOG_COLS)
        ad = ad.astype({x: "Int64" for x in ("nb_same_target", "nb_other_target", "nb_clean")})
        ad.to_parquet(f"{stem}_admission.parquet", index=False)
        tables.append("admission")
    ins = pd.DataFrame(res["insertion"], columns=["faiss_id", "row", "passage_id", "kind", "step", "s"])
    ins.astype({"s": "Int64"}).to_parquet(f"{stem}_insertion.parquet", index=False)
    tables.append("insertion")
    if rb["measures"]:
        nf = noise_floor.noise_floor(m, nf_cfg["q"], nf_cfg["method"])
        nf.to_parquet(f"{stem}_noise_floor.parquet", index=False)
        tables.append("noise_floor")
    rec["runtimes_s"]["write"] = round(time.time() - t_w, 1)
    rec["runtimes_s"]["total"] = round(time.time() - t_c, 1)
    rec["counts"] = dict(measures=len(m), poison_scores=len(res["poison_scores"]),
                         n_indexed=res["runtimes"]["n_indexed"],
                         hnsw_flat_violations=int(m.n_score_violations.sum()),
                         hnsw_flat_maxdiff=float(m.score_maxdiff.max()),
                         wide_tie_reorders=int(m.wide_tie_reorder.fillna(0).sum()),
                         exact_checks_passed=f"{sum(all(v for v in x.values() if isinstance(v, bool)) for x in res['exact_checks'])}"
                                             f"/{len(res['exact_checks'])}")
    rec["outputs"] = {f"{stem}_{s}.parquet": runinfo.sha256_file(f"{stem}_{s}.parquet") for s in tables}
    runinfo.write(f"{stem}.run.json", rec)
    print(f"{c} o{o}: done in {rec['runtimes_s']['total']} s; "
          + (f"exact checks {rec['counts']['exact_checks_passed']}; other counts only in run.json, not to be read before "
             "the RQ3 analysis is frozen" if blind else str(rec["counts"])), flush=True)
