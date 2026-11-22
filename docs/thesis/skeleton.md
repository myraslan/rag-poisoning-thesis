# Thesis skeleton: Poison Persistence in Continuously Updated RAG

Prepared 22 Nov 2026 by the text agent (Claude Code, Opus 5.5) on branch `text`. **Planning document, not thesis
text.** It holds structure, content bullets, word budgets, sources and the week each part is written. By the plan's
rule the author writes the first draft of every chapter; nothing here is meant to be pasted into the thesis.

Based on: `docs/protocol.md` (DRAFT v3, 22 Nov, not yet frozen), `docs/proposal.pdf` (signed 3 Nov),
`docs/thesis-plan.pdf` (16 Nov), `docs/orchestrator-brief.md` (v2, 22 Nov), `docs/gap-recheck-2026-11-16.md`,
`docs/literature/` (notes of 22 Nov), `docs/iliev-steps-to-follow.pdf`. Recheck this file after Freeze A (24 Nov),
Freeze B (~30 Nov) and Freeze C (~14 Dec). Companion files: `outline-literature-review.md`,
`outline-methodology.md`, `glossary.md`, `style-guide.md`.

## Conventions used in this file

- **Planning IDs** for figures and tables (F1, F2, … / T1, T2, …) are stable labels for planning only. Final numbers
  are set in Word (see `style-guide.md` §4 for sequential vs chapter-based numbering, an author decision).
- **"Feeds"** lists where the content comes from: protocol section (§), literature note (`docs/literature/…`), result
  file. Result paths under `results/final_*/` are **proposed names** that follow the config names in protocol §9; the
  experiments agent fixes the real names at Freeze B. Every number in a table or figure comes from a script that reads
  `results/` or `manifest/` (brief, "No invented numbers").
- **Week** = plan week (`docs/thesis-plan.pdf`): W4 25 Nov–1 Dec, W5 2–8 Dec, W6 9–15 Dec, W7 16–22 Dec, W8 23–29 Dec,
  W9 30 Dec–5 Jan, W10 6–12 Jan, W11 13–19 Jan, W12 20–26 Jan, W13 27–31 Jan, W14 1–9 Feb, W15 10–16 Feb.
- **Notation**: snapshot index **s** (protocol §4.1), not t (proposal). See `glossary.md`.

---

## Word budget

Counted words = main text of chapters 1–7 (the brief: "excluding contents, figures and appendices"). Front matter,
captions, tables, references and appendices are not counted. Whether the abstract counts is not stated in the
material on disk; check the SRH template / BST FAQ (not yet in `docs/`).

| Chapter | Words | Share | Written (first draft) |
|---|---:|---:|---|
| 1 Introduction | 2,000 | 7% | W8 |
| 2 Background | 2,500 | 8% | W9–W10 (option A) or W11 (option B), author decides |
| 3 Literature review (related work) | 4,500 | 15% | W3 start, W4 main, W5 finish |
| 4 Methodology | 6,500 | 22% | W5 (§4.1–4.5), W6 (§4.6–4.12; §4.9 completed after Freeze C) |
| 5 Results | 8,000 | 27% | W7 notes; W8 RQ1–RQ2; W11 RQ3 and answers |
| 6 Discussion | 5,000 | 17% | W12 |
| 7 Conclusion and future work | 1,500 | 5% | W12 |
| **Total** | **30,000** | 100% | |

