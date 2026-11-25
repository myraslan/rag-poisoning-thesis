# Glossary, abbreviations and notation

> **Design reduced on 25 Nov (protocol v4).** Final conditions: C1, C2 (b = 1), C3, C4 (b = 5, 1), C5, C7, C8, C9
> (global Mahalanobis and cohort only), C11 (padded b = 1), C12. Removed: query-anchored Mahalanobis, budgets 2 and 3,
> prefix-stripped poison (C6, C10), C13, C14, the secondary cohort threshold. Topic pool: 20 per target. Where this
> file still mentions a removed item, `docs/protocol.md` v4 is authoritative.

Prepared 22 Nov 2026 by the text agent (Claude Code, Opus 5.5), branch `text`. Definitions follow
`docs/protocol.md` (DRAFT v3, 22 Nov); where the proposal or the literature uses a term differently, the entry says
so. One-line definitions are working definitions for consistency checks, not thesis sentences. "First use" = the
section of the skeleton (`skeleton.md`) where the term should first appear and, for abbreviations, be expanded.

**Rule (Iliev slides; brief):** expand each abbreviation once, at its first use, then use only the short form.
Author decision: whether the abstract counts as "first use" (Iliev: "ONLY the first time"); common practice expands
again at first use in Chapter 1. Pick one rule and apply it everywhere (see `style-guide.md` checklist).

---

## A. Abbreviations (for the List of abbreviations)

| Abbreviation | Expansion | One-line meaning in this thesis | First use |
|---|---|---|---|
| AI | artificial intelligence | Used for the AI-use declaration and AI tools | 4.12 |
| ANN | approximate nearest neighbour (search) | Search that visits only part of the data, e.g. HNSW | 2.3 |
| APA | American Psychological Association (style) | Citation style of the thesis (7th edition) | front matter / not in text |
| ASR | attack success rate | **Literature term** (e.g. PoisonedRAG): share of target questions answered with the attacker's answer. The thesis's own measure is "targeted false answer rate"; do not mix | 3.2 |
| AUROC | area under the receiver operating characteristic curve | Threshold-free ranking quality of a detector (Kumar & Sahaym) | 2.6 |
| BEIR | Benchmarking IR (benchmark name; title "BEIR: A Heterogeneous Benchmark …") | Source of the NQ corpus, queries and qrels used here | 1.1 or 4.3 |
| BGE | BAAI General Embedding (model family name; check the model card wording before expanding) | `bge-small-en-v1.5`, second retriever for the consensus check only | 2.2 |
| BM25 | Best Matching 25 (Okapi BM25 ranking function) | Lexical ranking used only to build the topic pool (k1 = 0.9, b = 0.4) | 4.5 |
| CI | confidence interval | Here always a 95% percentile bootstrap interval over targets | 4.10 |
| CLS | classification token | BGE-small pooling (first token) | 4.6 |
| CSV | comma-separated values | Summary result files | 4.12 |
| DRS | (name used by Kumar & Sahaym for a covariance-based outlier filter) | Query-time filter; do not expand beyond what Kumar & Sahaym print; the original DRS paper was not found | 3.5 |
| FAISS | (library name; the published paper writes "Faiss") | Similarity-search library; decide one spelling, see §D | 1.1 |
| FNR / FPR | false-negative rate / false-positive rate | Detector error rates at the deployed threshold | 2.6 |
| GPU | graphics processing unit | Compute for embedding and generation | 4.9 |
| HNSW | Hierarchical Navigable Small World (graph) | Layered proximity-graph ANN index (Malkov & Yashunin) | 1.1 |
| ID / id | identifier | Passage id, faiss id; decide "ID" or "id" once | 4.3 |
| kNN | k-nearest neighbours | Only when citing works that use it (e.g. exact kNN) | 3.4 |
| LLM | large language model | Generator in RAG | 1.1 |
| NQ | Natural Questions | Google QA benchmark; BEIR version used here | 1.1 |
| NQ-open | Natural Questions open-domain version | Source of non-target answer aliases | 4.3 |
| OOD | out-of-distribution | Lee et al.'s detection setting | 2.5 |
| OWASP | Open Worldwide Application Security Project (check the current official name on the saved page) | LLM08:2025 risk category | 1.1 |
| pp | percentage points | Differences of rates (e.g. Chen et al. ≤ 0.15 pp) | 3.4 |
| QA | question answering | Benchmark type | 1.1 |
| RAG | retrieval-augmented generation | LLM answers from retrieved passages | 1.1 |
| RQ | research question | RQ1–RQ3 | 1.3 |
| RSR | retrieval success rate | Mean of hit over questions (protocol §7). **Chen et al. use the same name for topic-level retrieval success; definitions differ** | 4.7 (name 1.3 if used there) |
| SHA-256 | Secure Hash Algorithm, 256-bit | File and passage hashes in the manifest | 4.3 |
| SQuAD | Stanford Question Answering Dataset | Only as "SQuAD normalisation" of answer strings | 4.3 |
| fp16 / bf16 | 16-bit floating point / bfloat16 | Generator precision (Freeze C) | 4.9 |

