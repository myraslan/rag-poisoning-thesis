# Progress log (manager)

Newest entries at the bottom. Times are local (Berlin).

## Sun 22 Nov 2026

- Gate-1 package finished on branch `gate1-protocol` (protocol v3, review + response, manifest, literature notes,
  meeting notes, English brief). See `docs/gates/gate1-report.md`.
- Target and paraphrase check done by the manager on the author's instruction (6 targets replaced in reserve order;
  4 paraphrases edited, 3 written). Record: `manifest/review_sheet.md`.
- Author's instruction (evening): continue autonomously while the author sleeps; record changes and progress.
- Started branch `exp-pilot` (from `gate1-protocol`): experiments agent building the final-protocol pipeline and
  running the pilot on dev targets test1/11/16/20/21 (C1 + C3, orders 0–1; topic stream if time allows).
- Started branch `lit` (separate worktree in `.claude/worktrees/`, hidden from the main tree via `.git/info/exclude`):
  literature agent writing notes for the gap re-check's "what to add" papers, searching for the DRS paper, a quick
  gap-risk pass, and `docs/literature/corrections.md` (the 13 corrections).
- Started branch `text` (worktree `.claude/worktrees/text`): text agent writing outlines only (thesis skeleton with
  word budgets, literature-review and methodology outlines, glossary, style guide). No chapter prose: the author
  writes first drafts.
- Text agent done (branch `text`): `docs/thesis/` skeleton (30,000 words: Intro 2,000; Background 2,500; Lit review
  4,500; Methodology 6,500; Results 8,000; Discussion 5,000; Conclusion 1,500), outlines for literature review and
  methodology, glossary (~120 terms), style guide. Defaults set by the manager for the author's style questions (the
  author can overrule): British spelling (as in the proposal); impersonal voice ("this thesis"); sequential numbering
  of figures, tables and code snippets (Iliev: "Code snippet 1, 2, 3"); trial described in Methodology §4.11;
  abbreviations expanded again at first use in the main text (the abstract does not count); abstract outside the
  word count (to confirm against the SRH template).
- Pending protocol fixes from the text agent's report (to apply when the pilot agent is done, to avoid git collisions
  in the main tree): Freeze A record must hash `manifest/targets_final_checked.csv` (not `targets_final.csv`);
  rename flags F1/F2 (clash with F1 score); note t (proposal) = s (protocol) and avoid G for both gold set and graph;
  the retrieval-time-monitor deadline is the 12 Jan gate (plan), not 17 Jan (proposal).
- Literature agent done (branch `lit`, merged into `gate1-protocol`): 19 new notes; DRS found (Xian, Wang, You & Qi,
  unpublished ICLR 2025 submission; offline pre-ingestion covariance filter with a query-local reference; PDF needs a
  manual browser download); gap-risk search found no new overlapping work after 16 Nov; Black-Hole v3 (Oct 2026)
  has a clean-growth-after-injection experiment (untargeted poison, retrieval only) that the 16 Nov re-check missed;
  `docs/literature/corrections.md` (13 + 14 corrections); reading priority in `docs/literature/README.md`.
- Fixed in protocol and meeting notes: DRS wording (was wrongly "query-time"); Black-Hole v3 added to the gap
  statement's caveats; Freeze A hashes `targets_final_checked.csv`; flag names, s = t, monitor decided 12 Jan.
- `text` branch merged into `gate1-protocol` (`docs/thesis/`).
- Pilot agent (branch `exp-pilot`) progress so far: pipeline modules, pilot config and 5 blind dev paraphrases, pre-run
  checks (determinism, injection position, numpy exact top-5, level seeds) all passed; run in progress.
- Progress log moved from the main tree to `gate1-protocol` to keep the pilot branch clean.

## Sun 22 Nov 2026 (morning)

- 05:14: the pilot agent stopped on the 5-hour usage limit (reset 07:50). Done before the stop: C1 orders 0 and 1,
  C3 order 0 (each ~9 min); C3 order 1 was cut off after writing only its run.json. A bug (empty poison-graph table
  for clean runs) had crashed C3 once and was fixed in fe960d5 before the cut-off.
- 11:35: pilot agent resumed with instructions to re-run C1/C3 at one clean commit, add C4/C5 if they fit, summarise,
  write the pipeline walkthrough and the gate-2 report.
