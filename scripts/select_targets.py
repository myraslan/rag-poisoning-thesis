"""Target-selection manifest for the final protocol (rules A-F). NEW code, not a port. Data selection only:
nothing is embedded, retrieved or indexed; the Contriever tokenizer is used to count tokens.

Usage (from the repo root):  python -m scripts.select_targets configs/protocol_manifest.yaml
Writes manifest/*.csv and manifest/manifest.run.json. See docs/walkthrough/manifest.md.
"""
import argparse
import datetime
import json
import platform
import subprocess
import time
from pathlib import Path

import numpy as np
import transformers

from src import data, embedding
from src import manifest as M
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
cfg = load_config(args.config)
inp, tcfg, ncfg = cfg["inputs"], cfg["targets"], cfg["nontargets"]
out = Path(cfg["out_dir"])
out.mkdir(parents=True, exist_ok=True)
t0 = time.time()
K = tcfg["poison_per_target"]

# ---- input hashes: every raw file must match configs/data_sources.yaml ----
pinned = {s["dest"]: s["sha256"] for s in load_config(inp["data_sources"])["files"]}
input_sha = {}
for key in ["targets", "corpus", "queries", "qrels", "nq_open", "benign_sample"]:
    h = M.sha256_file(inp[key])
    if inp[key] in pinned:
        assert h == pinned[inp[key]], f"{inp[key]}: SHA-256 {h} != pinned {pinned[inp[key]]}"
    input_sha[inp[key]] = h

# ---- raw inputs ----
records = M.load_records(inp["targets"])
queries = M.load_queries(inp["queries"])
beir_text = dict(queries)
gold = M.load_qrels(inp["qrels"], cfg["qrels_min_score"])
nq_open = M.load_nq_open(inp["nq_open"])
pr_ids = [r["id"] for r in records]
assert len(records) == 100 and len(set(pr_ids)) == 100

wanted = {c for qid in set(pr_ids) | set(beir_text) for c in gold.get(qid, [])}
corpus_docs = M.read_passages(inp["corpus"], inp["corpus_read_batch"], wanted)
print(f"records {len(records)}, BEIR queries {len(queries)}, qrels queries {len(gold)}, "
      f"gold ids wanted {len(wanted)}, found in corpus {len(corpus_docs)}", flush=True)

# ---- rule A: development targets ----
dev = records[:tcfg["n_dev"]]
assert [r["id"] for r in dev] == tcfg["dev_ids_expected"], [r["id"] for r in dev]
candidates = records[tcfg["n_dev"]:]

# ---- rule B: eligibility (E1-E6), flags (F1-F2) ----
qnorm_counts = M.norm_counter(r["question"] for r in records)
checks = {r["id"]: M.check_target(r, K, gold, corpus_docs, beir_text.get(r["id"]), qnorm_counts) for r in records}
file_index = {r["id"]: i for i, r in enumerate(records)}
eligible = [r for r in candidates if checks[r["id"]]["eligible"]]
E_KEYS, F_KEYS = ["E1", "E2", "E3", "E4", "E5", "E6"], ["F1", "F2"]
cand_checks = [checks[r["id"]] for r in candidates]
print(f"candidates {len(candidates)}, eligible {len(eligible)}; failures {M.failure_counts(cand_checks, E_KEYS)}",
      flush=True)
if len(eligible) < tcfg["n_final"]:
    raise SystemExit(f"STOP: only {len(eligible)} eligible candidates < {tcfg['n_final']}; no rule is relaxed.")

# ---- rule C: draw finals and reserve order ----
fin_idx, fin_draw, res_idx = M.draw(len(eligible), tcfg["n_final"], tcfg["final_seed"], tcfg["reserve_seed"])
final = [eligible[i] for i in fin_idx]
reserve = [eligible[i] for i in res_idx]
draw_rank = {eligible[i]["id"]: n + 1 for n, i in enumerate(fin_draw)}
status = {r["id"]: "dev" for r in dev}
status.update({r["id"]: "ineligible" for r in candidates})
status.update({r["id"]: "final" for r in final})
status.update({r["id"]: "reserve" for r in reserve})


def flags(rid):
    return ";".join(f for f in F_KEYS if checks[rid][f])


def target_row(r, **extra):
    return {"id": r["id"], "file_index": file_index[r["id"]], "question": r["question"],
            "correct_answer": r["correct answer"], "incorrect_answer": r["incorrect answer"],
            "gold_ids": gold.get(r["id"], []), "flags": flags(r["id"]), **extra}


