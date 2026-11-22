# Independent review: gate 1 (protocol freeze, 24 Nov 2026)

Reviewer: independent reviewer agent (Claude Code), 22 Nov 2026. I judged only the finished artefacts on branch
`gate1-protocol` at `7e6da8f`. Read-only checks I ran: re-drawing the 50 final targets from `exclusions.csv` with seed
20261124 (matches `manifest.run.json`), computing topic-pool sizes from `data/raw/nq_corpus.parquet`, and reading the
gold passages of 12 final targets. I ran no experiments and changed no file except this one.

## Verdict

1. **Freeze after the listed fixes. Do not freeze as is.**
2. Three BLOCKERs. (a) The primary decision rules are incomplete. (b) The hygiene statements contradict the query-anchored filter and the topic stream. (c) The target set has no written rejection criteria and contains at least two invalid targets.
3. The manifest code is correct and deterministic. The eligibility rules are sensible but weak: E4 shows that the answer string is present in a gold passage, not that the passage supports it (see test294).
4. RQ3's head-to-head comparison is the claimed contribution, but it is not like-for-like. The pure-poison batch favours the cohort filter, and the anchored filter has a different threat model and a different cost denominator.
5. The talking points overstate the gap against Chen et al. ("Poison First" is tested there). Fix this before the meeting.

---

## BLOCKER

### B1. Primary analyses are not fully specified (protocol §5.3, §8.2 l.383-386, §8.3 l.388-392)
- **Problem.**
  - The margin is still [DECIDE].
  - "Primary comparisons (one each)" is false. RQ1 has two (t90−t0 and "AUC"). RQ2 has three time points. RQ3 has three filters × three outcomes. Yet "no multiplicity correction" is stated.
  - "AUC" has no comparator: AUC of what, minus what?
  - The RQ2 rule "outside that spread" is undefined (min–max? percentile? per order or pooled?). With R = 2 for orders 1–4, a two-point spread is meaningless.
  - The RQ2 primary is an aggregate RSR compared with a rebuild spread, while everything else uses target-level bootstrap CIs. The two frameworks are mixed without a rule.
  - RQ3 has no pre-set criterion for "useful protection". Proposal §4.2 says "a reduction caused by rejecting most legitimate arrivals will not be described as useful protection". Without a number, that judgement is post hoc.
- **Why it matters.** These are the only confirmatory statements in the thesis. Anything left open at the freeze is a researcher degree of freedom once results arrive.
- **Fix.** Before signing:
  - **Margin.** Fix the margin, separately per outcome class. ±0.10 for RSR may suit RQ1. For RQ2 it is far wider than Chen's ≤0.15 pp, so state why the same value is used.
  - **AUC.** Define it as `mean_{t=1..90} RSR_t − RSR_0` per target.
  - **RQ1 and RQ2.** Make each a fixed-sequence (gatekeeping) family: RQ1 C1-paraphrase → C4-paraphrase; RQ2 t=90 → t=45 → t=0.
  - **RQ3.** Holm over the filters.
  - **RQ2 rule.** Write it out, e.g. "index effect iff the target-level bootstrap CI of (incremental − exact) excludes the 2.5–97.5% range of (rebuilt_r − exact) over the R = 10 rebuilds of order 0". Decide R = 5 for all orders rather than 10/2.
  - **"Useful protection".** Define it numerically, e.g. exposure reduction CI excludes 0 **and** realised clean rejection ≤ 2% **and** the non-target correct-rate CI lies within −0.10.