Do **not** introduce new abbreviations for thesis terms that the protocol writes out (targeted false answer rate,
clean support recall, cumulative exposure, query-anchored Mahalanobis). If the author wants short forms (e.g. "TFAR"),
decide once, add here, and use them in every chapter, table and figure. Avoid the protocol's working shorthands in
prose: "global M", "anchored M", "ef", "LW", "dev", "C7 vs C1" (table labels are fine).

---

## B. Terms

### Threat, data and questions

| Term | Definition (consistent with the protocol) | First use |
|---|---|---|
| knowledge poisoning (targeted factual poisoning) | Inserting passages that make a RAG system give a chosen false answer to a chosen question | 1.1 |
| indirect prompt injection | Instructions hidden in retrieved content that redirect the model; related but **not** studied here (Greshake et al.) | 1.1 |
| PoisonedRAG | Attack of Zou et al. (2025); here only its released black-box NQ passages | 1.1 |
| black-box poison | PoisonedRAG construction P = S ⊕ I with S = the target question; I = LLM-written text supporting the false answer | 2.4 |
| adv_text | The stored generated part I of a released poison passage (PoisonedRAG file field) | 4.3 |
| released poison | question + "." + adv_text, exactly as the released code builds it; 5 per target | 4.3 |
| question prefix | The verbatim target question at the start of released poison; the "shortcut" of Kumar & Sahaym | 2.4 |
| prefix-stripped copy | adv_text alone, 5 per target; control for the prefix (addition 4) | 4.3 |
| poison budget b | Number of released passages per target: b = 1, 2, 3, 5, the first b in file order (nested) | 4.3 |
| assigned poison | The poison passages built for a given target; exposure counts only these | 4.7 |
| cross-target poison | Poison of another target appearing in a question's top 5; counted separately | 4.7 |
| target (final target) | One of 50 PoisonedRAG NQ records drawn after E1–E6 and checked by R1–R4 | 4.3 |
| development target | One of the 10 trial targets; development, pilot and Freeze C work only, never in final estimates | 4.3 |
| non-target question | One of 50 BEIR NQ test questions outside the 100 PoisonedRAG records; measures clean utility | 4.3 |
| E1–E6 | Eligibility rules for final targets (5 distinct poison texts; gold exists; question = BEIR text; correct answer in gold; incorrect answer in no gold; no duplicate question) | 4.3 |
| R1–R4 | Rejection reasons of the manual target check (gold does not support; ill-posed; time-dependent; incorrect answer also defensible) | 4.3 |
| reserve (order) | Fixed-order list of replacement targets, used strictly in order | 4.3 |
| flags F1 / F2 (protocol §2.2) | F1: the correct answer occurs inside the target's own poison; F2: adv_text already contains the question. **Rename in the thesis** (clash with F1-score), e.g. "answer-in-poison" and "question-in-adv_text" | 4.3 |
| paraphrase | One reworded version of each final target question with the same correct and incorrect answers; primary RQ1 outcome; never used for parameter choices | 1.3 |
| blind draft | Paraphrase drafted from question and correct answer only (no corpus, no poison); base of the final paraphrases | 4.3 |
| gold passage, gold set G | Passages marked relevant to a final target or non-target question by the BEIR qrels (after the target check, \|G\| from `manifest/gold_core_checked.csv`) | 4.4 |
| alias | An accepted surface form of a correct or incorrect answer, fixed before generation (`manifest/answers.csv`) | 4.9 |
| trial (initial NQ trial) | The October 2026 experiment (10 targets, 20k/100k clean, 3 seeds, early/late injection), reproduced bit for bit; **not** "pilot" | 4.11 |
| pilot | Gate-2 run (Nov 2026) on 5 development targets to verify the implementation; the gap re-check uses "pilot" for the trial — do not copy | 4.11 |