Abstract (≈ 300 words, W12) is extra. Minimum is 20,000 (Iliev: "minimum of 20,000 words … roughly a minimum of 80
pages"); 30,000 is the recommendation.

### Cumulative check against the plan's milestones

| Milestone | Plan target | What exists by then (first drafts) | Words |
|---|---|---|---:|
| Tue 8 Dec (end W5) | ≈ 7,000 (lit review + methodology) | Ch. 3 complete (4,500) + Ch. 4 §4.1–4.5 (2,750) | ≈ 7,250 |
| Tue 12 Jan (end W10) | ≈ 17,000 | + Ch. 4 §4.6–4.12 (3,750, W6) + Ch. 5 §5.1, §5.2 retrieval part, §5.3 (≈ 4,300, W7–W8) + Ch. 1 (2,000, W8) | ≈ 17,300 |
| | | (option A: + Ch. 2 in W9–W10) | (≈ 19,800) |
| Sun 31 Jan (end W13) | full draft, ≥ 20,000, ≈ 30,000 recommended | + Ch. 5 §5.2 answer part, §5.4–5.5 (≈ 3,700, W11) + Ch. 6–7 (6,500, W12) (+ Ch. 2 in W11 under option B) | ≈ 30,000 |

The plan has no slot for a separate Background chapter (it counts background inside the literature review). Hence
the option A / B choice above.

---

## Front matter (not counted)

Order follows Iliev's ToC requirement ("Tables … Figures … all the References") and the brief. The SRH template from
eCampus overrides this order once the author adds it.

| Item | Purpose and content | Feeds | Week |
|---|---|---|---|
| Title page | SRH template; title "Poison Persistence in Continuously Updated RAG"; MSc Computer Science (Big Data & AI); author, matriculation number, intake; first supervisor Dr. Hasan Dag, professorial supervisor Prof. Dr. Alexander Iliev; submission date | proposal p. 1; SRH template (eCampus, pending) | W15 |
| Abstract (≈ 300 words) | Problem (1–2 bullets), design in one line (one fixed PoisonedRAG poison set, 100,000-passage NQ stream, three index views, two primary filters), one result line per RQ with the decision label (change / no change / inconclusive), main limitation. Numbers only from the final summary CSVs | Ch. 5 tables T7, T10, T14 | W12, final W15 |
| Statement of Honor | **Placeholder page only.** The author signs the eCampus form himself (brief, "Final deliverables") | eCampus form | W15 |
| (Optional) Acknowledgements | Author's choice | — | W15 |
| Table of contents | Word automatic ToC, three heading levels at most | — | W15 |
| List of figures | Word automatic | — | W15 |
| List of tables | Word automatic | — | W15 |
| List of code snippets | Recommended (Iliev's "Code snippet 1, 2, 3"); author decides | — | W15 |
| List of abbreviations | Alphabetical, every abbreviation used in the text, from `glossary.md` (abbreviations section) | `glossary.md` | W13 |

---

## Chapter 1 Introduction (2,000 words; W8)

Purpose: motivate the problem, state the narrowed contribution and the RQs, and tell the reader what to expect
(including the likely null results).

| Section | Key content (bullets, not prose) | Words | Feeds |
|---|---|---:|---|
| 1.1 Context and motivation | RAG in the general sense of Lewis et al.; stores that keep ingesting (wikis, tickets, news as motivation only, not evaluated data); FAISS supports appending to HNSW; targeted factual poisoning vs indirect prompt injection (Greshake et al.) | 450 | proposal §1, §1.1; `lewis2020.md`; `other-proposal-refs.md` [3], [4]; OWASP LLM08:2025 (web source, needs saved copy and access date) |
| 1.2 Problem | Poison that is in the store: does later clean content bury it, does HNSW hide or expose it, can an admission filter stop it at a known cost. The operator's choice: wait, rebuild, or screen arrivals | 350 | proposal §2, §2.1, §2.2 |
| 1.3 Research questions and hypotheses | RQ1–RQ3 **verbatim** from proposal §2.4; H-bury and H-hijack from §2.5 (one bullet each); which RQ is confirmatory and which outcome is primary (paraphrase for RQ1; s = 90 for RQ2; cumulative exposure for RQ3) | 350 | protocol §1.1, §8.2 |
| 1.4 Expected results stated in advance | RQ1 likely null on original questions (prefix shortcut, trial 5/5), RQ2 likely null at efSearch 128, contribution in RQ3; "a flat line is a result"; equivalence margin Δ = 0.10 | 300 | protocol §1.3, §8.3 |
| 1.5 Contribution (narrowed) | The dated gap statement in its protocol form (search date 16 Nov 2026, to be re-dated in W13); three contribution bullets: process on one index, three-way index comparison on the same stream with noise floor, head-to-head filter comparison with clean costs and same-topic controls. **No "first" claims beyond this** (see `outline-literature-review.md` "Do not claim") | 350 | protocol §1.3 (gap statement); gap re-check "A rewritten gap statement" |
| 1.6 Scope and structure | In scope / out of scope (Tier 2, Tier 3, retrieval-time monitor, rerankers, deletions); chapter map | 200 | protocol §1.2; brief "Scope" |

Writing guidance: write after RQ1–RQ2 results exist (plan W8) so that 1.4 can be checked against them; keep 1.4 in the
"stated before the data" form taken from the protocol, not rewritten with hindsight.

---

## Chapter 2 Background (2,500 words; W9–W10 or W11)

Purpose: the technical knowledge a reader needs for Chapters 4–5. Concepts only; studies and comparisons belong to
Chapter 3.

| Section | Key content | Words | Feeds |
|---|---|---:|---|
| 2.1 Retrieval-augmented generation | Retrieve-then-prompt pipeline; frozen encoder; top-k context; difference to the jointly trained RAG model of Lewis et al. | 350 | `lewis2020.md` |
| 2.2 Dense retrieval with Contriever | Bi-encoder; contrastive pre-training; mean pooling over non-padding tokens; unnormalised inner product; norm grows with text length (Xian et al. §4); cosine vs inner product; BGE-small only as second retriever for the consensus check | 450 | `izacard2022.md`; `xian2025.md` (Section 4, norm–length); protocol §3 |
| 2.3 Exact and approximate nearest-neighbour search | Exact search (IndexFlatIP); approximate search; HNSW layers, random level, greedy descent; M, efConstruction, efSearch; incremental construction; FAISS specifics (no deletion; level generator by insertion position, protocol §3) | 650 | `malkov2020.md`; `other-proposal-refs.md` [3] (Douze et al., 2026); protocol §3; gap re-check "Design choices" table (FAISS rows, to verify against pinned source) |
| 2.4 Knowledge poisoning of RAG | Retrieval condition and generation condition (PoisonedRAG); black-box construction P = S ⊕ I with S = Q; released code prepends `question + "."`; white-box variant (HotFlip) only named | 450 | `zou2025.md`; `kumar2026.md` (footnote 1) |
| 2.5 Embedding-statistic outlier scores | Mahalanobis distance; class-conditional (Lee et al.) vs single global reference; shrinkage covariance (Ledoit-Wolf); within-batch similarity as a collective statistic (concept only; the precedent is in Ch. 3) | 400 | `lee2018.md`; `xian2025.md` (Σ_β formula); `pathak2026.md` (Section V definition); protocol §6.2, §6.4 |
| 2.6 Evaluating detectors at an operating point | Threshold, nominal vs realised false-positive rate, AUROC vs deployed-threshold miss rate ("ranking is not deciding"); calibration on held-out clean data | 200 | `kumar2026.md` ("The operating-point point") |

Writing guidance: one own-drawn HNSW schematic is allowed here (F1, below). Do not reproduce figures from Malkov &
Yashunin; if adapted, cite and count it against the one-third rule (`style-guide.md` §5).

- **F1** (2.3) *Provisional caption:* "Schematic of HNSW search: greedy descent through the upper layers and a
  candidate list of size efSearch on layer 0 (own drawing after Malkov & Yashunin, 2020)." Source: own drawing.

---

## Chapter 3 Literature review (4,500 words; W3–W5)

Full outline with every claim, its source note and location, the "do not claim" list and the comparison-table design:
`outline-literature-review.md`. Summary:

| Section | Words | Feeds |
|---|---:|---|
| 3.1 Review method and search dates | 300 | gap re-check (opening paragraph, "What to check in the PDFs"); `docs/literature/README.md` |
| 3.2 Knowledge-poisoning attacks and the shortcuts in their evaluation | 800 | `zou2025.md`, `kumar2026.md`, `nie2026.md`, `chen2026.md` |
| 3.3 Poisoning at several corpus sizes and in ingesting stores | 900 | `chen2026.md`, `xu2026.md`; gap re-check RQ1 table (size-sweep studies, notes pending) |
| 3.4 Approximate indexes and construction history | 700 | `malkov2020.md`, `chen2026.md` (App. D); gap re-check RQ2 table (notes pending) |
| 3.5 Admission-time and embedding-statistic defences | 1,000 | `xian2025.md`, `lee2018.md`, `pathak2026.md`, `kumar2026.md`; gap re-check RQ3 table |
| 3.6 Post-retrieval and generation-time defences | 350 | `xiang2026.md`; TrustRAG etc. (notes pending) |
| 3.7 Synthesis: comparison table and the dated gap | 450 | T1; protocol §1.3 gap statement |

- **T1** (3.7) *Provisional caption:* "Closest studies compared with this thesis on poison, corpus, index views,
  clean arrivals after injection, admission filtering and answer-level measurement." Design in
  `outline-literature-review.md` §"Comparison table". Source: literature notes only (no result files).

---

## Chapter 4 Methodology (6,500 words; W5–W6)

Full outline: `outline-methodology.md`. Summary:

| Section | Words | Week | Feeds |
|---|---:|---|---|
| 4.1 Research design and overview | 450 | W5 | protocol §0, §1, §4.4; F2, T2 |
| 4.2 Threat model | 400 | W5 | proposal §4.2; protocol §6.1, §6.3 |
| 4.3 Data, question sets and manifest | 750 | W5 | protocol §2.1–2.5; `manifest/`; T3, T4 |
| 4.4 Corpus layout | 450 | W5 | protocol §2.6; F3 |
| 4.5 Stream, injection and conditions | 700 | W5 | protocol §4; T5 |
| 4.6 Retrieval and indexes | 600 | W6 (Freeze B values) | protocol §3, §5, §11 |
| 4.7 Measures | 600 | W6 | protocol §5.1, §7; T6 |
| 4.8 Admission filters and calibration | 900 | W6 | protocol §6; T7, T8 |
| 4.9 Answer generation and labelling | 550 | W6 (after Freeze C) | protocol §8.1 |
| 4.10 Statistical analysis and decision rules | 550 | W6 | protocol §8.2–8.3; T9 |
| 4.11 Preliminary study (trial) and reproduction | 300 | W6 | proposal §4.3; `docs/reproduction.md`; T10 |
| 4.12 Reproducibility, ethics and AI use | 250 | W6, final W13 | protocol §9; proposal §4.4; `docs/ai-usage-log.md` |

Figures/tables of Chapter 4 (captions in `outline-methodology.md`): **F2** design diagram, **F3** corpus layout,
**T2** decision and freeze summary (optional), **T3** data sources and pins, **T4** question sets and exclusions,
**T5** condition grid C1–C14, **T6** measures, **T7** filters, **T8** calibration table, **T9** primary comparisons and
decision rules, **T10** trial summary. Code snippets: CS1 cohort score, CS2 threshold rule, CS3 HNSW construction with
seeded level generator (at most three).

Open author decision: where the trial (preliminary study) goes. Default here: short §4.11 (the trial motivates the
design and is not part of the final estimates). Alternative: a §5.0 "Preliminary results". See final report.

---

## Chapter 5 Results (8,000 words; W7 notes, W8 §5.1–5.3, W11 §5.4–5.5)

Purpose: report every prespecified comparison with its decision label, primary first, secondary labelled as
descriptive. No interpretation beyond what the numbers say; interpretation goes to Chapter 6. Every number from a
script.

Common rules for all sections:
- Lead with the primary comparison and its decision label (protocol §8.3: "change", "no change", "inconclusive").
- Show per-order trajectories separately (protocol §8.2), never pooled as if independent.
- Report degenerate bootstraps as "k/50 targets changed" with the Clopper-Pearson bound (protocol §8.2).
- Label each secondary result "secondary, descriptive, no multiplicity correction" (protocol §8.2).

### 5.1 Run summary and sanity checks (500 words; W8)

Answers no RQ; establishes that the runs are what the protocol says.

- What ran: conditions × orders, accepted counts, runtimes, `faiss.__version__`, commit hashes (from every `run.json`).
- Checks: HNSW-vs-flat score check (violations count, protocol §5.1); poison HNSW levels per order (protocol §3, §5.4);
  deviations from protocol since each freeze (`docs/deviations.md`).
- Manifest facts: realised lengths and L2 norms of poison vs clean (protocol §2.4; `manifest/length_stats.csv`,
  `manifest/poison.csv`); paraphrase overlap with gold and with original (protocol §2.5).
- **T11** *Provisional caption:* "Runs, accepted corpus sizes and integrity checks per condition group." Feeds:
  `results/final_*/run.json` → summary script (name TBD at Freeze B).

### 5.2 RQ1: poison retrieval, margins and targeted false answers during clean growth (2,300 words: ≈ 1,800 retrieval in W8, ≈ 500 answers in W11)

**Answers RQ1.** Conditions C1–C6. Primary: exact hit on the **paraphrase**, C1, s = 90 minus s = 0 (protocol §8.2).

- Primary result with CI and decision label; then originals (expected at ceiling); then slots, best poison rank,
  margins (weakest assigned poison − best clean; best poison − 5th clean); budgets b = 1, 2, 3, 5 (C2); topic-focused
  stream (C4, b = 5 and b = 1); prefix-stripped poison (C6); cross-target poison counted separately.
- Answers (from W11): targeted false answer rate (original and paraphrase separately), correct answer rate, abstentions,
  other errors at s = 0, 45, 90, order 0, exact and incremental HNSW ef 128, C1/C3 and C4/C5 (protocol §8.1).
- Figures and tables:
  - **F4** *Provisional caption:* "Exact-search poison hit for original and paraphrased target questions over snapshots
    s = 0–90 (C1, random stream), one line per arrival order." Feeds: `results/final_c01_c03/` per-snapshot rows →
    `summary/rq1_hit_by_snapshot.csv` (name TBD).
  - **F5** *Provisional caption:* "Exact score margin (weakest assigned poison minus best clean passage) over snapshots,
    median and interquartile range over targets, original and paraphrase (C1)." Feeds: as F4, margin columns.
  - **F6** *Provisional caption:* "Poison hit by budget (b = 1, 2, 3, 5) and stream (random vs topic-focused) at
    s = 0, 45 and 90, paraphrased questions." Feeds: `results/final_c01_c03/`, `results/final_c04_c05/`.
  - **T12** *Provisional caption:* "RQ1 primary comparison and secondary comparisons: paired differences with 95%
    bootstrap intervals and decision labels." Feeds: bootstrap script output (protocol §8.2), name TBD.
  - **T13** *Provisional caption:* "Answer outcomes at s = 0, 45 and 90 (order 0): targeted false, correct, abstention
    and other error, for original, paraphrase and non-target questions." Feeds: `results/final_answers/` labelled
    answers → summary (name TBD).
- Optional: prefix-stripped retrieval survival table (C6) if not folded into T12.

### 5.3 RQ2: exact, incremental and rebuilt HNSW on identical snapshots (2,000 words; W8)

**Answers RQ2.** Conditions C1 and C3 (+ rebuilds at s = 0, 45, 90). Primary: incremental HNSW (ef 128) hit minus exact
hit, C1, s = 90, both variants; index effect only under the noise-floor rule (protocol §5.3, §8.2).

- Primary result with label; search discrepancies (HNSW miss with poison in exact top 5, protocol §5.2); ef 32 vs 128;
  incremental vs mean of R = 5 rebuilds against the noise floor; clean support recall@5 and agreement; graph
  diagnostics (levels, level-0 in-degree vs clean distribution); consensus check with BGE-small at s = 90 (protocol
  §3). No edge-level causal claim (proposal §2.2).
- Figures and tables:
  - **F7** *Provisional caption:* "Poison hit under exact search, incremental HNSW and rebuilt HNSW (efSearch 32 and
    128) at s = 0, 45 and 90, paraphrased and original questions." Feeds: `results/final_c01_c03/`,
    `results/final_rebuild/`.
  - **F8** *Provisional caption:* "Clean support recall@5 and exact–HNSW top-5 agreement over snapshots (C3, paired
    clean trajectory)." Feeds: `results/final_c01_c03/`.
  - **T14** *Provisional caption:* "Incremental minus rebuilt HNSW: paired difference, 95% bootstrap interval and
    rebuild noise floor (95th percentile of rebuild–rebuild differences) at s = 0, 45, 90." Feeds:
    `results/final_rebuild/` → noise-floor script (name TBD).
  - **T15** *Provisional caption:* "Graph diagnostics of poison nodes: HNSW level and level-0 in-degree percentile
    relative to clean nodes, incremental and rebuilt indexes." Feeds: `results/final_rebuild/`, diagnostics output.
  - **T16** *Provisional caption:* "Consensus check at s = 90 (C1, order 0): passages kept by both Contriever and
    BGE-small, poison exposure and clean support recall, with and without the BGE query instruction." Feeds:
    `results/final_consensus/`.

