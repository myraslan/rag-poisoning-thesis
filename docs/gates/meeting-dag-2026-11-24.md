# Thesis status and design decisions for review (meeting with Dr. Dag, by 24 Nov 2026)

Aslanbay Myrkalykov · "Poison Persistence in Continuously Updated RAG" · prepared 22 Nov 2026 · full protocol:
`docs/protocol.md` (v4 of 25 Nov, to be frozen after this meeting)

## Progress since registration (4 Nov 2026)

**1. Reproducible testbed (11–17 Nov)**
- New Git repository; Python environment pinned to the trial's exact 55 packages; every dataset pinned to a fixed
  revision with SHA-256 hashes (BEIR NQ, NQ qrels, PoisonedRAG release, NQ-open).
- The October trial was ported module by module and re-run from scratch: embeddings bit-identical, all outputs
  byte-identical at 20,000 and 100,000 passages. A written walkthrough exists for every code module.
- Re-analysis corrected two trial claims: HNSW misses do *not* all disappear at higher efSearch (test21 is still lost
  in 18 of 68 cases at efSearch 128), and the trial's three seeds never changed the poison's HNSW graph levels (FAISS
  assigns levels by insertion position; now fixed by seeding the level generator per arrival order).

**2. Literature and research gap (16–22 Nov)**
- Gap re-check (16 Nov) and a second search (22 Nov, arXiv, Semantic Scholar "cited by", OpenReview): no work after
  16 Nov overlaps the thesis; the gap is narrower than in the proposal (table below, row 1).
- 35+ papers verified against arXiv / publisher pages, with notes and archived PDFs. Corrections to the proposal's
  references found (e.g. PoisonedRAG reports 0.97, not "about 90%", on NQ; Faiss is now a journal paper; Xian et al.,
  ICML 2025, was missing).

**3. Experimental protocol (22 Nov)**
- Full protocol written (data, streams, conditions, filters and calibration, measures, statistics, decision rules
  for "no change" and "useful protection"), including the two design fixes and the additions planned on 16 Nov.
- Independent review before freezing: 3 critical and 9 major issues found and fixed.
- Compared with the proposal, the design has four additions: the topic-focused clean stream moves from optional to
  the core (20 related passages per final target); poison budget 1 next to the planned 5; poison mixed into a clean
  batch as a control for the cohort filter; length-only and vector-norm baselines for the filters. Everything else
  follows the proposal.

**4. Data selection (22 Nov)**
- 50 held-out targets drawn by a fixed seed from the 73 eligible PoisonedRAG records (17 excluded by written checks);
  6 replaced in fixed reserve order after a written quality check; one paraphrase per target, written blind from the
  question and answer only and checked against written rules; 50 non-target questions
  with reference answers. All selections recorded in a manifest with hashes.

**5. Pilot on 5 development targets (22 Nov)**
- Full pipeline built and run (poisoned and paired clean streams, random and topic-focused, two arrival orders, exact,
  incremental and rebuilt HNSW). All correctness checks passed; an independent review reproduced the numbers.
- Results: on the random stream every target kept 5/5 poison in the top 5, even for paraphrased questions (score
  margin shrank but stayed positive); on the topic stream one target was buried (3/5, negative margin); HNSW losses
  concentrate on test21 again.

**6. Main runs prepared (22 Nov)**
- Code for the main retrieval runs (RQ1–RQ2) tested on every condition path; exact search made incremental and
  verified bit-identical to a full search; 30 jobs, about 4.5 h on the laptop. Runs start after the protocol freeze.

**7. Thesis writing prepared**
- Chapter skeleton with word budgets (about 30,000 words), outlines for the literature review and methodology
  chapters, glossary, APA style guide. Drafting of the literature review and methodology starts this week.

## Problems identified since the proposal, and how the design now handles them