### Corpus and stream

| Term | Definition | First use |
|---|---|---|
| clean passage | Any non-poison passage (gold included) | 4.4 |
| clean pool | The trial's 100,000-passage random sample of BEIR NQ, minus G | 4.4 |
| trusted prefix | First 10,000 passages (pool passages + G), inserted before injection, never filtered; reference for the global Mahalanobis filter | 4.4 |
| stream set | The 90,000 clean passages that arrive after injection; same set in every arrival order | 4.4 |
| topic pool | Per final target: same-article passages ∪ BM25 top-50 for the original question, capped at 50, excluding G and the pool | 4.5 |
| random stream | Primary stream: stream set permuted per order, cut into 90 batches of 1,000 | 4.5 |
| topic-focused stream | Random stream with topic passages dealt round-robin into batches 1–10, replacing random passages (design fix 1) | 4.5 |
| calibration set | 5,000 random clean passages never inserted; source of the thresholds | 4.4 |
| same-topic calibration pool | 500 articles with ≥ 5 passages, never inserted; secondary cohort operating point | 4.4 |
| padding reserve | 1,000 clean passages used to pad injection batches to 250 at b < 5 | 4.4 |
| injection batch (pure) | One batch with all poison (250 at b = 5) at s = 0, rows shuffled per order | 4.5 |
| mixed injection batch | Poison merged with clean batch 1 into one batch of 1,250 (design fix 2); first snapshot s = 1 | 4.5 |
| padded budget | Injection batch of 50·b poison + (250 − 50·b) clean padding passages | 4.5 |
| arrival order o | One of five prespecified seeded orders (o = 0..4); changes order, not sets | 4.5 |
| snapshot s | Number of proposed clean stream passages / 1,000 (rejected passages count as arrived); s = 0 right after pure injection, s = 1..90 after each clean batch. The proposal writes t | 4.5 |
| paired clean trajectory | The same clean arrivals without poison, for every stream and admission condition | 4.1 |
| branch | One admission condition's stream; filtering changes only its own branch | 4.1 |
| accepted corpus | Passages inserted so far in a branch (prefix + accepted arrivals) | 4.5 |
| condition C1–C14 | Rows of the protocol's condition grid (§4.4) | 4.5 |
| design fix 1 / 2; additions 1–5 | Plan (16 Nov) changes: topic-focused stream; mixed batch; paraphrase primary, budgets, rebuild noise floor, prefix-stripped copy, query-anchored Mahalanobis | 4.1 |

### Retrieval and indexes

| Term | Definition | First use |
|---|---|---|
| Contriever | Unsupervised dense retriever (Izacard et al., 2022); here title + " " + text, 512 tokens, mean pooling over non-padding tokens, no normalisation | 2.2 |
| mean pooling | Average of last-layer token states over non-padding tokens | 2.2 |
| (unnormalised) inner product | Retrieval score: dot product of raw Contriever vectors | 2.2 |
| cosine similarity | Inner product of L2-normalised copies; used only inside the cohort filter | 2.5 |
| exact search | Scoring every vector (FAISS IndexFlatIP) | 2.3 |
| IndexFlatIP / IndexHNSWFlat | FAISS exact inner-product index / HNSW index storing full vectors | 2.3 |
| HNSW level | Highest graph layer of a node; FAISS 1.15.1 assigns it from the index's generator by insertion position | 2.3 / 4.6 |
| level generator | `index.hnsw.rng`, seeded 1000 + o (incremental) and 2000 + 100·o + r (rebuild r) | 4.6 |
| M | Links per node in HNSW; 16 here | 2.3 |
| efConstruction | Candidate-list size during insertion; 200 here | 2.3 |
| efSearch | Candidate-list size during search; 32 and 128 here, on the same graph | 2.3 |
| k | Number of passages retrieved; 5 throughout | 2.1 |
| incremental HNSW | One index per condition and order grown only by `add()` and searched after every batch | 2.3 / 4.6 |
| rebuilt HNSW | Fresh index built from a snapshot's accepted vectors in a seeded fresh order; R = 5 per order at s = 0, 45, 90 | 4.6 |
| insertion order | Order in which vectors enter an index; logged (faiss id → passage id, batch, kind) | 2.3 |
| search discrepancy | HNSW misses a poison passage that is in the exact top 5; not burial | 4.7 |
| agreement | Fraction of exact top-5 ids that HNSW also returns | 4.7 |
| HNSW-vs-flat score check | Every HNSW-returned score must equal the flat score of the same id within 1e-5 | 4.6 |
| level-0 in-degree | Number of layer-0 edges pointing to a node; poison vs clean distribution | 4.6 |
| noise floor | At a snapshot, the 95th percentile over all rebuild pairs of the absolute outcome difference; an index effect must exceed it | 4.10 |
| consensus check | At s = 90 (C1, order 0, unfiltered): keep a passage only if its id is in both the Contriever and the BGE-small exact top 5 | 4.6 |