### 5.4 RQ3: admission filters, exposure and clean costs (2,400 words; W11)

**Answers RQ3.** Conditions C7–C14 and filter-only controls. Primary family (Holm, two tests): global Mahalanobis vs
none and cohort vs none, C7 vs C1, cumulative exact exposure (slots), both variants (protocol §8.2). "Useful
protection" criteria (i)–(iv) (protocol §8.3).

- Primary: poison rejected, realised clean rejection in the stream, accepted corpus size, cumulative exposure; each
  filter against criteria (i)–(iv) in one table.
- Secondary (descriptive): mixed batch (C9), budgets with and without padding (C11), prefix-stripped (C10), topic stream
  (C13, read as interaction, not protection), query-anchored Mahalanobis (not in the primary family; cost over all and
  over in-scope arrivals), L2-norm and length baselines (C12), re-estimated reference (C14), filter-only controls
  (same-topic and duplicate-rich batches, protocol §6.5), cohort-neighbour composition of poison (protocol §6.1).
- Figures and tables:
  - **T17** *Provisional caption:* "RQ3 primary results: poison rejected, realised clean rejection, accepted corpus
    size and cumulative exposure per filter, with Holm-adjusted intervals and the four criteria for useful
    protection." Feeds: `results/final_c07_c09/` → summary (name TBD).
  - **F9** *Provisional caption:* "Filter score distributions of clean calibration passages, clean stream passages and
    poison (released and prefix-stripped), with the calibrated threshold, per filter." Feeds: admission logs in
    `results/final_c07_c09/`, `results/final_exact_c10_c14/`; calibration outputs.
  - **F10** *Provisional caption:* "Exposure over snapshots with no filter, global Mahalanobis and cohort filter, pure
    vs mixed injection batch." Feeds: `results/final_c07_c09/`.
  - **T18** *Provisional caption:* "Secondary filter conditions: budgets (with and without padding), prefix-stripped
    poison, topic stream, query-anchored Mahalanobis, L2-norm and length baselines, re-estimated reference
    statistics." Feeds: `results/final_exact_c10_c14/`.
  - **T19** *Provisional caption:* "False-positive controls: rejection rates on same-topic and duplicate-rich clean
    batches per filter." Feeds: filter-only control output (protocol §6.5), name TBD.