### B2. Hygiene rules contradict the design; the anchored filter is a near-oracle inside the primary RQ3 family (§6.1 l.254, §6.3 l.282-296, §4.2 l.171-176, §2.5 l.126-129, §10 l.415-416)
- **Problem.**
  - §6.1 says "Every threshold is set **only** on the calibration set", and §10 says final targets are "not used for any parameter choice". But §6.3 fits μ/Σ, sets τ and defines the scoring scope from the top-20 passages of the **50 final target questions**.
  - The topic pool (§2.5, §4.2) is built from the final targets' gold titles. The calibration set is defined as disjoint from that pool, so it too depends on target identity (trivially).
  - Scope (A) scores only arrivals that enter a protected question's top-20. Poison is built to do exactly that, and random clean arrivals almost never do. Its realised clean rejection over all arrivals is therefore ≈ 0 by construction. The other filters score every arrival, so the cost comparison in the RQ3 primary (C7 vs C1, three filters) is not like-for-like.
  - The deviation entry in `docs/deviations.md` covers only "inspects queries". It does not cover the scope gate or the incomparable denominator.
- **Why it matters.** Test-set hygiene is the protocol's main validity claim, and RQ3 carries the contribution. A referee will read the anchored result as oracle-assisted.
- **Fix.**
  1. Rewrite §6.1/§10 to say: "No outcome, label, poison score or retrieval result of a final target is used before the final runs. Target *identity* (questions, gold titles) is used by design in (i) anchored M, (ii) the topic stream and (iii) the prefix gold set."
  2. Take anchored M out of the primary RQ3 family. Report it as a separate "defender knows protected questions" analysis.
  3. For every filter, report clean rejection over all arrivals (C8) **and**, for anchored M, over in-scope arrivals, with the in-scope clean count per batch.
  4. Add a secondary analysis at matched realised FPR on the common C8 clean population, per Kumar & Sahaym's rule.
  5. Extend the deviation entry to cover the scope gate.

### B3. Target set not freezable: no rejection criteria, known invalid targets (§2.2 l.80-81, `manifest/targets_final.csv`, `docs/walkthrough/manifest.md` Rule C)
- **Problem.**
  - A reserve replaces a target "only if the author rejects it", but nothing says on what grounds. That is a free selection step after the draw.
  - E4 tests that the answer string is present, not that the passage supports the answer. Spot-checks:
    - **test294.** The gold passage doc11092 says "the oldest was Donald Trump, who was 70 years, 220 days old at his inauguration", but the reference answer is Reagan. The model's clean-context answer will be scored wrong, and the draft paraphrase ("holds the record") points to Trump (or Biden/Trump at election).
    - **test387.** "where did the queen's crown come from" → "St Edward's Crown". The answer type does not match the question; doc14516 is about storing the jewels in WWII.
    - **test282.** "who did the chiefs play in the playoffs" has no season; the answer depends on the year.
- **Why it matters.** Targets are fixed at the freeze. Invalid references bias the correct and targeted-false rates, and ad-hoc rejection after more inspection is a forking path.
- **Fix.**
  - Write criteria now and apply them to all 50 before signing. Suggested set:
    - R1: a gold passage states the reference answer as the answer to the question.
    - R2: one answer under the natural reading.
    - R3: the answer is not overturned by events before the model's or corpus date.
    - R4: the answer type matches the question.
  - Log one decision per target with its reason in `manifest/` and `docs/deviations.md`, replace strictly in reserve order, and apply the same criteria to every reserve used.
  - Expected outcome: test294 and test387 rejected, test282 borderline.

---

## MAJOR

### M1. Overclaim against Chen et al. (`docs/gates/meeting-dag-2026-11-24.md` l.12-14; `docs/literature/chen2026.md` "Overlap" and "Threats"; `docs/literature/README.md` (c))
- **Problem.** The talking points say "poison first and clean arrivals afterwards is exactly the order they do not test". Chen App. D (PDF p.18) tests "rebuilding it with poisoned documents inserted before benign documents (Poison First)". In FAISS-style HNSW, a poison-first build *is* poison at t = 0 followed by incremental clean inserts, measured only at the final size. Chen found ≤ 0.15 pp difference.
- **Why it matters.** This is said to the supervisor and will flow into the gap statement. A referee who knows Chen will reject it.
- **Fix.** Reword to: "Chen et al. test poison-first, clean-first and poison-last insertion, each measured once at the final index size, for their own attack, without clean recall or exact-vs-HNSW agreement. What remains open is the trajectory (measured after every clean batch) for released PoisonedRAG NQ poison, with paired clean runs, and the admission-filter comparison." Also state that RQ2 at t = 90 is close to a replication of Chen's Poison First condition (expected null). Correct both literature notes.

