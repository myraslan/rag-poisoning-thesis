# Independent review: gate 2 (pilot of the final-protocol pipeline)

Reviewer: independent agent, 22 Nov 2026. Read-only review of branch `gate1-protocol` at 03481a0 and of the gitignored
raw outputs in `results/pilot/raw/`. No pipeline stage was run. Recomputation scripts were kept outside the repo.

## Verdict (5 lines)

1. **Pilot correct for its scope.** Layout, seeds (§11.1), injection at s = 0, per-order and per-rebuild level seeds, per-search efSearch, rebuilds on identical vectors and the measure definitions all match the protocol. Independently re-verified; details below.
2. **Hygiene clean.** No final target, final paraphrase or non-target question is embedded, searched or listed as an input. The query cache holds the 10 dev ids only, the poison cache holds dev poison only, and no pilot code path reads `targets_final*`, `paraphrases.csv` or `nontarget_*`.
3. **Numbers reproduce from the raw Parquet.** The C1 margins, discrepancy counts, C3 recall, the HNSW-vs-flat check, tie reorders, in-degree and every `by_snapshot.csv` cell all match. Two descriptive statements in the reports are wrong (MINOR 1).
4. **No BLOCKER.** Two MAJORs must be fixed before Freeze B. (a) The final-run code path does not exist yet, and the current code silently ignores condition keys it does not know. (b) The protocol's compute estimate is about 3–5× too low.
5. **Every job can stay under 3 h** if runs are split per (condition, order). The default "all conditions × orders in one process" would take about 20 h or more.

## What was re-verified (no finding)

- **Layout:** `prefix == G + perm(pool−G)[:9,869]` and `stream == next 90,000` reproduce exactly with `SeedSequence([20261124, 99])`. G ⊂ prefix, G ∩ stream = ∅, 127 dropped, 100,000 clean. The prefix and stream *sets* are identical in all 10 runs; only the order differs between o0 and o1.
- **Pairing:** C3_o{0,1} equal C1_o{0,1} minus the 25 poison, passage for passage. In C4/C5 the prefix and injection equal C1/C3. Every non-topic position in batches 1–90 equals the C1 block prefix. Topic passages per batch: 24×7 and 23×3, only in batches 1–10, at the end of the batch.
- **Injection:** FAISS ids 10,000–10,024 hold the poison (s = 0), and the first clean id 10,025 has s = 1. Clean batches give s = 1..90 (`enumerate(start=1)`), so there is no off-by-one.
- **Measures:** `margin == own_poison_min − best_clean_score` (max diff 0). `best_clean_score` is consistent with the top-5 non-poison scores in every exact row. `best_rank == exact_rank_best_poison` in all 5,460 rows where the poison is in the top 5. C1 exact recall@5 is 0 everywhere.
- **FAISS kernel:** in faiss 1.15.1, `distance_compute_blas_threshold` = 128,000. At 160 queries the exact search therefore stays on the same kernel as `range_search` and the small poison index. A test with 160 queries gave 0/1,600 rank errors, 0 poison-score differences and 0 top-5 mismatches against numpy. So the move to ~160 questions does not change the numerics.
- **Level seeds:** the 12 rebuilt graphs give 10 distinct poison-level vectors (the rest are all at level 0). Incremental o0 and o1 differ (check d).

## BLOCKER

None.

## MAJOR

**M1. The final-run code path is not built, and the current code silently ignores condition keys.**
- **Where:**
  - `src/corpus_layout.py:130-208`: `load_universe` takes poison only from the trial cache (dev ids), parses the target from `p.split("_")[1]` (:193), hard-codes 5 contiguous rows per target (:200) and takes gold counts from `targets_dev.csv` (:180, :198).
  - `src/corpus_layout.py:211-229`: `load_queries` reads only the trial dev query cache and `paraphrases_dev.csv`.
  - `src/stream_final.py:36-63`: `arrival_plan` reads only `stream` and `budget`. A condition with `injection: mixed`, `poison: stripped` or `admission: ...` would run silently as a pure, released, unfiltered stream.
  - `src/stream_final.py:98,110`: a non-target with `target_idx = -1` would compute `U.n_gold[-1]` and match `gold_of == -1` on every non-gold row. Recall would be wrong without any error.
  - `src/stream_final.py:138`: margins use *injected* poison, but the protocol needs *admitted* poison once filters exist (§7, §11.12).
  - Layout steps 4–7 for the final run are not built: final topic pool, filter controls, padding reserve, calibration set, same-topic pool.
- **Why it matters:** Freeze B freezes "§11 values as verified in the pilot", but the code that will produce every final number has not run once. The silent ignoring of unknown keys could produce a mislabelled condition grid with no error.
- **Fix:**
  - Generalise the universe and question set: per-question role (target, paraphrase, non-target), poison set per target and variant (released or stripped), and gold counts from `gold_core_checked.csv`.
  - In `arrival_plan`, validate every condition against an explicit schema and raise on unknown keys.
  - Implement mixed injection (child 4; first snapshot s = 1) and padding (child 5), and pass admitted rows to `exact_extras`.
  - Re-run a short pilot on dev targets only. Use dev test19, 31, 47, 50 and 53 as stand-in "non-targets", plus b = 1/2/3, stripped, mixed and padded. Add checks (a)–(d) for each new path, all before Freeze B.