- Pilot finished (10 runs from commit a2698a4, ~55 min; all checks passed). Manager recomputed the C1 headline numbers
  from the raw Parquet files: identical. `exp-pilot` merged into `gate1-protocol` (AI-log conflict resolved by keeping
  both sides). Gate-2 one-page report: `docs/gates/gate2-report.md`; agent's full report: `docs/gates/gate2-pilot.md`.
- Independent review of the pilot (`docs/gates/review-gate2.md`): no blocker; pilot correct and hygienic; numbers
  reproduce. Two descriptive errors in the gate-2 reports corrected (test11 burial starts at s = 1 / s = 3; the
  "323 all-or-nothing" split). MAJOR for Freeze B: (M1) code for filters, mixed batch, stripped poison and
  non-targets does not exist yet and unknown condition keys are silently ignored; (M2) protocol §10 compute estimate is
  3–5× too low (~17 h HNSW streams + ~9 h exact + ~2.7 h rebuilds at ~160 questions) unless exact search is made
  incremental (top-k merge per batch, ~50× cheaper). Both go into the Freeze-B engineering task.
- Main tree switched to new branch `exp-final` (from `gate1-protocol`). Experiments agent started on the Freeze-B
  engineering: generalise the code for C1–C6 and non-targets (raise on unknown condition keys), incremental exact
  search (must be bit-identical to full search), review minors (text-hash embedding cache, resumable skip keyed by
  config+commit, per-poison scores, R = 5 noise floor), final configs (not run), dry-run timing with ~160 stand-in
  NQ questions (no final question is searched before Freeze B), pilot C1 o0 must reproduce exactly. Filters (C7–C14)
  stay in week 6 as planned.
