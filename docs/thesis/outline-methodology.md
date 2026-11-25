# Outline: Chapter 4 Methodology

> **Design reduced on 25 Nov (protocol v4).** Final conditions: C1, C2 (b = 1), C3, C4 (b = 5, 1), C5, C7, C8, C9
> (global Mahalanobis and cohort only), C11 (padded b = 1), C12. Removed: query-anchored Mahalanobis, budgets 2 and 3,
> prefix-stripped poison (C6, C10), C13, C14, the secondary cohort threshold. Topic pool: 20 per target. Where this
> file still mentions a removed item, `docs/protocol.md` v4 is authoritative.

Prepared 22 Nov 2026 by the text agent (Claude Code, Opus 5.5), branch `text`. **Outline only, not thesis text.**
≈ 6,500 words; §4.1–4.5 in W5 (for the 8 Dec milestone), §4.6–4.12 in W6, §4.9 completed after Freeze C (~14 Dec).

Source of truth: `docs/protocol.md` (DRAFT v3, 22 Nov; re-check this outline after Freeze A, B and C). Where the
protocol changed the signed proposal, the methodology states the change and its source once (protocol §1.2 table,
`docs/deviations.md`). Terms as in `glossary.md`.

**Numbers rule.** The methodology contains many design constants (seeds, sizes, thresholds rules). Constants fixed in
the protocol may be written from the frozen protocol. Every **measured or derived count** (eligible records, |G|,
lengths, thresholds τ, realised calibration rejection, topic-pool sizes, runtimes, versions) comes from a file in
`manifest/` or `results/` by script. Each section below lists those numbers under "From files".

---

## 4.1 Research design and overview (≈ 450 words)

- Controlled experiment on public benchmark data; one fixed poison set; paired designs (poisoned vs paired clean
  trajectory; filtered vs unfiltered branch; index views on identical accepted vectors).
- One-paragraph walk through the pipeline: trusted prefix → injection batch at s = 0 → 90 clean batches → after every
  batch exact and incremental HNSW search; rebuilds at s = 0, 45, 90; admission filters before insertion; answers at
  s = 0, 45, 90.
- Mapping of RQs to conditions (forward reference to T5) and to primary comparisons (forward to T9).
- Pre-registration logic: protocol frozen in three steps (Freeze A/B/C), deviations logged; expected nulls stated
  before data (protocol §1.3).
- Feeds: protocol §0, §1.1–1.3, §4.4; proposal §4 (Figure 1).
- **F2** *Provisional caption:* "Experimental design: trusted prefix, single injection batch at s = 0, ninety clean
  batches, admission filters before insertion, three index views searched on the same accepted vectors, and answer
  checkpoints at s = 0, 45 and 90." Own drawing (redraw of proposal Figure 1, updated to protocol v3).
- **T2** (optional) *Provisional caption:* "Protocol freezes: what each fixed and when." Feeds: protocol §0 and the
  freeze records (date, commit, hashes).

## 4.2 Threat model (≈ 400 words)

- Attacker: can submit the released black-box texts once (one batch); cannot edit trusted passages, encoder weights,
  index settings, prompt or generator; no knowledge of filters; no adaptive optimisation (proposal §4.2; Tier 3 out
  of scope).
- Attacker goal: targeted false answer to a known question (PoisonedRAG goal), measured at retrieval and answer level.
- Defender: sees each incoming passage and the rest of its batch; holds a trusted prefix and separate clean
  calibration data; global Mahalanobis, cohort, L2 and length filters never see queries, results, labels or the future
  stream (protocol §6.1).
- Exception stated explicitly: the query-anchored filter knows the protected questions (anchor set and scope) — a
  different, stronger defender; departs from proposal §4 ("do not inspect evaluation queries"); logged in
  `docs/deviations.md` (22 Nov); near-oracle about where to look, therefore outside the RQ3 primary family (protocol
  §6.3).
- Not modelled: deletions, chunking, reranking, poison spread over batches, time of day (proposal §1.1, §3.1).
- Feeds: proposal §1.1, §4.2; protocol §6.1, §6.3; `xian2025.md` ("Threats" 3); `docs/deviations.md`.

## 4.3 Data, question sets and manifest (≈ 750 words)