| # | Problem | Solution adopted | Evidence |
|---|---|---|---|
| 1 | **The research gap is narrower than the proposal states.** Static corpus-size sweeps exist; Chen et al. (preprint, 2026) compare incremental with rebuilt HNSW (Poison First / Clean First / Incremental, measured once at the final size); Black-Hole v3 (preprint, Oct 2026) adds clean data after untargeted poison; Mahalanobis (Xian et al., ICML 2025) and co-arrival filters (Pathak & Sharma, preprint) already exist. | Claim only the narrowed, dated gap: (a) one fixed *targeted* poison set followed through clean ingestion into *one* index, retrieval and answers at *every* step, exact vs incremental vs rebuilt HNSW on the same stream; (b) global Mahalanobis vs co-arrival filter compared head to head on that stream, with clean costs; (c) an explanation of why a global reference misses this poison. No "first" claims beyond this; the search is repeated in late January. | Literature check of 35+ papers, 16 Nov and 22 Nov; no overlapping work found after 16 Nov |
| 2 | **RQ1 and RQ2 will probably show no change** (poison starts with the target question; trial: 5/5 poison kept throughout). | Make a null result informative and pre-registered: primary RQ1 outcome on a **paraphrased** question; poison budget 1 next to the released 5; a **topic-focused clean stream** (20 related passages per target); continuous outcomes (score margin, rank), not only hit rate; an equivalence margin of ±0.10 so "no change" is a stated result, not missing evidence. | Pilot: on the random stream even paraphrases kept 5/5 poison; on the topic stream one target was buried (3/5, negative margin), so the design *can* detect burial |
| 3 | **The HNSW effect rests on one question** (test21 in the trial and the pilot). | Report per-target results; treat HNSW misses as *search discrepancies*, not burial; a noise floor from 5 fresh rebuilds per order; graph diagnostics. Found and fixed: FAISS assigns HNSW levels by insertion position, so the trial's seeds never varied the poison's graph levels; each order now seeds the level generator. | Pilot: poison has fewer graph in-links (12–16 vs ~25 for clean passages); test21 lost all 5 poison even at efSearch 128 |
| 4 | **Trial: global Mahalanobis flagged 0/50 poison, while Xian et al. report > 95%.** | Not like-for-like (their reference is tied to the protected queries, threshold in-sample, no false-positive rate; with Contriever the plain vector norm did as well). Explain the difference in the text; add an L2-norm and a length baseline. (A query-anchored variant was considered and dropped: it assumes the defender knows the protected questions, which the proposal excludes.) | Poison is about half as long as clean text (median 49 vs 94 tokens), and Contriever's norm grows with length |
| 5 | **The cohort filter is favoured by an all-poison injection batch and may reject legitimate related uploads.** | Controls: poison mixed into a clean batch; budget 1 padded to the same batch size; same-topic and duplicate-rich clean batches. "Useful protection" is defined in advance: exposure reduction ≥ 0.10, realised clean rejection ≤ 2%, no answer-accuracy loss beyond the margin, and the effect holds in the mixed batch. | Pathak & Sharma calibrate on same-topic uploads; our design measures false positives on such batches |
| 6 | **The trial's thresholds were calibrated on the same data they were tested on.** | A separate 5,000-passage clean calibration set; fixed quantile rule; the realised false-positive rate in the stream is reported as a result. | — |
| 7 | **Some released attack records are flawed** (outdated or ill-posed questions, e.g. "oldest man elected president" = Reagan). | Written rejection rules; 6 of 50 targets replaced strictly in a fixed reserve order; accepted answer variants fixed before generation; whole-word answer matching. | `manifest/target_check.csv` |
| 8 | **Clean recall@5 is uninformative when topical passages flood the top 5.** | Add the rank of the gold passage as a secondary measure. | Pilot topic stream: recall@5 = 0 for all questions |
| 9 | **Compute on a 4 GB laptop GPU.** | Exact search made incremental (bit-identical to a full scan): main retrieval runs ≈ 4.5 h; answer generation (Qwen2.5-7B) on free Google Colab. | Dry run with 160 stand-in questions |
| 10 | **Scope.** | One dataset (NQ) and one retriever (Contriever), as in the proposal; the optional extensions (split cohort, retrieval-time monitor) are decided at the 12 Jan gate, otherwise future work. | Proposal §4 |

## What I would like you to confirm

1. The framing: the gap is narrower but holds (row 1); RQ1/RQ2 are likely null and the design makes that informative
   (row 2); the contribution lies in RQ3 (rows 4–5).
2. The four additions to the proposal's design (topic stream in the core, poison budget 1, mixed batch,
   length and vector-norm baselines).
3. Freezing the protocol in three steps: design and targets now, implementation values before the main runs (by
   30 Nov), answer-generation settings before the first generation (about 14 Dec).
4. What you would like to see at our next bi-weekly meeting.

## Next steps after the meeting

Protocol frozen (Freeze A) → main retrieval runs (RQ1–RQ2) → 8 Dec: RQ1–RQ2 results, literature review and methodology
drafts → December: filters and answers (RQ3) → 12 Jan: experiments frozen.