- 14:20 status of the Freeze-B engineering (branch `exp-final`, 7 commits): incremental exact search is
  bit-identical to a full IndexFlatIP search (incl. a synthetic tie-heavy check); the pilot C1 order 0 re-run with the
  new code is identical to the gate-2 outputs; condition schema raises on unknown/unimplemented keys; final configs
  C1–C6 written (45 jobs = condition × order), not run. Dry run with 160 stand-in questions and R = 5 rebuilds: one C1
  job 19.4 min (rebuilds 16 min of it); projection for all of C1–C6 ≈ 5.4 h of laptop time, longest job ≈ 20 min
  (the review's ~20 h estimate was for the old full-rescan exact search). Dev-target runs of the new code paths
  (budgets, stripped poison, topic stream, non-target handling) were still running.
- Freeze-B engineering finished (`exp-final`, 9 commits, merged into `gate1-protocol`). Manager re-ran the checks:
  condition schema 28/28, dev paths 42/42 (every C1–C6 path on dev targets, dev non-target stand-ins), incremental
  exact search 4,731 comparisons bit-identical. Protocol §10 compute updated (C1–C6 ≈ 5.4 h, 45 jobs, longest ≈ 20 min);
  paired-clean HNSW level-shift caveat added to §5. Final configs written, not run: they refuse to run on final
  questions without `--confirm-freeze-b`. Not built yet (week 6, raise NotImplementedError): filters, mixed injection,
  padded budgets, calibration sets.
- NEXT (needs the author): meeting with Dr. Dag and Freeze A sign-off (24 Nov) → Freeze B → final runs C1–C6.
- Meeting notes rewritten at the author's request as a problem → solution → evidence brief that can be handed to
  Dr. Dag (10 problems with adopted solutions; 4 points to confirm). Rows 8 (gold-passage rank) and the topic-pool cap
  remain proposals until the author confirms.

## Mon 23 Nov 2026

- Gold rank and topic cap (author's decisions after gate 2) implemented and verified (manager re-ran: dev paths
  61/61, schema checks passed, incremental search 0 differences; pilot C1 o0 identical). Dev topic passages per target
  now 49–50 (test1: 49, only 51 candidates). `.obsidian/` (author's editor folder) added to `.gitignore` so runs are
  not marked dirty. `docs/HANDOFF.md` updated. Waiting for the author: meeting with Dr. Dag, then Freeze A.
- Afternoon (author's requests): trial material gathered in `results/trial/` (original trial outputs and logs copied
  from `thesis-test-1`; re-run outputs regenerated with `run_pipeline.sh` at 100k and 20k: `results.csv`
  byte-identical to the trial's, every regenerated summary CSV identical to the committed one); `docs/ai-usage-log.md`
  deleted (AI-use rules set aside by the author); merged agent branches and worktrees removed (only `exp-final` and
  `main` remain); presentation brief for the 24 Nov meeting (`docs/gates/presentation-brief-2026-11-24.md`).

## Wed 25 Nov 2026

- Author's decisions: reduce the design to 9 conditions (anchored M, budgets 2/3, prefix-stripped poison, C13, C14,
  secondary cohort threshold removed; C11 = padded b = 1); topic cap 20 with same-article passages ranked by BM25;
  paraphrases regenerated with a named generator. Protocol v4, configs, code (`src/topic_pool.py`), dev checks, meeting
  and presentation briefs, deviations and decisions updated.
- Paraphrases: Claude Opus 5.5 (`claude-opus-5-5`) sub-agent, blind (question + answer only), prompt saved; round 1
  50 rows, scripted 3-gram check flagged 6 (shared phrase crossing a name's edge), round 2 fixed all 6; manual check:
  50 accepted, none edited. Mean Jaccard with gold 0.066 (22 Nov set 0.068). `manifest/paraphrase_gen/`.
- Dev topic pool with the new rule: 20 per dev target (all had ≥ 49 usable candidates).
- Dev checks with the new rule (commit 1450312, clean tree; 6 dev jobs C1, C2_b1, C3, C4_b5, C4_b1, C5, order 0):
  `check_dev_paths` 44/44 OK, `check_condition_schema` 28/28. Random-stream rows of C1/C3 identical to the pilot;
  every dev target gets 20 topic passages, same-article first and ranked by BM25; 10 topic passages per batch in
  batches 1–10; batches 11–90 identical to the pilot.
- Meeting materials rewritten against the signed proposal (four additions; proposals to Dr. Dag: framing, four
  additions, three-step freeze). Second dataset/retriever dropped from the project. Frozen reference statistics no
  longer a proposal (already in proposal §4).

## Sun 29 Nov 2026

- Project put on GitHub (private, github.com/myraslan/rag-poisoning-thesis) for review by a friend of the author;
  `main` fast-forwarded to `exp-final`; README rewritten with the 25 Nov status and a reading order for reviewers.
- **Freeze A signed by the author** (Dr. Dag ill, no reply to the author's e-mail; his confirmation pending). Recorded
  in protocol §0: commit `180c021`, SHA-256 of the three manifest files (committed blobs and working tree identical);
  deviation entry for the missing meeting. Any change Dr. Dag asks for becomes a post-freeze deviation.
- NEXT: Freeze B (§11 values and §9 commands, due Mon 30 Nov), then final runs C1–C5 (30 jobs, ≈ 4.5 h); gate 3
  (author explains the pipeline) Tue 1 Dec.
- Freeze B (scope C1–C5) prepared, awaiting the author's sign-off: configs checked against §11, seed formulas checked in
  code, `check_condition_schema` 30/30 and `check_dev_paths` 44/44 re-run on current code, no final-question output
  exists. Record (commit `52b84b7`, config hashes) and frozen commands in protocol §0 and §9; deviation for the split
  (filters frozen later as B′). Open recommendation: the author hand-checks 1–2 pilot examples (gate 2, item 3).
- Independent review of Freeze B (fresh agent, read-only, no final data): **sign after fixes**; one MAJOR (the role
  check would have crashed both final configs on the 6 reserve replacements), nine MINOR
  (`docs/gates/review-freeze-b.md`). Author approved the fixes. Fixed in `26b82f3`: role check, freeze guard
  (`runinfo.require_freeze_b`, `docs/freeze_record.json`), per-config build records, topic pool kept and recorded,
  hash-aware resume, package versions. New checks: `check_final_inputs` 13/13, `check_final_scale` 36/36. Dev jobs
  re-run at `26b82f3`: bit-identical to `1450312`, `check_dev_paths` 44/44. Freeze B record revised (protocol §0):
  code `26b82f3`, scope without §11 items 13/15/16/19, B′ regression rule. Waiting for the author's sign-off.
- **Freeze B signed by the author** ("Freeze B approved", 29 Nov). `docs/freeze_record.json` B.signed = true; protocol
  §0 row filled. Final C1–C5 runs started (layouts with `--confirm-freeze-b`, then 30 jobs).

## Mon 30 Nov 2026

- **Final C1–C5 runs done** (29 Nov 20:04 → 30 Nov 00:22, ≈ 4 h 20 min; frozen commands of §9 run in order by one
  driver, log `results/final/driver_c1_c5.log`). First start failed before any computation (system Python without
  packages; restarted with `.venv`, the same versions as the verified dev runs). 2 layout builds + 30 jobs, all exit 0.
  Integrity of all 32 `run.json`: commit `8b014b7`, dirty False, Freeze B record (code `26b82f3`, signed) included,
  every input and output SHA-256 still equal, one package-version set; layout recomputed and identical; output file
  sets as in the dev jobs (C1/C3 with noise floor). Job times: C1 and C3 ≈ 19 min, C2_b1, C4_b5, C4_b1, C5 ≈ 3 min.
  No outcome has been computed or viewed yet: the analysis code (§11 items 13, 15) is written on dev outputs and frozen
  before any thesis number is computed (§0).

## Tue 1 Dec 2026

- RQ1–RQ2 analysis code written and tested on dev outputs only (commit `8a77aff`): `src/rq_analysis.py`,
  `scripts/analyse_rq12.py`, configs `analysis_rq12_{base,dev,final}.yaml`. Per-target values averaged over
  snapshots, rebuilds, orders, variants; paired percentile bootstrap (10,000, seed 20261124); §8.3 labels; §5.3
  index-effect rule with a pooled noise floor; cumulative exposure (§7); search discrepancies (§5.2); 306 comparisons
  (2 primary). `scripts/check_rq12.py` 23/23 (synthetic known answers; primary values, noise floors, trajectories and
  discrepancies recomputed from the raw dev tables; hash check; final config refused). Choices where the protocol is
  silent: `docs/decisions.md` (1 Dec). Deviation (prepared): analysis frozen on its own before B′, for gate 4.
  `results/final` refused until the entry `analysis_rq12` in `docs/freeze_record.json` is signed. Nothing computed
  on final outputs.

## Wed 2 Dec 2026

- Independent review of the RQ1–RQ2 analysis code (fresh agent, read-only, no final data): **sign after fixes**;
  2 MAJOR (float residue at the §8.3 label boundaries; the guard could be bypassed with a non-final config), 4 MINOR,
  3 NOTE. All fixed in `9bf9067`; `check_rq12` 30/30. The new tests fail without the fixes; the reviewer's
  final-shape synthetic data runs in 78 s; dev comparison table unchanged. Record:
  `docs/gates/review-analysis-rq12.md`. Freeze entry `analysis_rq12` now points to `9bf9067` (unsigned). Waiting for the
  author: the analysis freeze and the proposed short list of secondary results.
- **Analysis freeze RQ1–RQ2 signed by the author** ("List accepted, analysis freeze approved", 2 Dec; commit `63fa0a9`,
  code `9bf9067`). Final analysis run once: `python -m scripts.analyse_rq12 configs/analysis_rq12_final.yaml
  --confirm-analysis-freeze` (77 s). Guard passed; 30 jobs, one commit `8b014b7`, clean, Freeze B `26b82f3`; full
  grid (1,273,500 rows, 50 targets, 50 non-targets); 0 score violations; package versions = lock. Summaries in
  `results/final/summary/rq12_*.csv`.
  - RQ1 primary (paraphrase exact hit, C1, s=90 − s=0): 0.000, CI [0, 0], 0/50 changed (CP upper 5.8%): **no change**.
  - RQ2 primary (inc HNSW ef128 − exact hit, C1, s=90, both variants): −0.006, CI [−0.016, 0], 2/50 changed:
    **no change**. Index effect (inc − rebuilt): −0.001, CI [−0.006, 0.002], floor 0.01: none.
  - Short list, notable: margins shrink (−0.062, CI [−0.084, −0.042], 29/50) while the hit stays; the topic stream
    lowers paraphrase slots/5 (−0.092 from s=0 to s=90, 12/50; −0.082 vs random at s=10) but not the hit; ef 32 misses
    poison (−0.046, 8/50, change within margin); incremental HNSW ef128 loses non-target clean evidence
    (recall@5 −0.06, CI [−0.12, −0.012], 7/50).

## Wed 9 Dec 2026

- Gate-4 figures (2 Dec, `1b3916b`): `docs/thesis/figures/rq12_fig{1,2,3}_*.{png,pdf}` from the frozen summaries only
  (`scripts/plot_rq12.py`), draft captions in `docs/thesis/figures/README.md`.
- Branches merged to one at the author's request: `main` fast-forwarded to `exp-final` (identical at `1b3916b`);
  `exp-final` deleted locally and on GitHub. All work now on `main`.
- Gate 4 report written (`docs/gates/gate4-report.md`), one day after the gate date: the RQ1–RQ2 numbers from the
  frozen summaries, checked against the forest plot. Open items for the author: the chapter drafts (not in the repo),
  the Gate 3 record, an independent review of the figures and report, and acceptance of the RQ1–RQ2 results.
  Weekly checks for 29 Nov and 6 Dec were missed.
- Author: the chapter drafts have not been started, and Gate 3 has not been done. Catch-up weekly check written
  (`docs/gates/weekly-2026-12-09.md`): writing about 3 weeks behind; proposed cuts C11 and the duplicate-rich controls
  (topic stream in the answer stage to be decided at Freeze C); Gate 3 proposed for Fri 11 Dec. Waiting for the author.
- Independent review of the Gate 4 report and figures (`docs/gates/review-gate4.md`): accept after fixes; no wrong
  number; 4 MAJOR findings on interpretation, confirmed by the manager and fixed in the report and the captions:
  (1) one exact-search burial: C4_b1, 1/50 targets, its paraphrase loses its only poison by s = 5 in all orders;
  (2) the recall@5 loss comes from approximate search (rebuilt ef 128 = incremental ef 128, 0.70);
  (3) on slots/5, incremental − rebuilt meets the §5.3 index-effect rule (descriptive rows; ef 128 −0.028 at
  s = 90). The figures are unchanged.
- **Gate 4 accepted by the author** (9 Dec): RQ1–RQ2 results final, with the burial case and the slot-level index
  effect as findings. **No cuts**: the full design stays; the author writes late instead. Revised dates in the weekly
  check.

## Fri 11 – Wed 16 Dec 2026

- Presentation brief for the next meeting with Dr. Dag written (`docs/gates/presentation-brief-2026-12-update.md`).
  The 24 Nov deck becomes part 1; part 2 covers the freezes, final runs, RQ1–RQ2 results and figures, and asks him
  to confirm the 29 Nov decisions. The meeting date is still a placeholder.
- Q&A with the author on the results, the figures, paired differences and the topic stream. All 50 final targets
  received exactly 20 topic passages: 733 from their own article, 267 from BM25; the lowest usable count was 46
  (test166).
- The author asked whether to raise the topic cap from 20 to 40. The manager advised against it: it would change the
  design after the analysis freeze, against protocol §1.3, and would mostly add weaker BM25 competitors. The manager
  suggested descriptive analyses of the existing data instead (burial case study, source of the passages that took
  slots). No change was made.
- 16 Dec docs check before a new chat: the HANDOFF and README status were rewritten. Whitespace-only editor changes to
  `docs/protocol.md` (frozen) were reverted; the text was unchanged.
- Open, per the author on 16 Dec: Gate 3 not done; meeting with Dr. Dag not yet held; literature review not started.
  The weekly check of Sun 13 Dec was missed. Week 6's RQ3 code was not started, so B′ and Freeze C (planned for
  about 18 Dec) will slip, and answer generation moves into the holidays (GPU risk).

## Wed 16 Dec 2026: RQ3 code (B′ candidate)

- Built: calibration, padding and control sets; global Mahalanobis, cohort, L2-norm and length filters; mixed and padded
  batches; exact-only runs; per-passage admission log; configs for C7–C9 (30 jobs) and C11–C12 (20 jobs); the B′ guard;
  the filter controls. Walkthrough `docs/walkthrough/filters.md`, choices in `docs/decisions.md`.
- Tested away from the project machine (Linux, same package versions, no GPU):
  - `check_filters` 27/27; `check_condition_schema` 41/41;
  - the 10 RQ3 development jobs, full length, with STAND-IN calibration and padding passages taken from the stream,
    because the real ones are not embedded yet: `check_dev_filters` 83/83 (before the review fixes, which do not touch
    the filter or stream code). Their numbers mean nothing and are not results;
  - the set draw on the real corpus (16,000 texts, same file when repeated) and `check_filter_data` 18/18, with random
    vectors in place of the embeddings;
  - old code (`7c2db69`) against the new code on the same machine: the six `dev_paths` jobs, full length, 32 tables
    bit-identical.
- Independent review: sign after fixes; 3 MAJOR, 7 MINOR, 3 NOTE. All fixed except two that need the author
  (`docs/gates/review-b-prime.md`).
- Found on the way: the old clean-tree guard could miss one modified file. No earlier result is affected
  (`docs/decisions.md`).
- **Pending on the project machine:** `python -m scripts.run_b_prime_checks` (real embeddings, dev runs, and the
  bit-for-bit regression that protocol §0 requires, including final C1 o0 and C3 o0). Linux does not reproduce the
  Windows outputs bit for bit (scores differ by about 1e-7), so this step cannot be done elsewhere.
- No final question was searched and no filter result on final data or on the control batches was computed.
- Author, 16 Dec: separate freezes for the RQ3 analysis and the consensus check; C11_none added (5 final jobs, 1 dev
  job); Gate 3 postponed, no longer blocking. After the change: `check_dev_filters` 92/92 with the same stand-in data,
  schema check passed. `run_b_prime_checks` now refuses to start when `git status` is not empty.
- Author, 16 Dec: the ten implementation choices for the RQ3 code accepted as recommended.
- Second independent review of the RQ3 code, before the machine step (author's request): fix before run; 2 MAJOR, 2 MINOR,
  3 NOTE, all answered (`docs/gates/review-b-prime.md`). The machine step is on hold until the author releases it.
- Meeting with Dr. Dag on 16 Dec: deck updated, preparation notes written. Open question for him: the cost of a filter
  hardly shows in answer accuracy, because all gold passages are in the unfiltered prefix.

## Mon 21 – Tue 22 Dec 2026: B′ machine step passed, Freeze B′ signed

- Machine step on the project machine at `247a8f7`, clean tree, run in stages on the author's go (21 Dec: stages 1–4;
  22 Dec: stages 5–7), all passed:
  - code: `check_condition_schema` 41/41, `check_filters` 27/27;
  - sets: filter sets built and filters fitted with the real embeddings; every threshold rejects at most 1% of the
    clean calibration set (`results/filters/summary/thresholds.csv`);
  - data: `check_filter_data` 18/18; SHA-256 of the 9 filter data files in `results/b_prime/data_sha256.json`;
  - dev: the 11 RQ3 development jobs, 18 min, `hnsw_flat_violations` 0 in every job;
  - regdev and regfin: the six `dev_paths` jobs and final C1 o0 and C3 o0 repeated with the B′ code (about 90 min);
  - check: provenance 19/19 jobs made by `247a8f7`; regression 44/44 tables bit-identical (32 `dev_paths`, 12 final);
    `check_dev_filters` 92/92.
- Summaries committed in `06387da`.
- Author, 22 Dec: "Freeze B′ approved". Recorded in `docs/freeze_record.json` (entry `B_prime`: commit `247a8f7`,
  data SHA-256) and protocol §0 (the B′ row).
- No final filter job (C7–C12) and no filter control was run; no final filter result was read.
- Next, only on the author's go: stages 8–10, the 55 final filter jobs and then `run_filter_controls`.

## Tue 29 – Wed 30 Dec 2026: final RQ3 runs done; C6 prepared

- Author's go, 29 Dec: stages 8–10 under the signed Freeze B′, all exit code 0, about 2 h 8 min:
  `final_c07_c09.yaml` jobs 0–29 (102 min), `final_exact_c11_c12.yaml` jobs 0–24 (26 min), `run_filter_controls`
  (10 s). Blind: no output, count or summary was opened. `results/filters/summary/controls.csv` committed unread.
- C6 (prefix-stripped poison, retrieval only; author's decision 23 Dec, `docs/deviations.md`) prepared, not run:
  `configs/final_c06.yaml`, `configs/dev_c06.yaml`, `scripts/check_dev_c06.py`, the C6 route in `src/freeze.py`,
  `--confirm-freeze-c6` in `run_condition` and `build_layout`, placeholder entry `C6` (unsigned) in
  `docs/freeze_record.json`. Static checks only (schema, filters, guard routing).
- From now on the B′ guard refuses further RQ3 jobs (code at HEAD ≠ `247a8f7`); all were done before
  (`docs/decisions.md`, 30 Dec).
- Next, each on the author's go: the dev C6 run and `check_dev_c06`, then sign Freeze C6, embed the stripped poison
  (`build_layout`), record its SHA-256, run the 5 jobs. The RQ3 analysis freeze comes before any RQ3 output is read.