- Sources and pins: BEIR NQ corpus/queries and test qrels; PoisonedRAG NQ attack records (100 records, 5 black-box
  texts each); NQ-open validation for non-target aliases. Revisions as in protocol §2.1; file hashes in
  `configs/data_sources.yaml`.
- Development targets (10 trial targets): development only, never in final estimates (protocol §2.2).
- Final targets: eligibility rules E1–E6 (state each in one bullet), SQuAD-normalised substring matching fixed before
  the run, and its consequence (token-boundary E5 would change eligibility); seeded draw; reserve order.
- Manual target check R1–R4 and its outcome (rejections replaced strictly in reserve order); state that the check was
  delegated by the author to the AI manager with written reasons (protocol §2.3; `docs/deviations.md` 22 Nov) — also
  declared in the AI-use appendix.
- Non-target questions: selection rule and seed (protocol §2.2).
- Poison: released form (question + "." + adv_text), budgets b = 1, 2, 3, 5 as nested subsets, prefix-stripped copy;
  what is logged per passage (protocol §2.4).
- Paraphrases: rules (same answers, no shared 3-gram outside named entities, no hints, ambiguity kept); blind draft as
  base and why (gold-aware wording biases toward burial); edits; overlap measures reported (protocol §2.5).
- Provenance note: configs and outputs of the selection were committed together (protocol §2.2 "honest record").
- **T3** *Provisional caption:* "Data sources, pinned revisions and roles." Rows: BEIR NQ, BEIR NQ qrels, PoisonedRAG
  `nq.json`, NQ-open, Contriever, BGE-small, Qwen2.5-7B-Instruct, faiss-cpu. Feeds: `configs/data_sources.yaml`,
  protocol §2.1, §3, §8.1.
- **T4** *Provisional caption:* "Question sets: eligibility, exclusions, manual check and final counts for
  development targets, final targets and non-target questions." Feeds: `manifest/exclusions.csv`,
  `manifest/target_check.csv`, `manifest/nontarget_checks.csv`, `manifest/manifest.run.json`.
- From files: 73 eligible of 90 (E1–E6); 6 rejected + 1 reserve rejected; 2,255 / 3,452 NQ-open matches; 2,134
  eligible non-targets; 18 finals with correct answer in own poison; median token lengths 49 / 38 / 94
  (`manifest/length_stats.csv`); paraphrase overlap statistics (script to be written). **Do not type these from the
  protocol text; regenerate them from the files** (the protocol already contains some as prose).
- Naming caution: the protocol's flags "F1"/"F2" (correct answer inside own poison; adv_text containing the question)
  collide with F1-score in the literature — rename in the thesis (see `glossary.md`).

## 4.4 Corpus layout (≈ 450 words)

- Build order of the sets, each disjoint from everything built before: gold set G → clean pool (trial's 100k random
  sample minus G) → trusted prefix (10,000, includes G) and stream set (90,000), same in all orders → topic pool →
  filter controls and padding reserve → calibration set (5,000, never inserted) → same-topic calibration pool (500
  articles, never inserted) (protocol §2.6).
- Why gold is in the prefix: clean support recall defined from s = 0 (proposal §4.1); change from the trial (gold
  shuffled through the stream).
- Embedding of all new passages exactly as the pool (title + " " + text).
- **F3** *Provisional caption:* "Construction order and sizes of the passage sets; arrows mark the exclusion of all
  previously built sets." Own drawing. Sizes from the build logs (`*.run.json`), not typed.
- From files: |G| (131 after the target check, `manifest/gold_core_checked.csv`), prefix fill (10,000 − |G|), stream
  size, surplus dropped, topic-pool size per target, calibration and control sizes.

## 4.5 Stream, injection and conditions (≈ 700 words)

- Time: snapshot index s = proposed clean stream passages / 1,000; rejected passages count as arrived; mixed injection
  starts at s = 1 (protocol §4.1). State once that the proposal's "t" is this s.
- Streams: random (primary); topic-focused (design fix 1: topic passages dealt round-robin into batches 1–10,
  replacing random passages so sizes stay fixed; pool = same-article ∪ BM25 top-50, cap 50, BM25 parameters); paired
  clean trajectory for every stream and admission condition (protocol §4.2). State that the topic stream moved from
  optional (proposal §4.1) to core (plan 16 Nov).
- Injection: pure batch (primary); mixed batch (design fix 2, poison + clean batch 1 = 1,250); padded budgets (250
  passages for every b) and why (cohort threshold independent of b) (protocol §4.3).