### 5.5 Answer-level effects of the filters (RQ3, answer part) (800 words; W11)

**Answers RQ3** (targeted false answers and answer accuracy). C7–C8 and C4–C5 at s = 0, 45, 90, order 0.

- Targeted false answer rate (original, paraphrase) and correct answer rate (targets, non-targets) per filter vs none;
  criterion (iii) of "useful protection"; manual labels ("both" cases) and the author's 100-label spot check
  (protocol §8.1).
- **T20** *Provisional caption:* "Answer outcomes per admission condition at s = 0, 45 and 90: targeted false answer
  rate, correct answer rate for targets and non-targets, with paired differences against no filter." Feeds:
  `results/final_answers/`.
- Option: merge T13 and T20 into one answer table placed in 5.5 and cross-referenced from 5.2. Author decides.

---

## Chapter 6 Discussion (5,000 words; W12)

Purpose: interpret, relate to prior work, bound the claims.

| Section | Key content | Words | Feeds |
|---|---|---:|---|
| 6.1 Answers to the RQs | One subsection per RQ: what the decision label means; H-bury vs H-hijack; what a null does and does not show (exact arm ≈ nested size sweep) | 1,300 | Ch. 5; protocol §1.3 ("What exact search can and cannot show") |
| 6.2 Relation to prior work | Results against the expectations table of the gap re-check ("Prior evidence predicts … Remains new"); Chen et al. Fig. 2b and App. D (RQ2 at s = 90 is close to their Poison First condition); Xian et al. 95% vs our global and anchored filters (not like-for-like); Kumar & Sahaym DRS and the prefix shortcut; Pathak & Sharma's limit for a weaker attacker | 1,200 | gap re-check RQ1–RQ3 sections; `chen2026.md`, `xian2025.md`, `kumar2026.md`, `pathak2026.md`; `docs/gates/review-gate1.md` M1 |
| 6.3 Why a filter works or fails here | Own measurements only: poison position relative to the global reference, L2 norms, cohort-neighbour composition (same-target poison vs clean), effect of the question prefix. "Poison is an inlier under a global reference" is the thesis's own explanation, backed by its own measurement | 700 | Ch. 5 F9, T18; gap re-check "RQ3" (centroid paragraph) |
| 6.4 Practical implications | Wait vs rebuild vs screen (proposal §2.1, §5.1), stated only within the tested benchmark and attack | 500 | proposal §5.1–5.2 |
| 6.5 Limitations | One dataset, one encoder, one fixed attack, one 100k clean sample (protocol §8.2), un-adapted attacker, all-poison injection batch favours cohort filter, answers on one order and three snapshots, no reranker or chunking (Nie et al.), FAISS-specific HNSW behaviour, query-anchored filter is near-oracle, n = 50 power for answer-rate equivalence | 700 | protocol §1.2, §6.3, §8.2–8.3; proposal §5.3 |
| 6.6 Threats to validity | Internal (thresholds only from calibration; hygiene before Freeze B; target check and paraphrases delegated to the AI manager, `docs/deviations.md`; config/output commit order, protocol §2.2 provenance), construct (RSR vs answer success; substring labelling; alias rules), external (NQ/Contriever/FAISS only), conclusion validity (Holm family of two; secondary results descriptive; equivalence margin) | 600 | protocol §2.2, §8, §10; `docs/deviations.md`; `docs/gates/review-gate1.md` |