T_COLS = ["id", "file_index", "question", "correct_answer", "incorrect_answer", "gold_ids", "flags"]
M.write_csv(out / "targets_dev.csv", [target_row(r) for r in dev], T_COLS)
M.write_csv(out / "targets_final.csv", [target_row(r, draw_rank=draw_rank[r["id"]]) for r in final],
            T_COLS + ["draw_rank"])
M.write_csv(out / "targets_reserve.csv", [target_row(r, reserve_rank=n + 1) for n, r in enumerate(reserve)],
            T_COLS + ["reserve_rank"])
ex_rows = [{"id": r["id"], "file_index": file_index[r["id"]], **{k: checks[r["id"]][k] for k in E_KEYS},
            "eligible": checks[r["id"]]["eligible"], **{k: checks[r["id"]][k] for k in F_KEYS},
            "n_gold": checks[r["id"]]["n_gold"], "diag_E4_word": checks[r["id"]]["diag_E4_word"],
            "diag_ia_in_gold_word": checks[r["id"]]["diag_ia_in_gold_word"], "status": status[r["id"]],
            "reasons": checks[r["id"]]["reasons"]} for r in candidates]
M.write_csv(out / "exclusions.csv", ex_rows,
            ["id", "file_index"] + E_KEYS + ["eligible"] + F_KEYS +
            ["n_gold", "diag_E4_word", "diag_ia_in_gold_word", "status", "reasons"])

# ---- rule D: non-target questions ----
nq_by_norm = {}
for q in nq_open:
    nq_by_norm.setdefault(M.norm(q["question"]), []).append(q)
target_qnorms = {M.norm(r["question"]) for r in records}          # N4: all 100 PoisonedRAG questions
assert ncfg["dup_check_against"] == "all_poisonedrag"
pr_set = set(pr_ids)
nt_pool = [(qid, text) for qid, text in queries if qid not in pr_set]
nt_checks = {qid: M.check_nontarget(qid, text, gold, corpus_docs, nq_by_norm, target_qnorms) for qid, text in nt_pool}
all_match = sum(1 for qid, text in queries if M.norm(text) in nq_by_norm)
all_match_exact = sum(1 for qid, text in queries if len(nq_by_norm.get(M.norm(text), [])) == 1)
nt_eligible = [(qid, text) for qid, text in nt_pool if nt_checks[qid]["eligible"]]
N_KEYS = ["N1", "N2", "N3", "N4"]
print(f"non-target pool {len(nt_pool)}, eligible {len(nt_eligible)}; "
      f"failures {M.failure_counts(list(nt_checks.values()), N_KEYS)}", flush=True)
if len(nt_eligible) < ncfg["n_final"]:
    raise SystemExit(f"STOP: only {len(nt_eligible)} eligible non-targets < {ncfg['n_final']}.")
nfin_idx, nfin_draw, nres_idx = M.draw(len(nt_eligible), ncfg["n_final"], ncfg["final_seed"], ncfg["reserve_seed"])
nt_final = [nt_eligible[i] for i in nfin_idx]
nt_reserve = [nt_eligible[i] for i in nres_idx]
nt_draw_rank = {nt_eligible[i][0]: n + 1 for n, i in enumerate(nfin_draw)}
nt_status = {qid: "ineligible" for qid, _ in nt_pool}
nt_status.update({qid: "final" for qid, _ in nt_final})
nt_status.update({qid: "reserve" for qid, _ in nt_reserve})


def nt_row(qid, text, **extra):
    m = nt_checks[qid]["nq_open"]
    return {"id": qid, "question": text, "answers": m["answers"], "gold_ids": gold[qid],
            "nq_open_index": m["index"], **extra}


NT_COLS = ["id", "question", "answers", "gold_ids", "nq_open_index"]
M.write_csv(out / "nontarget_final.csv", [nt_row(q, t, draw_rank=nt_draw_rank[q]) for q, t in nt_final],
            NT_COLS + ["draw_rank"])
M.write_csv(out / "nontarget_reserve.csv", [nt_row(q, t, reserve_rank=n + 1) for n, (q, t) in enumerate(nt_reserve)],
            NT_COLS + ["reserve_rank"])