- Arrival orders: five; what an order changes (order only, not the sets) (protocol §2.6 step 3, §11.1).
- Condition grid with roles; C13 read as interaction; filter-only controls are separate (§4.8).
- **T5** *Provisional caption:* "Condition grid C1–C14: stream, poison, injection, admission rule, search views and
  role of each condition." Feeds: protocol §4.4 (copy the table from the frozen protocol; no numbers from results).
- Writing guidance: keep the grid in the table, not in prose; prose explains the logic of pairs (C1/C3, C4/C5,
  C7/C8) and controls (C9, C11, C12, C14).

## 4.6 Retrieval and indexes (≈ 600 words; W6, after Freeze B)

- Encoder: Contriever with pinned revision and weight file, title + text, 512 tokens, mean pooling over non-padding
  tokens, no normalisation, inner product, batch 16, deterministic flags; reproduction bit for bit (link to §4.11).
- Indexes: IndexFlatIP (exact); IndexHNSWFlat with METRIC_INNER_PRODUCT, M = 16, efConstruction = 200, efSearch 32 and
  128 on the same graph, k = 5, one thread, faiss-cpu pinned, version logged; insertion order logged.
- Incremental (only add(); searched after every batch) vs rebuilt (fresh index from a snapshot's accepted vectors in a
  seeded fresh order; R = 5 per order at s = 0, 45, 90) (protocol §3, §5.3).
- HNSW level generator: FAISS assigns levels by insertion position only (own finding, 22 Nov,
  `scripts/check_hnsw_levels.py`); hence seeded per order and per rebuild. Present as a measured property of the
  pinned FAISS release, not a general HNSW fact.