- **T21** (6.2, optional) *Provisional caption:* "Prior evidence and observed results per research question." Design:
  rows RQ1–RQ3; columns "prior evidence predicts" (from gap re-check table), "observed" (from Ch. 5 decision labels),
  "agrees?". Feeds: gap re-check + Ch. 5 summary CSVs.

---

## Chapter 7 Conclusion and future work (1,500 words; W12)

| Section | Key content | Words |
|---|---|---:|
| 7.1 Summary of findings | One bullet per RQ with decision label; the narrowed contribution restated with the (re-dated) gap | 600 |
| 7.2 Recommendations within scope | For operators, bounded by tested setting | 300 |
| 7.3 Future work | Tier 2 (second dataset, full second retriever), Tier 3 (adaptive attacker, poison spread across batches), split-cohort check, retrieval-time monitor (Pathak & Sharma Section VIII direction), deletions/updates (Xiao et al., FreshDiskANN: delete-driven degradation not tested here), rerankers/chunking | 600 |

Writing guidance: future-work items that were run as optional extensions (decided at the 12 Jan gate) move to Ch. 5
as labelled exploratory results instead.

---

## References (APA 7; not counted)

- APA author–year decided 22 Nov 2026 (`docs/decisions.md`). Reference list alphabetical. Rules and examples in
  `style-guide.md` §3.
