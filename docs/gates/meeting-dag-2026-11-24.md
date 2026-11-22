# Thesis status and design decisions for review (meeting with Dr. Dag, by 24 Nov 2026)

Aslanbay Myrkalykov · "Poison Persistence in Continuously Updated RAG" · prepared 22 Nov 2026 · full protocol:
`docs/protocol.md` (v3, to be frozen after this meeting)

## Where the project stands

- The October trial is reproduced bit for bit in a clean, version-pinned repository.
- The experimental protocol is written and passed an independent review; the 50 held-out targets and their
  paraphrases are selected and checked.
- A pilot on 5 development targets ran end to end (all correctness checks passed, independently reviewed). The code
  for the main retrieval runs is ready; they take about 5.4 h on the laptop and start once the protocol is frozen.

## Problems identified since the proposal, and how the design now handles them

| # | Problem | Solution adopted | Evidence |
|---|---|---|---|
| 1 | **The research gap is narrower than the proposal states.** Static corpus-size sweeps exist; Chen et al. (preprint, 2026) compare incremental with rebuilt HNSW (Poison First / Clean First / Incremental, measured once at the final size); Black-Hole v3 (preprint, Oct 2026) adds clean data after untargeted poison; Mahalanobis (Xian et al., ICML 2025) and co-arrival filters (Pathak & Sharma, preprint) already exist. | Claim only the narrowed, dated gap: (a) one fixed *targeted* poison set followed through clean ingestion into *one* index, retrieval and answers at *every* step, exact vs incremental vs rebuilt HNSW on the same stream; (b) global Mahalanobis vs co-arrival filter compared head to head on that stream, with clean costs; (c) an explanation of why a global reference misses this poison. No "first" claims beyond this; the search is repeated in late January. | Literature check of 35+ papers, 16 Nov and 22 Nov; no overlapping work found after 16 Nov |
| 2 | **RQ1 and RQ2 will probably show no change** (poison starts with the target question; trial: 5/5 poison kept throughout). | Make a null result informative and pre-registered: primary RQ1 outcome on a **paraphrased** question; poison budgets 1/2/3/5; a **topic-focused clean stream**; continuous outcomes (score margin, rank), not only hit rate; an equivalence margin of ±0.10 so "no change" is a stated result, not missing evidence. | Pilot: on the random stream even paraphrases kept 5/5 poison; on the topic stream one target was buried (3/5, negative margin), so the design *can* detect burial |
| 3 | **The HNSW effect rests on one question** (test21 in the trial and the pilot). | Report per-target results; treat HNSW misses as *search discrepancies*, not burial; a noise floor from 5 fresh rebuilds per order; graph diagnostics. Found and fixed: FAISS assigns HNSW levels by insertion position, so the trial's seeds never varied the poison's graph levels; each order now seeds the level generator. | Pilot: poison has fewer graph in-links (12–16 vs ~25 for clean passages); test21 lost all 5 poison even at efSearch 128 |
| 4 | **Trial: global Mahalanobis flagged 0/50 poison, while Xian et al. report > 95%.** | Not like-for-like (their reference is tied to the protected queries, threshold in-sample, no false-positive rate; with Contriever the plain vector norm did as well). Add a query-anchored variant (secondary; it assumes the defender knows the protected questions), an L2-norm and a length baseline, and a poison copy with the question prefix removed. | Poison is about half as long as clean text (median 49 vs 94 tokens), and Contriever's norm grows with length |
| 5 | **The cohort filter is favoured by an all-poison injection batch and may reject legitimate related uploads.** | Controls: poison mixed into a clean batch; constant batch size across budgets; budget 1; same-topic and duplicate-rich clean batches; two threshold conventions (random clean, same-topic clean). "Useful protection" is defined in advance: exposure reduction ≥ 0.10, realised clean rejection ≤ 2%, no answer-accuracy loss beyond the margin, and the effect holds in the mixed batch. | Pathak & Sharma calibrate on same-topic uploads; our design reports both |
| 6 | **The trial's thresholds were calibrated on the same data they were tested on.** | A separate 5,000-passage clean calibration set; fixed quantile rule; the realised false-positive rate in the stream is reported as a result. | — |
| 7 | **Some released attack records are flawed** (outdated or ill-posed questions, e.g. "oldest man elected president" = Reagan). | Written rejection rules; 6 of 50 targets replaced strictly in a fixed reserve order; accepted answer variants fixed before generation; whole-word answer matching. | `manifest/target_check.csv` |
| 8 | **Clean recall@5 is uninformative when topical passages flood the top 5.** | Add the rank of the gold passage as a secondary measure. | Pilot topic stream: recall@5 = 0 for all questions |
| 9 | **Compute on a 4 GB laptop GPU.** | Exact search made incremental (bit-identical to a full scan): main retrieval runs ≈ 5.4 h; answer generation (Qwen2.5-7B) on free Google Colab. | Dry run with 160 stand-in questions |
| 10 | **Scope creep from the journal goal.** | Second dataset/retriever moved to the paper phase (Feb–Apr 2027); adaptive attacker decided on 12 Jan; filter reference statistics frozen (re-estimated only as a sensitivity check); retrieval-time monitor = future work. | Plan of 16 Nov |

## What I would like you to confirm

1. The framing: the gap is narrower but holds (row 1); RQ1/RQ2 are likely null and the design makes that informative
   (row 2); the contribution lies in RQ3 (rows 4–5).
2. The query-anchored filter's assumption that the defender knows the protected questions (it departs from the
   proposal's "filters do not inspect evaluation queries"; it is reported as a secondary analysis).
3. Moving the second dataset/retriever to the paper phase.
4. What you would like to see in the 8 December progress e-mail.

## Next steps after the meeting

24 Nov: protocol frozen → main retrieval runs (RQ1–RQ2) → 8 Dec: RQ1–RQ2 results, literature review and methodology
drafts → December: filters and answers (RQ3) → 12 Jan: experiments frozen.
