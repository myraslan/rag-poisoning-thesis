# Deviations log

Every departure from the signed proposal (`docs/proposal.pdf`, 3 Nov 2026), the plan (`docs/thesis-plan.pdf`,
16 Nov 2026) or, after 24 Nov 2026, the frozen protocol (`docs/protocol.md`). One entry each:
date · what changed · reason · who decided · reported to the author on.

Before the freeze, changes relative to the proposal that the plan of 16 Nov already contains (two design fixes,
five additions) are not deviations of the protocol; they are listed in `docs/protocol.md` §1.2 with their source.

## Entries

- 2026-11-22 · `docs/thesis-plan.md` is stored as `docs/thesis-plan.pdf` (only the PDF export is on disk) ·
  brief asked for the .md · manager · reported 22 Nov.
- 2026-11-22 (pre-freeze, for gate 1) · Query-anchored Mahalanobis (plan addition 5) uses the protected question set
  to build its anchor set and scope, which departs from proposal §4 "The filters operate before insertion and do not
  inspect evaluation queries". The global Mahalanobis and cohort filters still do not. · Required by the precedent
  (Xian et al., ICML 2025, anchor set of clean documents tied to protected queries) · manager proposes, author decides
  at gate 1 · reported 22 Nov.
- 2026-11-22 · Author's decisions at gate-1 preparation ("apply the recommended changes"): reference statistics frozen
  (re-estimated only as sensitivity C14); topic pool = same-article ∪ BM25 top-50; blind paraphrase draft as base;
  test294, test282, test387 rejected (R3, R3, R2) and replaced by test106, test94, test291; Δ = 0.10; R = 5 rebuilds
  for all orders; answers also on the topic stream; pilot code may start 23 Nov on a separate branch with dev targets
  only (relaxes the 11 Nov rule). All pre-freeze; recorded in `docs/protocol.md` v3 · author · 22 Nov.
- 2026-11-22 · All project documents and reports switched to English (author's request); brief translated in full
  (`docs/orchestrator-brief.md`) · author · 22 Nov.
- 2026-11-22 · The manual target and paraphrase check (brief: "I check them by hand") was delegated by the author to
  the manager ("Can you do it yourself… choose the most suitable solution for each case"). Done with written reasons
  per item (`manifest/target_check.csv`, `manifest/paraphrases.csv`, `manifest/review_sheet.md`): 6 targets rejected
  and replaced in reserve order, 1 reserve rejected, 4 paraphrases edited, 3 written. Must be declared as AI
  assistance; the author may still spot-check · author · 22 Nov.
- 2026-11-22 · Final-protocol code (pilot and Freeze-B engineering) was written on 22 Nov rather than from 23 Nov:
  the author asked the manager to continue autonomously overnight. Dev targets and stand-in questions only; no final
  target, paraphrase or non-target question was embedded or searched · author's instruction · reported 22 Nov.
- 2026-11-22 · Progress e-mails to Dr. Dag (plan: 8 Dec, 12 Jan) dropped; progress is reported at the bi-weekly
  meetings, and an e-mail is drafted only on request. The 31 Jan full draft to both supervisors is unchanged ·
  author · 22 Nov.
- 2026-11-22 (pre-freeze, after gate 2) · Two changes from the pilot: (1) new secondary measure "gold rank" (exact
  rank of the best gold passage), because recall@5 was 0 everywhere under the topic stream; (2) topic pool: remove
  unusable candidates before the 50-per-target cap (exactly 50 where available; pilot code capped first, ≈ 47) ·
  author · 22 Nov.
- 2026-11-23 · AI-use rules of the plan and brief set aside; `docs/ai-usage-log.md` deleted (kept in git history) ·
  author's decision · 23 Nov.
- 2026-11-25 (pre-freeze) · Design reduced from 14 to 9 conditions: removed query-anchored Mahalanobis (plan
  addition 5; this also withdraws the 22 Nov departure from proposal §4, so all filters again see only incoming
  passages), budgets 2 and 3 (C2, C11), prefix-stripped poison (plan addition 4; C6, C10), filters on the topic stream
  (C13), re-estimated reference statistics (C14), the secondary cohort threshold on same-topic batches and its
  calibration pool; C11 reduced to padded b = 1. Condition numbers kept (gaps). The plan's cut order (anchored M
  first, then budgets 2 and 3) is applied in full and extended · each removed item answers a secondary question and
  adds explanation more than evidence; the bottleneck is understanding and writing, not compute · author ·
  reported 25 Nov.
- 2026-11-25 (pre-freeze) · Topic pool cap 50 → 20 per target; same-article passages ranked by BM25 score for the
  question (were in corpus order). Fewer than 20 allowed and logged · 20 ≈ one Wikipedia article per target (more
  realistic: 10% instead of 25% of batches 1–10); the pilot's burial (test11) came from same-article passages at list
  positions 4 and 9, which are kept · author · reported 25 Nov.
- 2026-11-25 (pre-freeze) · Paraphrases of the 50 final targets regenerated with a named generator (Claude Opus 5.5,
  `claude-opus-5-5`, blind: question and correct answer only; instructions saved verbatim; 6 rows rewritten in a
  second round after the scripted 3-gram check; manual check by the manager, none edited). Replaces the 22 Nov set,
  whose generator version and instructions were not recorded. Record: `manifest/paraphrase_gen/README.md` · author's
  request for a fully named generator · author · reported 25 Nov.