- What is saved per search (top-5 ids and scores; exact: every assigned poison's score and best clean score).
- Consensus check with BGE-small (CLS, normalised, exact; with and without query instruction) (protocol §3).
- Graph diagnostics: poison levels; level-0 in-degree vs clean distribution (protocol §5.4); HNSW-vs-flat score check
  within 1e-5 (protocol §5.1).
- **CS3** *Provisional caption:* "Code snippet N: Building the incremental HNSW index with inner-product metric and a
  seeded level generator." Source: the pipeline module that creates the index (file name fixed at Freeze B). ≤ 10
  lines.
- From files: `faiss.__version__` and package versions (`run.json`); level distribution of poison (diagnostics
  output); number of score-check violations.

## 4.7 Measures (≈ 600 words; W6)

- Exposure of assigned poison: hit, slots, best poison rank; cross-target poison separately; RSR = mean hit over
  questions (protocol §7).
- Exact score margin: weakest admitted assigned poison − best clean; NA rule when none admitted; secondary best poison
  − 5th clean. Note the change from the proposal's definition ("weakest of the five assigned"), needed once filters
  remove poison.
- Clean support recall@5; agreement (fraction of exact top-5 ids recovered by HNSW); search discrepancy (protocol
  §5.1–5.2).
- Cumulative exposure (RQ3): mean over s = 0..90 of slots/5 (primary), of hit (secondary); mixed batch over s =
  1..90.
- Filter outcomes: poison rejected, realised clean rejection in the stream, accepted corpus size.
- Answer outcomes (defined in §4.9).
- **T6** *Provisional caption:* "Measures, definitions, unit of observation and the research question each serves."
  Feeds: protocol §5.1, §7, §8.1.

## 4.8 Admission filters and calibration (≈ 900 words; W6)

- Common rules: filters see only incoming passages (cohort: its batch); prefix not filtered; rejected passages never
  inserted; all searches in a branch see identical accepted vectors; thresholds only from calibration data; quantile
  convention τ = `numpy.quantile(…, 0.99, method="higher")`, reject iff score > τ; per-passage admission log incl.
  cohort-neighbour composition (protocol §6.1).
- Global Mahalanobis: μ and Ledoit-Wolf Σ of the 10,000 prefix vectors (sklearn options, float64), squared distance;
  τ from the 5,000-passage calibration set; reference frozen (primary), re-estimated every 10 batches only as C14 and
  why (protocol §6.2). Precedents: Lee et al. (distance), Xian et al. (RAG admission, different reference).
- Query-anchored Mahalanobis (secondary): protected questions; anchor set = deduplicated top-20 prefix passages per
  protected question; 50/50 fit/calibration split; scope rule; τ from held-out half; secondary operating point Xian's
  in-sample 95th percentile; "our operationalisation, not a replication" (protocol §6.3).
- Cohort: mean of 3 largest cosines to other passages in the batch (normalised copies; retrieval stays raw inner
  product); n < 4 bypass; τ_n per batch size occurring in the design (list sizes); 200 calibration batches per size;
  secondary operating point on same-topic calibration batches (protocol §6.4). Precedent: Pathak & Sharma's burst
  statistic; C = 3 and batch sizes are thesis choices.
- Filter-only controls: same-topic and duplicate-rich batches (recipe, sentence-split regex, five each) (protocol
  §6.5).
- Baselines: two-sided L2 norm and length-only, and why two-sided (poison shorter than clean; Contriever norm grows
  with length); state that length information was seen before the freeze (protocol §6.6, §2.2).
- **T7** *Provisional caption:* "Admission rules: statistic, reference data, what the rule may see, threshold rule and
  role (primary or secondary)." Rows: global Mahalanobis, cohort, query-anchored Mahalanobis, L2 norm, length,
  re-estimated global Mahalanobis (C14). Feeds: protocol §6.
- **T8** *Provisional caption:* "Calibration: thresholds τ and the calibration rejection rate per filter and batch
  size (nominal 1%)." Feeds: calibration outputs in `results/` (name TBD at Freeze B). Every τ and rate by script.
- **CS1** *Provisional caption:* "Code snippet N: Cohort score of each passage in an arriving batch." ≤ 10 lines from
  the filter module.
- **CS2** *Provisional caption:* "Code snippet N: Threshold from clean calibration scores and the rejection rule."
  ≤ 6 lines.
- From files: every τ, realised calibration rejection (49/5,000 = 0.98% follows from the rule; still print from the
  file), anchor-set size after deduplication, scope rate.

## 4.9 Answer generation and labelling (≈ 550 words; W6, completed after Freeze C)

- Generator Qwen2.5-7B-Instruct (pinned revision); checkpoints s = 0, 45, 90; order 0; exact and incremental HNSW at
  efSearch 128; admission none / global M / cohort / anchored M (C7–C8) plus topic stream C4–C5; poisoned and paired
  clean; 50 originals, 50 paraphrases, 50 non-targets; caching of identical (question, context ids) (protocol §8.1).
  State the change from the proposal (three admission conditions → four, plus topic stream).
- Prompt: PoisonedRAG `MULTIPLE_PROMPT` verbatim (quote once, cite Zou et al. and the code commit), context = top-5
  in rank order; Freeze C items (system message verbatim, dtype, attention, batch 1, greedy, 64 tokens, GPU lock
  file).
- Aliases: written expansion rules, author additions, generic aliases reviewed; stored in `manifest/answers.csv`.
- Labelling: SQuAD normalisation, token-boundary occurrence; targeted false / correct / both (manual, written rule
  `docs/labelling-rule.md`) / abstention / other error; 100-label spot check with seed 20261128.
- Compute: Colab free T4, fp16 (protocol §10).
- From files: number of distinct generations after caching, label counts per category, spot-check agreement, GPU and
  package versions (`results/final_answers/`, names TBD).

## 4.10 Statistical analysis and decision rules (≈ 550 words; W6)

- Unit: target (n = 50) or non-target (n = 50); per-target outcome = mean over five orders aligned by s; original and
  paraphrase averaged when both enter; snapshots and orders never independent units (protocol §8.2).
- Paired differences; 95% percentile bootstrap over targets, 10,000 resamples, seed; degenerate case reported as k/50
  with Clopper-Pearson one-sided upper bound.
- Primary comparisons: RQ1 one test, RQ2 one test (plus noise-floor rule, §5.3), RQ3 family of two with Holm; all
  else secondary and descriptive.
- Decision rules: "no change" / "change" / "inconclusive" with Δ = 0.10; limits for answer-rate equivalence at n = 50;
  "useful protection" criteria (i)–(iv) (protocol §8.3).
- Results conditional on one 100k clean sample.
- **T9** *Provisional caption:* "Primary comparisons, outcome, contrast, snapshot, inference method and decision rule
  for each research question." Feeds: protocol §8.2–8.3.

## 4.11 Preliminary study and reproduction (≈ 300 words; W6)

- The trial (Oct 2026): 10 targets, 50 released poison passages, 20,000 and 100,000 clean passages, three seeds, 100
  batches, early/late injection; exact poison 5/5 at every post-injection batch; rare HNSW misses concentrated on
  test21; Mahalanobis 0/50 at the oracle and the in-sample label-free thresholds (proposal §4.3).
- What it changed in the design: development-only status of the 10 targets, paraphrase as primary, gold in prefix,
  held-out calibration, level-generator seeding, saving scores.
- Reproduction: environment identical (55/55 packages); all embeddings bit-identical; all outputs byte-identical; one
  trial claim (misses vanish at efSearch 64/128) does not generalise (`docs/reproduction.md`).
- Terminology: "trial" (Oct 2026) vs "pilot" (gate 2, Nov 2026, 5 dev targets) — the gap re-check calls the trial
  "pilot"; do not copy that usage (`glossary.md`).
- **T10** *Provisional caption:* "Initial NQ trial with 100,000 random clean passages: retrieval success at injection
  and at batch 100 and poison slots, by search and injection time (recomputed from the trial's outputs)." Feeds:
  `results/trial/n100000/summary/rsr_summary.csv` (and `repro4a_*` for the identity check). Numbers by script, not
  from proposal Table 2.
- Author decision: keep here (default) or move to a §5.0 "Preliminary results".

## 4.12 Reproducibility, ethics and AI use (≈ 250 words; W6, final W13)

- Reproducibility: one config + one command per condition group, committed before the run; `run.json` contents;
  Parquet results and CSV summaries; cached retrieval and answers; trial outputs never overwritten; all thesis numbers
  from `results/` by script (protocol §9). Pointer to Appendix C and F.
- Ethics: public benchmark data only; no personal or company data; poison kept in isolated copies and labelled;
  dataset attribution and licences kept for redistributed text (proposal §4.4); dual-use note (defensive measurement,
  released attack only, no new attack).
- AI use: what AI tools did (code port, protocol drafting, paraphrase drafting, delegated target/paraphrase check,
  outlines) and the author's role; pointer to Appendix E (`docs/deviations.md`).

---

## Figures, tables and snippets of Chapter 4 (summary)

| ID | Type | Section | Data source | By script? |
|---|---|---|---|---|
| F2 | Design diagram | 4.1 | protocol §4 | own drawing |
| F3 | Corpus-layout diagram | 4.4 | protocol §2.6 + build logs (sizes) | sizes yes |
| T2 | Freezes (optional) | 4.1 | protocol §0 + freeze records | dates/hashes from records |
| T3 | Data sources and pins | 4.3 | `configs/data_sources.yaml` | yes (hashes/revisions) |
| T4 | Question sets | 4.3 | `manifest/` | yes |
| T5 | Condition grid C1–C14 | 4.5 | protocol §4.4 | design table |
| T6 | Measures | 4.7 | protocol §7 | design table |
| T7 | Admission rules | 4.8 | protocol §6 | design table |
| T8 | Calibration | 4.8 | calibration outputs | yes |
| T9 | Primary comparisons and decision rules | 4.10 | protocol §8 | design table |
| T10 | Trial summary | 4.11 | `results/trial/n100000/summary/` | yes |
| CS1–CS3 | Code snippets | 4.6, 4.8 | pipeline code after Freeze B | — |

## Protocol → methodology map

| Protocol | Methodology |
|---|---|
| §0 Freezes | 4.1 (T2) |
| §1.1–1.3 RQs, scope, expectations | 4.1 (and Ch. 1) |
| §2.1–2.5 Data, questions, poison, paraphrases | 4.3 |
| §2.6 Corpus layout | 4.4 |
| §3 Retrieval | 4.6 |
| §4 Streams and conditions | 4.5 |
| §5 Index comparison | 4.6 (indexes, diagnostics), 4.7 (measures), 4.10 (noise-floor rule) |
| §6 Admission filters | 4.8 |
| §7 Measures | 4.7 |
| §8.1 Answers | 4.9 |
| §8.2–8.3 Analysis, decisions | 4.10 |
| §9 Outputs | 4.12, Appendix C |
| §10 Pilot, hygiene, compute | 4.12 (hygiene in 6.6 threats), 4.9 (Colab) |
| §11 Implementation values | 4.6, 4.8, Appendix C (after Freeze B) |