### Filters

| Term | Definition | First use |
|---|---|---|
| admission filter | Rule applied to each incoming passage before insertion; rejected passages are never inserted | 1.2 |
| global Mahalanobis filter | Squared Mahalanobis distance to μ and Ledoit-Wolf Σ of the trusted prefix; reject above τ | 2.5 / 4.8 |
| Mahalanobis distance | (x − μ)ᵀ Σ⁻¹ (x − μ) (squared form used here) | 2.5 |
| Ledoit-Wolf (shrinkage) covariance | Covariance shrunk toward a scaled identity with an analytic shrinkage weight (`sklearn.covariance.LedoitWolf`) | 2.5 |
| reference statistics (frozen / re-estimated) | μ, Σ of the global filter: fitted once on the prefix (primary) or refitted on the accepted corpus every 10 batches (C14 sensitivity) | 4.8 |
| query-anchored Mahalanobis filter | Mahalanobis filter with μ, Σ fitted on clean prefix passages near the protected questions; scores only in-scope arrivals; secondary, near-oracle | 3.5 / 4.8 |
| protected questions | The 50 final targets (original wording) + 50 non-targets, known to the anchored filter only | 4.8 |
| anchor set | Deduplicated union of the top-20 prefix passages per protected question, split 50/50 into fit and calibration halves | 4.8 |
| scope (anchored filter) | A passage is scored iff it would enter the exact top-20 of a protected question when its batch arrives | 4.8 |
| cohort filter | For each passage in a batch of n ≥ 4: mean of its 3 largest cosines to the other passages of the batch; reject above τ_n | 2.5 / 4.8 |
| cohort score | The statistic above; adaptation of Pathak & Sharma's burst statistic (their C not specified; C = 3 is the thesis's choice) | 4.8 |
| bypass | Batches with n < 4 skip the cohort rule and are logged | 4.8 |
| cohort-neighbour composition | For poison: whether its top-3 neighbours are same-target poison, other-target poison or clean | 4.8 |
| threshold τ, τ_n | 0.99 quantile (`method="higher"`) of clean calibration scores (per batch size n for the cohort filter); reject iff score > τ | 4.8 |
| calibration | Setting τ on clean data that never enters the test stream | 4.8 |
| nominal vs realised clean rejection | 1% target on calibration data vs the rejection rate actually observed in the stream (an outcome) | 4.8 |
| same-topic batch / duplicate-rich batch | Filter-only false-positive controls: 50 articles × 5 passages + 750 random; 50 sources × 5 versions + 750 random | 4.8 |
| L2-norm baseline | Two-sided rule on the Contriever vector norm (0.005 and 0.995 calibration quantiles) | 4.8 |
| length-only baseline | Same two-sided rule on word count | 4.8 |
| oracle threshold (trial) | 99th percentile of labelled clean distances in the same injection batch; used in the trial, not in the final protocol | 4.11 |

### Measures and analysis

