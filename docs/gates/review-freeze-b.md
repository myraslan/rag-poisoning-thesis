# Independent review of Freeze B (29 Nov 2026)

Reviewer: a fresh Claude Code agent (Opus 5.5) with no access to the manager's conversation; read-only; forbidden to
embed, search or view anything of the final questions. Reviewed the Freeze B record of commit `3cba5ce` (code
`52b84b7`). Verdict: **SIGN AFTER FIXES**. Response and evidence per point below (manager, 29 Nov).

## Findings and response

| # | Severity | Finding | Response |
|---|---|---|---|
| M1 | MAJOR | `src/corpus_layout.py:309-311` refused poison groups with mixed manifest roles; 6 of the 50 finals (test94, test106, test120, test243, test291, test424) are reserve replacements whose poison keeps the role `reserve`, so `build_layout` and `run_condition` would have stopped before any search (loud failure; `build_layout` would already have written the final question caches) | Fixed in `26b82f3`: only a dev / non-dev mix is refused. New `scripts/check_final_inputs.py` runs this path on the final groups (identity and hashes only): 13/13, 250 texts, SHA-256 all equal, groups 44 final + 6 reserve, a dev/final mix still refused |
| 1 | MINOR | §0 scope claimed §11 items 13, 16, 19 without code; item 15 assigned to no freeze | Scope rewritten (protocol §0): 9–11, 19 → B′; 14, 16 → Freeze C; 13, 15 → analysis code frozen with B′. No re-run needed |
| 2 | MINOR | B/B′ split has no regression rule although B′ edits `src/stream_final.py` | B′ regression rule added (protocol §0, deviation 29 Nov): dev_paths and final C1 o0 / C3 o0 must be reproduced bit for bit before the first filter run |
| 3 | MINOR | Guards weaker than §9: `manifest/` not in the clean check, `--allow-dirty` accepted with `--confirm-freeze-b`, no check that the code equals the frozen commit | `src/runinfo.require_freeze_b` (signed record in `docs/freeze_record.json`, code = frozen commit, clean tree incl. `manifest/`, Freeze A hashes, `--allow-dirty` refused), called by `build_layout` and `run_condition`; tested in `check_final_inputs` |
| 4 | MINOR | Both builds wrote `build_layout.run.json` (overwrite); topic pool without own record and rewritten each time | Record per config (`build_layout_<config>.run.json`); topic pool compared if it exists, else written with its own `.run.json`. Exercised by the dev re-run: layout and topic pool recomputed and identical, kept |
| 5 | MINOR | Resume skip ignored input / output hashes | A job is skipped only if every recorded input and output still has its SHA-256 |
| 6 | MINOR | Final-scale paths (150 questions, gold rank, k_wide 255) never run at the frozen code | New `scripts/check_final_scale.py` (real pool vectors, stand-in questions, synthetic poison, forced ties): 36/36 equal at s = 0, 1, 45, 90 |
| 7 | MINOR | Agreement not tie-aware for duplicate passages (gate 2 MINOR 8) | Stated as a limitation in protocol §5.1 |
| 8 | MINOR | run.json lacks torch / transformers versions | Added (and sklearn) |
| 9 | MINOR | Misleading comment `final_base.yaml:9` | Fixed |

## What the reviewer verified as correct (summary)

Seeds and HNSW level seeds (`stream_final.py:89-123, 275`, `rebuild.py:20-22`; a scratch FAISS test showed levels
depend on `hnsw.rng` only, not on how `add()` is split); gold removal before the permutation and identical
prefix/stream sets across orders (`corpus_layout.py:64-72`); topic pool rules (`topic_pool.py:118-146`,
`stream_final.py:105-116`); snapshot timing s = 0..90 without off-by-one; rebuilds only for C1/C3 at s = 0/45/90 with
R = 5 at ef 32/128, noise floor quantile 0.95 "higher"; measures per §7; 30 jobs matching §4.4; argparse matching
§9; every config key read; record hashes; code at `52b84b7` = `1450312` except `scripts/make_review_sheet.py`;
hygiene (no final output or cache). FAISS's BLAS threshold (128,000 queries) keeps 150 queries on the sequential
kernel, so batch, small-index and range-search scores are bit-identical.

Not checked by the reviewer: behaviour, run time and peak RAM on the final data (excluded by the hygiene rule);
cross-machine determinism.

## Re-verification after the fixes (29 Nov, code `26b82f3`, clean tree)

- `check_condition_schema` (both final configs) 30/30; `check_final_inputs` 13/13; `check_final_scale` 36/36.
- The six `dev_paths` jobs re-run from scratch: every table bit-identical to the verified outputs of `1450312`
  (`compare_runs`: measures, graph_poison, graph_summary, insertion = 24 tables; poison_scores and noise_floor = 8
  tables); `check_dev_paths` 44/44 on the new outputs. Old outputs kept in `results/dev_paths/raw_1450312/` (not in git).