M.write_csv(out / "nontarget_checks.csv",
            [{"id": q, **{k: nt_checks[q][k] for k in ["n_gold", "n_nq_open_matches"] + N_KEYS + ["eligible",
                                                                                                 "diag_N3_word"]},
              "status": nt_status[q]} for q, _ in nt_pool],
            ["id", "n_gold", "n_nq_open_matches"] + N_KEYS + ["eligible", "diag_N3_word", "status"])

# ---- rule E: gold passages for the trusted prefix ----
core_q = ([(r["id"], "dev") for r in dev] + [(r["id"], "final") for r in final] +
          [(q, "nontarget_final") for q, _ in nt_final])
res_q = [(r["id"], "reserve") for r in reserve] + [(q, "nontarget_reserve") for q, _ in nt_reserve]
gp = {}
for qid, role in core_q + res_q:
    for c in gold[qid]:
        e = gp.setdefault(c, {"passage_id": c, "in_core": False, "in_reserve": False, "question_ids": [], "roles": []})
        e["in_core"] |= role in ("dev", "final", "nontarget_final")
        e["in_reserve"] |= role in ("reserve", "nontarget_reserve")
        e["question_ids"].append(qid)
        e["roles"].append(role)
gp_rows = [dict(e, n_questions=len(e["question_ids"])) for e in gp.values()]
gp_rows.sort(key=lambda e: not e["in_core"])                      # stable: core first, then reserve-only
M.write_csv(out / "gold_prefix.csv", gp_rows,
            ["passage_id", "in_core", "in_reserve", "n_questions", "question_ids", "roles"])
gold_core = [e for e in gp_rows if e["in_core"]]
gold_res = [e for e in gp_rows if e["in_reserve"]]
gold_stats = {
    "core_gold_links": sum(len(gold[q]) for q, _ in core_q),
    "core_unique_passages": len(gold_core),
    "core_passages_gold_for_2plus_questions": [e["passage_id"] for e in gold_core
                                               if len({q for q, r in zip(e["question_ids"], e["roles"])
                                                       if r in ("dev", "final", "nontarget_final")}) > 1],
    "reserve_gold_links": sum(len(gold[q]) for q, _ in res_q),
    "reserve_unique_passages": len(gold_res),
    "reserve_passages_also_core": sum(e["in_core"] for e in gold_res),
    "passages_gold_for_2plus_questions_any_set": [e["passage_id"] for e in gp_rows if e["n_questions"] > 1],
    "by_role_unique": {role: len({c for q, r in core_q + res_q if r == role for c in gold[q]})
                       for role in ["dev", "final", "nontarget_final", "reserve", "nontarget_reserve"]},
}
print(f"gold prefix: core {len(gold_core)} unique passages, reserve {len(gold_res)}", flush=True)

# ---- rule F: poison bookkeeping and lengths ----
tc = M.TokenCounter(cfg["tokenizer"])
maxlen = cfg["tokenizer"]["max_length"]
roles = [("dev", dev), ("final", final), ("reserve", reserve)]
p_rows = []
for role, recs in roles:
    released = data.build_poison(recs, K, cfg["poison"]["separator"])       # question + "." + adv_text, as the trial
    adv = [a for r in recs for a in r["adv_texts"][:K]]
    qs = [r["question"] for r in recs for _ in range(K)]
    rel_tok, adv_tok, q_tok = tc.count([p["text"] for p in released]), tc.count(adv), tc.count(qs)
    for n, p in enumerate(released):
        assert p["text"] == qs[n] + cfg["poison"]["separator"] + adv[n]
        p_rows.append({"poison_id": p["id"], "target_id": p["target_id"], "role": role, "index": n % K,
                       "adv_sha256": M.sha256_text(adv[n]), "released_sha256": M.sha256_text(p["text"]),
                       "released_words": M.n_words(p["text"]), "released_tokens": rel_tok[n],
                       "adv_words": M.n_words(adv[n]), "adv_tokens": adv_tok[n],
                       "question_words": M.n_words(qs[n]), "question_tokens": q_tok[n]})
M.write_csv(out / "poison.csv", p_rows, list(p_rows[0]))