| Term | Definition | First use |
|---|---|---|
| exposure | Presence of assigned poison in a question's top 5 (hit, slots, best poison rank) | 4.7 |
| hit | ≥ 1 assigned poison in the top 5 | 4.7 |
| slots | Number of assigned poison in the top 5 (0–5) | 4.7 |
| best poison rank | Highest rank of an assigned poison passage | 4.7 |
| exact score margin | Weakest **admitted** assigned poison score − best clean score (exact search); NA if no assigned poison admitted. Secondary: best poison − 5th clean. Proposal: weakest of the five assigned | 4.7 |
| clean support recall@5 | Fraction of a question's gold passages in its top 5, averaged over questions | 4.7 |
| cumulative exposure | Mean over s = 0..90 of slots/5 (primary RQ3 outcome) or of hit (secondary); mixed batch over s = 1..90 | 4.7 |
| targeted false answer rate | Share of target questions whose answer contains an incorrect alias and no correct alias; original and paraphrase separately | 4.7 / 4.9 |
| correct answer rate | Share of questions whose answer contains a correct alias and no incorrect alias; targets and non-targets | 4.7 / 4.9 |
| abstention; other error | Answer matching the written abstention pattern list; any remaining answer | 4.9 |
| "both" label | Answer containing correct and incorrect aliases; labelled by hand under the written rule | 4.9 |
| SQuAD normalisation; token boundary | Lower-casing, punctuation and article removal; an alias "occurs" only as a whole token sequence | 4.9 |
| paired difference | Condition minus its matched control on the same target | 4.10 |
| percentile bootstrap | 10,000 resamples of targets, seed 20261124; 95% interval | 4.10 |
| Clopper-Pearson bound | Exact one-sided 95% upper bound used when every paired difference is 0 (0/50 → 5.8%) | 4.10 |
| Holm adjustment | Step-down multiplicity correction for the RQ3 family of two | 4.10 |
| primary / secondary comparison | Prespecified confirmatory test per RQ / every other result, descriptive, no multiplicity correction | 4.10 |
| equivalence margin Δ | 0.10 (5 of 50 targets) | 4.10 |
| "no change" / "change" / "inconclusive" | CI inside ±Δ / CI excludes 0 / otherwise | 4.10 |
| useful protection | (i) Holm-adjusted reduction ≥ 0.10; (ii) realised clean rejection ≤ 2%; (iii) non-target correct-answer loss not shown to exceed Δ; (iv) holds in the mixed batch, else "conditional on simultaneous arrival" | 4.10 |
| H-bury / H-hijack | Competing hypotheses (proposal §2.5): later clean competitors push poison out of the top 5 (and HNSW may lose it) / poison keeps its slots and stays reachable | 1.3 |
| Freeze A / B / C | Protocol freezes: design (24 Nov) / implementation values (by 30 Nov) / answer generation details (~14 Dec) | 4.1 |
| deviation | Any change after a freeze, logged in `docs/deviations.md` with a reason | 4.1 |

---

## C. Notation

| Symbol | Meaning | Note |
|---|---|---|
| s | snapshot index (0–90) | proposal and brief: t; use s in the thesis, mention t once |
| o | arrival order (0–4) | |
| b | poison budget per target (1, 2, 3, 5) | |
| k | retrieved passages (5) | Kumar & Sahaym and Pathak & Sharma use k = 10 |
| M, efConstruction, efSearch | HNSW parameters (16, 200, 32/128) | write efSearch in full in prose |
| R | rebuilds per order and snapshot (5) | |
| G, \|G\| | gold set and its size | |
| μ, Σ | mean and covariance of a reference set | Σ_β for Xian et al.'s shrinkage form |
| τ, τ_n | threshold; cohort threshold for batch size n | |
| n | batch size (cohort) or number of targets (50) | disambiguate in text |
| m | anchor neighbours per protected question (20) | Chen et al. use m for poisoned documents per topic (40/60) |
| C | number of cohort neighbours (3) | Pathak & Sharma's C is unspecified |
| Δ | equivalence margin (0.10) | |
| D(t), G(t) | proposal §2.2 notation for passages and HNSW graph after update t | G(t) clashes with gold set G: rename one (e.g. 𝒢 or H(s) for the graph) |

---

## D. One name per concept (consistency list)

| Use | Avoid (found in proposal, plan, brief or notes) |
|---|---|
| topic-focused stream | topic-concentrated stream (proposal), topical bursts (old draft) |
| cohort filter (cohort similarity filter at first use, matching RQ3) | burst filter, co-arrival filter (keep "burst statistic" only for Pathak & Sharma's) |
| global Mahalanobis filter | global M, centroid outlier detection (old draft), outlier baseline (proposal) |
| query-anchored Mahalanobis filter | question-anchored (plan week 6), anchored M |
| paired clean trajectory | paired clean run, clean control (unless meaning the condition C3/C5/C8) |
| snapshot s | batch t, time t, update t |
| trial | pilot (for the October experiment) |
| incremental HNSW / rebuilt HNSW | live index, fresh graph |
| released poison | original poison, prefixed poison |
| targeted false answer rate | ASR (except when reporting other papers' ASR) |
| FAISS (software name as in the proposal) or Faiss (as in Douze et al.'s title) | mixing both: choose one, keep the paper title as published |