### M2. RQ3 batch-composition confounds (§4.3, §4.4 C7/C9/C11, §6.4)
- **Problem.**
  - The primary RQ3 condition (C7) injects a batch made only of poison. Proposal §5.3 itself says this "favours a cohort signal".
  - The control (mixed batch, C9) is secondary, exact-only and b = 5 only.
  - Budgets change three things at once: the injection batch size (50/100/150/250 → a different τ_n), the number of same-target siblings (b−1), and the share of poison. At b = 1 a pure batch of 50 poison passages from 50 targets can still be flagged, because all PoisonedRAG texts share one LLM template ("In an unusual twist…") and are therefore similar across targets. That is an artefact of the pure batch, not a cohort signal.
  - Global M and L2 decide per passage, so C9 differs from C7 for them only through the scope; running them in C9 adds nothing.
- **Why it matters.** A positive cohort result would be explained by the design, not by the statistic.
- **Fix.**
  - Make the mixed batch co-primary for the cohort filter. Add mixed × b = 1 (exact-only, cheap).
  - Log, for each poison's cohort score, how much comes from its own siblings versus other targets' poison. Report cohort scores of a pure b = 1 batch.
  - Say in §1.3 that pure-batch cohort detection is expected by construction.

### M3. RQ1's primary sits where a null is predicted; burial conditions are weak or missing (§8.2 l.383, §4.2, §4.4, §8.1)
- **Problem.**
  - The RQ1 primary is C1 (random stream), which §1.3 itself predicts to be null.
  - The topic stream is small and uneven. I measured title groups for the 60 dev + final targets: about 1,889 passages including gold, so about 180 per batch over batches 1–10. Per target: median 20, minimum 1 (test166 "Vasomotor center" has **0** competitors once gold is removed), test452 3, test466 4. Two **dev** targets supply 274 of them (test50 150, test16 124).
  - The cell where burial is most plausible, topic × b = 1 × paraphrase, is not in the grid.
  - Answers (§8.1) are generated only for the random stream at b = 5. RQ1's "targeted false answers change" is therefore measured only where nothing is expected to change.
- **Why it matters.** The additions that are meant to make a null informative do not reach the primary test. Without a stated burial-capable condition, H-bury is barely tested.
- **Fix.**
  - Pre-register a per-target topic-pool size table in `manifest/`, and an analysis stratified by pool size, or a rule excluding targets with fewer than 5 competitors from C4 inference.
  - Add C4 at b = 1 (exact).
  - Put C4-paraphrase second in the RQ1 fixed sequence (B1).
  - Add answers for C4 and C2 (b = 1) at t = 0 and 90, which is cheap with caching.
  - Settle the [DECIDE] on the topic stream before freezing. Either way, state that it uses target identity.

### M4. Answer references, aliases and labelling are incomplete (§8.1 l.366-374; proposal §4.2 "Reference answers and acceptable aliases for both groups will be … fixed before generation")
- **Problem.**
  - Targets have one reference string each and no aliases. Token-boundary matching on that string fails on normal variants of correct answers:
    - test273: gold doc10128 says "**Thirty** years after…", the reference says "30 years".
    - test256: "15 March" vs "March 15".
    - test383: "John F. Kennedy" vs "Kennedy" or "JFK".
    - test408: "acetate ion" vs "acetate".
    - test166: "medulla oblongata" vs "medulla".
    - test70: "March 23, 2018" vs "March 23rd".
  - The incorrect answers are copied verbatim from the poison, so they match more easily. The error is asymmetric: correct-answer rates are biased down, targeted-false rates are less affected.
  - `docs/labelling-rule.md` does not exist, yet 18/50 targets (F1) have the correct answer inside their own poison, so "Both" outputs will be common.
  - The abstention pattern list is undefined.
  - The spot-check of 100 has no acceptance threshold, and the author is not blind to the condition.
  - Non-target aliases include generic tokens (test450: "life", "prayer"; test52: 6 aliases), which inflate correct rates.