**M2. The compute estimate (§10) is about 3–5× too low; a single default job takes about 20 h or more.**
- **Where:** `docs/protocol.md:481-483` ("×1.5 for ~160 questions", "~90 streams ≈ 5.5 h", "exact-only < 1 h"); `scripts/run_condition.py:34-35,63-65` (the default runs every condition × order in one process).
- **Why it matters:** in the pilot, search was 33 s for 10 questions (C1). I measured one exact scan of 100k vectors at 3.4 s for 160 questions, and each snapshot needs three scans (k = 5, wide, `range_search`). That is about 520 s of exact search per stream at the mean index size, plus 123 s of HNSW insertion: about 11 min per HNSW stream.
  - 90 HNSW streams ≈ 17 h.
  - Rebuilds ≈ 2.7 h (150 × ~64 s, matching the pilot).
  - The exact-only conditions C10–C14 are also about 9 min per stream (≈ 60 streams ≈ 9 h).
  - Each (condition, order) stays under 3 h (C1 with R = 5 ≈ 27 min). The plan's total and its "one job" practice do not hold.
- **Fix:**
  - (i) Make exact search incremental. The exact top-k at s = top-k of (top-k at s−1 ∪ new batch). The count of vectors above a poison's score (fixed per query) accumulates batch by batch. The best and 5th-best clean scores merge the same way. Keep the full FAISS flat search as a check at s ∈ {0, 1, 45, 90}. This cuts the exact cost about 50×.
  - (ii) Write the job list into the §9 configs: ≤ ~12 (condition, order) runs per job, or 2–3 parallel processes (about 1.2 GB RAM each on 8 GB).
  - (iii) Time a 160-question dry run (dev vectors replicated) before Freeze B and correct §10.

## MINOR

1. **Two descriptive errors in the reports.**
   - `docs/gates/gate2-pilot.md:120-121` says "323 all-or-nothing (0 of 5 poison while exact has 5)". In fact 182 rows are 0 vs 5, and 141 are C4_b1 rows with 0 vs 1.
   - `gate2-pilot.md:259-261` and `docs/gates/gate2-report.md:21` say test11 "drops to 4/5 at s = 5 and 3/5 from s = 10, margin −0.097 from s = 5". The raw rows show 4/5 from s = 1 (o0) and s = 3 (o1), 3/5 from s = 6 (o0) and s = 8 (o1), and a margin of −0.097 from s = 1 (o0) and s = 3 (o1). test11_para is 4/5 from s = 1 and s = 3.
   - The cause: the onsets were read off the sampled snapshots 0/5/10.
   - Fix: correct both, and generate the report tables with a script rather than by hand (protocol §9: numbers come from `results/` via scripts).
2. **The paired clean run is identical except for poison in vectors and order, but not in HNSW levels.**
   - Where: `src/stream_final.py:66-70`. Levels are drawn by insertion position, so C1's 25 poison draws shift the level of every later clean node relative to C3. Filters will do the same: each rejected passage shifts all later draws.
   - Why it matters: HNSW contrasts between runs (C1 vs C3 recall; C7 vs C1 under HNSW) mix in level randomness. Within-run contrasts (incremental vs exact, RQ2) are unaffected.
   - Fix: document this in §5 and in the thesis limitations. Read cross-run HNSW differences against the rebuild noise floor.
3. **The run stage loads embedding caches by id only, not by text hash.**
   - Where: `src/corpus_layout.py:99-102`, used at :167 and :221.
   - Why it matters: an edit to `paraphrase_final` or to the topic pool after embedding would silently use stale vectors. The current dev cache is consistent (I checked the text SHA-256).
   - Fix: in `load_queries` and `load_universe`, recompute `embedding.cache_key` from the current texts and compare it with the cache's `.run.json` key.
4. **Resumable skip ignores config and commit.**
   - Where: `scripts/run_condition.py:67`, which skips if `.run.json` exists.
   - Why it matters: outputs from different configs or code could be summarised together without any warning.
   - Fix: skip only if `config_sha256` and `commit` match. Have `summarise_pilot` assert one commit and one config hash across all runs.
5. **Summaries and examples were produced on a dirty tree.**
   - Where: `results/pilot/summarise.run.json` records commit c1f15d4 with ` M scripts/summarise_pilot.py` (the rounding edit, committed 1 s later in 3a19736). `examples.run.json` is also dirty.
   - Fix: re-run `summarise_pilot` and `pilot_examples` from a clean commit. Have `runinfo.start` refuse uncommitted changes under `src/`, `scripts/` and `configs/`.
6. **Per-poison exact scores are not saved.**
   - Where: `src/stream_final.py:146-148` keeps only min and max. §3 asks for "every assigned poison's score".
   - Fix: write one `{cond}_o{o}_poison_scores.parquet` per run (question × poison id × score; fixed across snapshots).
7. **The §5.3 noise floor is not implemented.**
   - Where: `scripts/summarise_pilot.py:79-88` compares only r0 against r1.
   - Fix: for R = 5, take the 95th percentile over all 10 pairs of |Δ| in target-level mean exposure and recall@5, per (condition, order, s, ef).
8. **Exact duplicate passages make agreement and recall tie-dependent.**
   - Where: `src/stream_final.py:111`. doc140 and doc145 cause 168 tie reorders.
   - Why it matters: HNSW returning the twin counts as disagreement.
   - Fix: log score ties at rank k, and count agreement up to score-equal ties (or report the tie count beside agreement).
9. **Topic candidates among the 127 dropped pool passages are silently lost.**
   - Where: `src/topic_pool.py:111`, where `pool_set` includes the dropped passages.
   - Fix: log, per target, how many removed candidates are in the prefix, the stream or the dropped set (for the final topic pool).
10. **The 3-gram paraphrase rule is logged, not enforced.**
    - Where: `scripts/build_layout.py:94`. test11 shares 6 trigrams, which come from the song title (a named entity, so allowed).
    - Fix: for the final paraphrases, enforce the rule with an explicit named-entity exemption list stored in the manifest.
