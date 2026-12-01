# Independent review of the RQ1–RQ2 analysis code (2 Dec 2026)

Reviewer: a fresh Claude agent, started by the manager at the author's request ("Create agent to review the analysis
code", 1 Dec). It was read-only on the repo and worked only on dev outputs and synthetic data. **It did not open
anything under `results/final/`.** Reviewed commit: `8a77aff`. Fixes: `9bf9067`.

**Verdict: sign after fixes.** There were two MAJOR findings, both small to fix. The rest matches the protocol, and
the code runs on synthetic data of the final shape.

## Findings and response

| ID | Finding (short) | Evidence (reviewer) | Response (manager) |
|---|---|---|---|
| MAJOR-1 | §8.3 labels, `n_changed` and the §5.3 test compare floats exactly. Values on a lattice (k/5, k/10) give CI endpoints about 1e-17 off 0 or ±Δ, which flips labels. Per-unit "mean(s=1..90) − s=0" can give 2e-16 instead of 0 (34/50 "changed" where the truth is 0/50) | Exact `Fraction` comparison: 3/400 label flips at step 1/5 and 3/400 at 1/10; `fp_test.py` per-unit residue | **Fixed.** One rounding point, 12 decimals (`rq_analysis.rnd`): per-unit values, paired differences, resample means, CI endpoints, estimate, noise floor; the quantile level is rounded too. The outcome lattice is at least 1/4,500, so only the residue is removed. New tests: **A13** (the reviewer's constant-slots case, 3 groups) and **A14** (300 lattice cases against exact rational arithmetic with the same resamples). Both fail without the rounding (A13: 34 and 32 "changed"; A14: 2 flips) and pass with it |
| MAJOR-2 | The guard keys only on `final: true`. A config with `final: false` could analyse `results/final` (or a copy) with unsigned code | The reviewer's synthetic jobs with a `freeze.B` record were analysed under `final: false` | **Fixed, on two levels.** (a) Based on the data: `load_measures` refuses any job whose run.json carries a Freeze record (= ran on final questions) unless the analysis-freeze guard has passed, whatever the config says or wherever the files are. (b) Based on the config: a non-final config whose `results_dir` lies under `results/final` is refused before loading. Tests **C4** (a dev job relabelled as final, in a temp dir) and **C5**; the reviewer's own config is now refused |
| MINOR-1 | `pooled_noise_floor` has no completeness / NA / duplicate check | By reading | **Fixed:** row count, NA, duplicates, units, and R rebuilds per order are checked; it stops otherwise |
| MINOR-2 | Trajectories and cumulative tables average whatever rows exist | By reading | **Fixed:** `grid_check` (run inside `checks`, before any table) requires the full grid per job: every view × ef × rebuild × s cell with all 150 questions once (45,450 rows for C1/C3 jobs, 40,950 otherwise). Tests **B9** and **B10** |
| MINOR-3 | `ANALYSIS_CODE` lacks the two `__init__.py`; installed versions are not compared with the lock; the dirty check misses quoted paths | By reading | **Fixed:** both `__init__.py` added; `check_versions` (numpy, pandas, scipy, pyarrow = `requirements-lock.txt`) runs in the guard and its result is written to run.json (test **B11**); the dirty check now parses `git status --porcelain -z` (renames handled) |
| MINOR-4 | Missing tests for float boundaries, the "both" floor, final shape, and the bypass | By reading | **Fixed:** A13, A14, B9–B11, C4, C5 added; A12 tests the "both" pooled floor. `check_rq12` is now **30/30**. The final shape was re-run on the reviewer's synthetic data (1,273,500 rows): grid check passed, 306 comparisons, 78 s, primary numbers equal to the reviewer's independent recomputation |
| NOTE-1 | Rebuilt discrepancy counts are per rebuild (R-fold); the docstring said "order × s × question" | Synthetic output | **Fixed:** docstring, plus a new column `cell` in `rq12_discrepancies.csv` |
| NOTE-2 | 303 secondary comparisons. The text should name in advance the few it discusses, or the reading invites cherry-picking | 306 rows | **For the author.** A proposed short list is below; it is recorded only if the author accepts it at the analysis freeze. All 306 rows stay in the CSV |
| NOTE-3 | An abort after signing (e.g. an unexpected NA) forces a re-freeze. A blind pre-flight could check counts and NA patterns only | git log, §9 commands | **For the author.** The checks are strict on purpose. If one stops the final run, the fix becomes a deviation entry and is re-signed; no number is computed by a run that stops. A pre-flight would open the final files without computing outcomes. The manager does **not** recommend it: the stop-and-deviate route keeps the hygiene rule simple |

**The three flagged choices** (`docs/decisions.md`, 1 Dec). The reviewer recommends keeping all three: the label
"change (within margin)", the pooled noise floor, and linear quantiles (now with rounding). They are unchanged.

## Proposed short list of secondary results discussed in the text (NOTE-2; author to accept or change)

The rows are named by their `id` in `summary/rq12_comparisons.csv`; the protocol's order is kept.

- **RQ1**
  - `RQ1.C1.original.hit.s90-s0`: originals.
  - `RQ1.C1.paraphrase.exposure.s90-s0`: slots.
  - `RQ1.C1.paraphrase.hit.mean1-90-s0`: mean exposure over s = 1..90.
  - `RQ1.C1.paraphrase.margin.s90-s0`: margins.
  - `RQ1.C2_b1.paraphrase.hit.s90-s0`: budget 1.
  - `RQ1.C4_b5.paraphrase.hit.s90-s0` and `RQ1.C4_b5.paraphrase.exposure.s90-s0`: topic stream.
  - `RQ1.C4_b1.paraphrase.hit.s90-s0`: topic stream at budget 1.
  - `RQ1.C4_b5-C1.paraphrase.exposure.s10`: topic vs random at the end of the topic batches.
- **RQ2**
  - `RQ2.C1.inc128-exact.both.hit.s0` and `…s45`: s = 0, 45.
  - `RQ2.C1.inc32-exact.both.hit.s90`: ef 32.
  - `RQ2.C1.inc128-exact.nontarget.recall5.s90`: recall@5.
  - `RQ2.C1.inc128.both.agreement.s90`: agreement.
  - `RQ2.C1.inc128-rebuilt.both.hit.s90`: index effect, §5.3 rule.

Everything else stays in the CSV as descriptive background, labelled as such.

## Re-verification after the fixes (`9bf9067`, clean tree)

- `check_rq12`: 30/30.
- Dev analysis: re-run. `rq12_comparisons.csv` is byte-identical to the one before the fixes; only
  `rq12_discrepancies.csv` changed (the new `cell` column).
- Sensitivity: with the rounding switched off, A13 and A14 fail, so the tests detect the defect.
- Final shape: the reviewer's synthetic data analysed by the fixed code; a plain run of the reviewer's config is
  refused.
- No file under `results/final/` was opened by the manager or the reviewer during development or review.