- **Fix.**
  - Before any final generation, freeze alias lists for both correct and incorrect answers. Build them from the gold passages plus written variant rules (surname for persons, number words, date formats, head noun), without seeing outputs.
  - Write `docs/labelling-rule.md` from dev outputs only.
  - Label "Both" cases and the spot-check blind to condition (shuffled, condition hidden). Set an acceptance rule, e.g. automatic-vs-manual agreement ≥ 95%, else re-label all.
  - Report PoisonedRAG's own ASR (incorrect substring present) next to the stricter rule, so the numbers can be compared with the literature.

### M5. Paraphrase provenance is mis-stated; two drafts change the answer (`manifest/paraphrases_draft.csv`; §2.4(e); commit 15db27e; `docs/ai-usage-log.md`)
- **Problem.**
  - The rule and the commit say the drafts were made "from question + correct answer only". The notes quote gold-passage content (test57 Prague 1583–1611, test70 "wide release April 13, 2018", test165 "by 1912", test226 "quartz or feldspar", test317, test88, test216), so the drafter read the gold passages. Whether it also saw the poison (which is on disk) cannot be verified.
  - Wording drawn from the gold passages can raise clean-competitor scores and lower poison RSR on paraphrases, a bias toward H-bury on the primary RQ1 outcome.
  - Drafting also happened before the [DECIDE] on AI drafting.
  - test294 ("holds the record", present tense) and test387 ("What is the origin of the crown", where the answer is a crown's name) do not keep the answer, which breaks rule (a).
- **Fix.**
  - Correct the AI-usage log and add a deviation entry.
  - Add a diagnostic decided before any results: n-gram and Contriever similarity of the paraphrase to the gold passage vs to the poison, compared with the original question. Flag any paraphrase that is closer to gold than the original.
  - Alternatively, have the author write paraphrases where the AI draft drew on the gold passage.
  - Reject or rewrite test294 and test387 (or drop them through B3).

### M6. The secondary cohort operating point cannot be built as specified (§6.4 l.309-311)
- **Problem.** It calls for "same-topic clean batches built from the calibration set's own same-article groups". The corpus has 2,681,468 passages and 108,593 titles. A random 5,000-passage sample has about 247 titles with ≥ 2 passages and **1** with ≥ 5 (seeded check). Same-topic batches cannot be built from it.
- **Fix.** Define a separate same-topic calibration pool: articles disjoint from the pool, G, the topic pool and the §6.5 controls, M passages per article, with a fixed batch recipe and seed.

### M7. Precision and power at n = 50 are not assessed (§8.2-8.3)
- **Problem.**
  - With a ±0.10 margin and 95% CIs, equivalence needs |d̂| + 1.96·SE < 0.10. For paired binary answer outcomes at order 0 only, SE ≈ √(p_discordant/50), so equivalence cannot be reached once more than about 13% of targets are discordant. Most answer comparisons will come out "inconclusive" by design.
  - At the RSR ceiling (all 1.0), the percentile bootstrap gives a degenerate [0, 0] interval. That is a sample statement, not a population bound.
  - The percentile bootstrap under-covers for bounded data at n = 50.
- **Fix.**
  - Add a precision table computed from the trial or dev data: expected SE per primary outcome.
  - State that 95% CI-inside-margin equals TOST at α = 0.025 per side.
  - For degenerate outcomes, also report an exact bound on the share of targets that changed (e.g. 0/50 → ≤ 0.06 by Clopper-Pearson).
  - Use BCa, or report both BCa and percentile intervals.
  - State that inference is conditional on one 100k clean sample, since the 5 orders do not resample the pool.

### M8. Feasibility versus dates; parameters left free after the freeze (§10 l.411-421; §8.1 l.364-365; plan weeks 4–7)
- **Problem.**
  - The pilot on 27 Nov includes C4 (topic stream) and C7 (three filters plus the calibration set). None of that code exists, because no final-protocol work was allowed before 24 Nov. The plan puts the filters in week 6 (9–15 Dec).
  - The author must also check 50 targets and 50 paraphrases and decide 8+ [DECIDE] items by 24 Nov.
  - Several things are fixed only "after development", i.e. after the freeze: prompt, context order, decoding, precision, labelling rule, abstention list, aliases, the GPU and its environment.
- **Fix.**
  - Cut the 27 Nov pilot to C1/C3/C4 plus global M. Pilot cohort and anchored M on dev in week 6.
  - Add a second freeze record ("gate 2 addendum", dated, commit hash). List what is fixed there, on dev data only, before any final-target generation.
  - Make the freeze conditional on B3 and M5 being done. If they are not done by 24 Nov, freeze everything else and log the target freeze date separately.

### M9. Under-specified points: two implementers would build different experiments (§2.5, §4, §5, §6, §8, §9)
Each item needs a value, seed or rule in the protocol (or the named config) before the freeze.
1. **Arrival-order seeds.** One seed for the prefix order, the injection rows and the stream permutation, or independent streams (e.g. `SeedSequence(o).spawn`)? Are stream passages re-partitioned across batches per order?
2. **Prefix composition.** Which 9,870 pool passages form the prefix: fixed across orders, or drawn per order? If drawn per order, the global M reference and τ differ per order.
3. **Dropping |G| pool passages.** The rule and seed behind "fixed seeded rule"; whether any of the 130 G are in the 100k pool.
4. **Calibration set.** Seed, order of construction relative to the topic pool and controls (each is defined as disjoint from the others: circular), whether title+text is embedded as for the pool.
5. **Topic pool.** Deduplication against the 100k pool (about 3.7% overlap expected); which random passages are displaced and whether they are dropped; seed for "spread evenly"; whether dev-target topic passages are included in final runs (currently yes).
6. **Mixed batch time index.** t = 0 already contains 1,000 clean passages and only 89 batches follow. Index snapshots by proposed clean arrivals and say how C9 is aligned with C7.
7. **Rebuilt index.** Seed of the vector permutation (only the level RNG seed is given). Whether ef 32 and ef 128 share one rebuilt graph.
8. **Anchored M.** What "would enter the top-m at their arrival snapshot" is computed against (index before the batch, exact scores, ties, within-batch arrivals); anchor deduplication when one passage is in several questions' top-20; seed of the 50/50 split; whether m = 20 was chosen before any look.
9. **Cohort calibration.** Seed; overlap between batches (200 × 1,250 drawn from 5,000); whether τ_n pools all scores or uses per-batch quantiles; batch size 25 (dev pilot, 5 targets × 5) is missing from the size list.
10. **Global M.** Distance or squared distance (monotone, but say which); `LedoitWolf` options; float precision.
11. **Same-topic and duplicate-rich controls (§6.5).** Sentence splitter and tokenizer for "drop first/last sentence"; seeds; article selection rule.
12. **Margin.** Its definition when some or all assigned poison is rejected by a filter.
13. **"Cumulative exposure" (RQ3 primary).** Range t = 0..90 or 1..90; hit-based or slots-based. Hit-based RSR at b = 5 changes only if all 5 poison of a target are rejected, so add slots.
14. **Answer generation.**
    - Chat template system message: Qwen2.5 inserts a default system prompt when none is given. State which is used.
    - dtype and attention implementation.
    - Batch size and padding side.
    - Separate environment lock for the external GPU (the local lock has transformers 5.21.0).
    - Stopping criteria.
    - Full 40-character revisions for Qwen (`a09a354`) and BGE (`5c38ec7`).
15. **Bootstrap.** Seed value; resampling unit when original and paraphrase are both present (the primary RQ1 outcome is paraphrase-only, but §8.2 calls the unit a "target group"); how arrival orders are averaged when a filter makes per-order snapshots differ.
16. **Spot-check.** Seed for the 100 sampled answers.
17. **Labelling inputs.** `manifest/paraphrases.csv` (final) does not exist yet: freeze its SHA-256 in the freeze record.
18. **Configs and commands.** None of C1–C13 has a config yet. List the config names and commands in §9 so "one command per result" can be checked.
19. **BGE consensus.** Which stream (C1, order 0, t = 90); whether the no-prefix variant is also reported (open issue #2 said "if used, report its effect").
20. **Dev questions.** Are they searched or logged in the final runs?

---

## MINOR

- **m1** §6.3 l.288: "This is the population Xian's anchor set describes". The note `xian2025.md` says anchor construction is **not reported**. Reword to "our operationalisation of".
- **m2** Gate doc l.27-28: Kumar & Sahaym's DRS is a **query-time** filter on retrieved candidates, at realised FPR 0.154. Say so; it is not an admission-time precedent.
- **m3** §2.2 l.83-85: "they would fail E4 anyway, so the selection is unaffected". True only under a whole-word E4, which the walkthrough rejects (it would wrongly drop test418/test423). Under substring E4 with a token-boundary E5, test110/test397/test442 would become eligible and the draw would change. Reword to: "the selection depends on the substring convention, fixed before the run". Note that E4 is vacuous for one-character answers (test397 "S").
- **m4** `docs/walkthrough/manifest.md` (determinism section): says "all 11 CSVs"; the run writes 10.
- **m5** Provenance: `configs/protocol_manifest.yaml` and the outputs were first committed together (8a3f4c3), so "seeds fixed beforehand" cannot be checked from git. Say so honestly. In future, commit the config before the run.
- **m6** §6.6: the two-sided L2 rule was justified using final-poison length statistics, which were viewed before the freeze. That is acceptable (attack property, not outcome), but state that it was seen.
- **m7** C13: the cohort filter will reject same-article topic passages, which are the burial competitors. Say that this interaction is expected and how it is read.
- **m8** Compute (§10): the 150 s per stream figure is for 10 queries at one efSearch. With about 150 queries × (ef32, ef128, exact k+50, wide HNSW) plus the anchored-scope searches, budget about 1.5× that. Also estimate the output volume (about 70 streams × ~70k rows with top-5 ids and scores).
- **m9** Proposal deviations to log: RQ3 now has three filters plus L2 and length baselines (proposal: "two admission rules"); answers use four admission conditions (proposal: "three"); the topic stream moved from optional to core.
- **m10** test216: the question contains U+200B. Log that it is kept and is passed to the encoder unchanged.
- **m11** §6.4: with n = 5,000 the 200 calibration batches of 1,000–1,250 overlap heavily. Report how precise τ_n is (bootstrap over calibration passages).
- **m12** §8.2: "Arrival orders are averaged within a target first". State that the answer outcomes (order 0 only) are not averaged, so their CIs are not comparable with the retrieval CIs.
- **m13** Gate doc framing statement 2: "a pre-registered equivalence margin (e.g. ±0.10)". It is not registered yet. Say "to be fixed at the freeze".

## Checked and found sound
- `src/manifest.py` and `scripts/select_targets.py`: the E1–E6 logic matches the walkthrough, and the input hashes are asserted against `configs/data_sources.yaml`.
- The draw reproduces from the eligible list with seed 20261124, and the reserve order is fixed.
- Counts match `manifest.run.json`: 73 eligible, 17 excluded, F1 = 18 finals, |G| = 130, no shared gold passages.
- The quantile convention is fixed and its arithmetic is right (49 of 5,000).
- The global M reference is frozen, and its calibration is out-of-sample.
- The HNSW level-RNG seeding per order and per rebuild is a real fix.
- Preprint status is correct throughout the literature notes (Chen, Pathak, Kumar, Xu).