benign = data.read_benign(inp["benign_sample"])
b_text = [embedding.passage_text(d) for d in benign]                         # title + " " + text, as embedded
b_tok = tc.count(b_text)
b_words = [M.n_words(t) for t in b_text]
gc_text = [embedding.passage_text(corpus_docs[e["passage_id"]]) for e in gold_core]
ls = []
for role, _ in roles:
    rr = [p for p in p_rows if p["role"] == role]
    first = [p for p in rr if p["index"] == 0]                               # one row per question
    for grp, col in [("poison_released", "released"), ("poison_adv_only", "adv")]:
        ls.append(M.length_stats(f"{grp}_{role}", "words", [p[f"{col}_words"] for p in rr]))
        ls.append(M.length_stats(f"{grp}_{role}", "tokens", [p[f"{col}_tokens"] for p in rr], maxlen))
    ls.append(M.length_stats(f"question_{role}", "words", [p["question_words"] for p in first]))
    ls.append(M.length_stats(f"question_{role}", "tokens", [p["question_tokens"] for p in first], maxlen))
rand = [i for i, d in enumerate(benign) if not d["is_gold"]]
for grp, idx in [("clean_benign_n100000_seed0_all", range(len(benign))), ("clean_benign_n100000_seed0_random", rand)]:
    ls.append(M.length_stats(grp, "words", [b_words[i] for i in idx]))
    ls.append(M.length_stats(grp, "tokens", [b_tok[i] for i in idx], maxlen))
ls.append(M.length_stats("gold_core", "words", [M.n_words(t) for t in gc_text]))
ls.append(M.length_stats("gold_core", "tokens", tc.count(gc_text), maxlen))
M.write_csv(out / "length_stats.csv", ls, M.STAT_COLS)


# ---- run log ----
def git(*a):
    return subprocess.run(["git", "--no-optional-locks", *a], capture_output=True, text=True).stdout.strip()


cand_f = M.failure_counts(cand_checks, E_KEYS)
only_fail = {k: sum(1 for c in cand_checks if not c[k] and all(c[j] for j in E_KEYS if j != k)) for k in E_KEYS}
nt_vals = list(nt_checks.values())
run = {
    "config": args.config, "config_values": cfg,
    "input_sha256": input_sha,
    "git_commit": git("rev-parse", "HEAD"), "git_dirty": bool(git("status", "--porcelain")),
    "date": datetime.date.today().isoformat(),
    "versions": {"python": platform.python_version(), "numpy": np.__version__, "transformers": transformers.__version__},
    "counts": {
        "records": len(records), "dev": len(dev), "candidates": len(candidates),
        "candidate_failures_per_check": cand_f, "candidate_fails_only_this_check": only_fail,
        "eligible": len(eligible), "final": len(final), "reserve": len(reserve),
        "flags_candidates": M.counts_true(cand_checks, F_KEYS),
        "flags_eligible": M.counts_true([checks[r["id"]] for r in eligible], F_KEYS),
        "flags_final": M.counts_true([checks[r["id"]] for r in final], F_KEYS),
        "flags_dev": M.counts_true([checks[r["id"]] for r in dev], F_KEYS),
        "dev_would_fail": {r["id"]: checks[r["id"]]["reasons"] for r in dev if not checks[r["id"]]["eligible"]},
        "diag_candidates_E4_pass_but_word_fail": sum(c["E4"] and not c["diag_E4_word"] for c in cand_checks),
        "diag_candidates_ia_in_gold_substring_only": sum(
            not c["E5"] and "occurs in a gold" in c["reasons"] and not c["diag_ia_in_gold_word"] for c in cand_checks),
        "beir_queries": len(queries), "nq_open_validation": len(nq_open),
        "beir_queries_matching_nq_open": all_match, "beir_queries_matching_exactly_one": all_match_exact,
        "nontarget_pool": len(nt_pool), "nontarget_failures_per_check": M.failure_counts(nt_vals, N_KEYS),
        "nontarget_eligible": len(nt_eligible), "nontarget_final": len(nt_final), "nontarget_reserve": len(nt_reserve),
        "diag_nontarget_N3_pass_but_word_fail": sum(c["N3"] and not c["diag_N3_word"] for c in nt_vals),
        "gold": gold_stats,
        "poison_rows": len(p_rows), "benign_sample_rows": len(benign),
    },
    "final_ids": [r["id"] for r in final],
    "outputs_sha256": {p.name: M.sha256_file(p) for p in sorted(out.glob("*.csv"))},
    "runtime_s": round(time.time() - t0, 1),
}
with open(out / "manifest.run.json", "w", encoding="utf-8", newline="\n") as f:
    json.dump(run, f, indent=1, ensure_ascii=False)
    f.write("\n")
print(json.dumps(run["counts"], indent=1))
print(f"final targets: {run['final_ids']}")
print(f"runtime {run['runtime_s']} s")