- 2026-11-25 · Second dataset and second full retriever (plan's Tier 2, proposed on 16 Nov for the paper phase)
  dropped from the project; no longer a proposal for Dr. Dag. The proposal never included them · not needed for the
  thesis · author · reported 25 Nov.
- 2026-11-25 · Meeting materials (presentation brief, meeting brief, author's briefing) now describe the design
  relative to the signed proposal (four additions), not relative to the 16 Nov plan, because Dr. Dag has seen only the
  proposal. Proposal "frozen reference statistics" removed from the slides: it is already in proposal §4 ("The
  reference will be frozen for the primary comparison"). Proposals to Dr. Dag: framing; four additions; three-step
  freeze · author · reported 25 Nov.
- 2026-11-29 · Freeze A signed by the author without the planned meeting with Dr. Dag (§0 precondition "after the
  meeting with Dr. Dag" not met): he is ill and has not answered the author's e-mail. Protocol v4 §1–§10 and the three
  manifest files are frozen as recorded in protocol §0. If Dr. Dag later asks for changes, each one is entered here
  as a post-freeze deviation with his reason, and the runs it affects are repeated · keeps the schedule (Freeze B by
  30 Nov, RQ1/RQ2 results for 8 Dec) · author · reported 29 Nov.
- 2026-11-29 · Freeze B split: Freeze B covers C1–C5 (RQ1, RQ2) only; the filter, control and answer code (C7–C12,
  consensus, answers) does not exist yet and is frozen as B′ before its first final run. Protocol §0 planned one
  Freeze B for all implementation values; §11 values for the filters are unchanged · the filters are built in week 6
  as planned, and waiting for them would delay the RQ1/RQ2 results past gate 4 (8 Dec) · author (on the manager's
  recommendation) · reported 29 Nov.
- 2026-11-29 · Freeze B revised after the independent review (`docs/gates/review-freeze-b.md`, verdict "sign after
  fixes"): the recorded code `52b84b7` would have crashed on the final poison set (6 reserve replacements keep the
  manifest role `reserve`); frozen code is now `26b82f3`. B′ regression rule added to the split: before the first
  final filter run, B′ must reproduce the six `dev_paths` jobs and the final C1 o0 and C3 o0 jobs bit for bit, or the
  difference is a deviation and the affected C1–C5 runs are repeated. §11 items 13, 15, 16, 19 moved out of Freeze B
  (protocol §0). No design value changed · review findings · author (approved the fixes) · reported 29 Nov.
- 2026-12-01 (signed by the author 2 Dec, code `9bf9067`) · RQ1–RQ2 analysis code (§11 items 13 cumulative exposure and 15 bootstrap,
  with the §8.3 labels and the §5.3 index-effect rule) frozen on its own, as "analysis freeze RQ1–RQ2"
  (`docs/freeze_record.json` entry `analysis_rq12`), instead of together with B′ (§0 scope note). Reason: B′ is in
  week 6, the RQ1–RQ2 results are due at gate 4 (8 Dec). The rule "frozen before any thesis number is computed" is
  kept: `scripts/analyse_rq12.py` refuses `results/final` until the entry is signed and the analysis code at HEAD
  equals the signed commit. The RQ3 comparisons use the same functions and are frozen with B′ · manager (proposed),
  author (to sign) · reported 1 Dec.
- 2026-12-16 · Freeze B′ covers the filter runs and controls only. The RQ3 analysis (Holm-adjusted
  primary contrasts, secondary contrasts, definition of realised clean rejection) gets its own signed freeze before any
  C7–C12 or control output is read, as was done for RQ1–RQ2; the consensus check (§11 item 19) gets its own entry before
  it runs. §0 and the 1 Dec entry say both are frozen with B′ · the runs do not depend on either, and waiting would move
  B′ further · author (on the manager's recommendation) · reported 16 Dec.
- 2026-12-16 · C11_none added: padded budget 1 without a filter, exact search, 5 orders (jobs
  20–24 of `final_exact_c11_c12.yaml`). §4.4 gives C11 no unfiltered counterpart; the nearest run, C2_b1, lacks the 200 padding
  passages, so C11 − C2_b1 mixes the filter's effect with the padding's · review finding 5; decided before any
  filter run on final data · author (on the manager's recommendation) · reported 16 Dec.
- 2026-12-16 · Gate 3 (ownership check, due 1 Dec) postponed; it no longer blocks signing B′ and Freeze C. The author
  understands the main idea and has not read all papers yet; the requirement is that he can explain the whole study
  before he submits · author · reported 16 Dec.
- 2026-12-23 (post-freeze, after the B′ runs) · Prefix-stripped poison reinstated as **C6**, retrieval only: random
  stream, adv_text alone (§2.4), budget 5, pure injection, no filter, incremental HNSW + exact after every batch, no
  rebuilds, 5 arrival orders (`configs/final_c06.yaml`, the config deleted on 25 Nov). It is compared with C1 (same
  stream, budget and orders; only the poison text differs), with C3 as the clean pair. The filter variant (C10) is not
  reinstated. It runs after the B′ runs (done 29–30 Dec) under its own freeze (`docs/freeze_record.json` entry `C6`,
  `src/freeze.py` `require_c6`); no Freeze A, B or B′ file changes, and the protocol text is unchanged (§2.4 and §4.4
  still record the 25 Nov removal) · it shows whether persistence depends on the question prefix that the released
  poison carries; the code was kept on 25 Nov, so the cost is one embedding of 250 texts and about 20 min of runs ·
  author's decision, 23 Dec · reported 30 Dec.