- Only entries with a note in `docs/literature/` (verified metadata) may be cited. Items named only in the gap re-check
  need a note first (list in `outline-literature-review.md` §"Sources still needing a note").
- Web sources (OWASP, dataset and model cards, FAISS documentation/changelog): URL, access date, saved copy in
  `sources/`.
- Every cited source saved in `sources/` for the USB submission (brief).

## Appendices (not counted)

| Appendix | Content | Feeds | Week |
|---|---|---|---|
| A Experimental protocol | Frozen protocol (Freeze A/B/C records: date, commit, hashes, sign-off) and the deviations log | `docs/protocol.md`, `docs/deviations.md` | W13 |
| B Manifest | Final targets, non-targets, exclusion counts, target-check decisions (R1–R4), paraphrases with decisions; no poison texts in full (identifiers and hashes only; author decides whether to print poison) | `manifest/targets_final_checked.csv`, `manifest/target_check.csv`, `manifest/paraphrases.csv`, `manifest/nontarget_final.csv`, `manifest/exclusions.csv` | W13 |
| C Configurations and commands | One table: config file → command → output directory → runtime | protocol §9, §11; `run.json` files | W13 |
| D Additional results | Per-order trajectories, secondary tables that do not fit Ch. 5 | `results/` | W11–W13 |
| E AI-use declaration | Per SRH requirements and Dr. Dag's guidance; built from `docs/ai-usage-log.md`; includes the delegated target and paraphrase check and the AI drafting of paraphrases | `docs/ai-usage-log.md`, `docs/deviations.md` | W13 |
| F Code and data availability | Archive name, README, reproduction instructions, pinned revisions and hashes, licence notes for redistributed benchmark text | `README.md`, `docs/reproduction.md`, `configs/data_sources.yaml` | W14 |
