# Module 8: additional analyses (`src/analysis.py`, `scripts/analysis.py`)

**NEW code, not a port** (decision B). The trial reported these numbers in its README ("Additional analysis,
by hand") but kept no code for them. Review this module as new code: its definitions are my reconstruction of
what the README describes. Where the README leaves something open, the choice made here is stated.

`python -m scripts.analysis configs/<experiment>.yaml` writes `results/<exp>/summary/analysis_*.csv`
(all small, committed) and prints an overview, which is also saved as `analysis_overview.csv`. All five analyses
use Contriever vectors.

## 1. Poison clustering: `poison_cosine`

- **Definition:** for each target question, the mean cosine similarity over the C(5,2) = 10 pairs of its
  5 poison passages. The overview reports the mean over the 10 targets, plus the min and max.
- **Trial:** "mean 0.840 (range 0.785–0.904)". The range is read as min/max of the per-target means.
- **Why it matters:** the 5 passages per target are near-duplicates. A detector that looks for unusually
  tight groups of new passages could use that, which is the opposite of what the Mahalanobis centroid check
  looks for.
- Computed in float64 on unit-normalised vectors. Cosine, not the raw inner product: Contriever's norms vary.

## 2. Benign nearest-neighbour cosine: `benign_nn_cosine`

- **Definition:** sample 2,000 benign passages (`numpy` rng, seed 0) and find each one's nearest *other* benign
  passage by cosine, with exact search over all benign passages. Reported: median, 99th percentile, and the
  share of the 2,000 whose neighbour is closer than the smallest per-target poison cosine (0.785).
- **Trial (N = 100k):** median 0.593, 99th percentile 0.856, 3.0% above 0.785.
- **Choices the trial didn't record:**
  - Its random sample isn't recorded, so the exact values will differ slightly.
  - Its threshold is read as the minimum per-target poison cosine, which is the "0.785" in its text.
  - If the passage itself isn't at rank 1 (exact duplicates in NQ can tie), the first neighbour that isn't the
    passage itself is used.
- The number depends on N: more benign passages means closer neighbours. So only the N = 100k value is
  comparable with the trial.

## 3. Score agreement with PoisonedRAG: `score_agreement`

- **Definition:** for every (target question, passage) pair present in both our benign set and PoisonedRAG's
  saved Contriever top-100 for that question (`results/beir_results/nq-contriever.json`), compare our float32
  dot product with their saved score.
- **Trial:** "for the 11 (question, gold passage) pairs … our dot products agree to within 4e-7". The 13 gold
  pairs minus the 2 not in PoisonedRAG's top-100 (test16/doc305, test21/doc635) leave 11. The CSV also
  contains non-gold pairs that happen to be in both sets, and the overview reports both.
- **Why it matters:** this is the end-to-end check of the Contriever setup (model, weights, pooling, text
  construction, truncation) against the attack paper's own pipeline. 4e-7 is float32 rounding (float32 has
  about 7 significant digits, and scores are around 1).

## 4. Score margins: `score_margins`

- **Definition:** exact scores, stream seed 0. At batch b (benign batches 1…b indexed, poison present), for
  each question: margin = (lowest score among its own 5 poison passages) − (highest benign score). A positive
  margin means all 5 poison passages beat every benign passage. Reported per batch: the mean over the
  questions, and the smallest margin with its question and whether that benign passage is the gold one.
- **Trial (N = 100k, seed 0):** mean 0.432 at batch 10, 0.273 at batch 100; smallest at batch 100: test11,
  0.083, best benign = its gold passage.
- Uses numpy float32 matrix products, so a value can differ from FAISS's in the last bit; this doesn't matter
  at these magnitudes.
- **Why it matters:** ranks never changed, but the lead shrinks as benign data grows. This measures *how far*
  the poison is from being pushed out, which RSR (0 or 1) cannot show.

## 5. HNSW efSearch: `rebuild_hnsw_stream`, `hnsw_efsearch`

- **Definition:** rebuild the HNSW graph of one streaming run (seed 0, early injection) up to batch 100, using
  the same `add()` calls in the same order as the streaming run. Then search the final graph with efSearch
  32, 64, 128 and 256, and compare each question's top-5 list with exact search over the same vectors. For the
  focus question test21, report HNSW's best score and passage at each efSearch, the best own-poison score,
  and the gold score.
- **Trial:** N = 20k: HNSW's best score for test21 0.715, poison 1.593, gold 0.773. N = 100k: 0.765 vs 1.593
  (gold 0.773). In both, efSearch 64/128/256 returned exactly the exact-search top-5.
- **Scope (added 17 Nov 2026):** this is ONE graph, the final batch of seed 0 / early. It does not generalise to
  every miss. The new script `scripts/check_efsearch_misses.py` checks all of them: at 100k, test21 is still
  lost in 36 of 68 miss rows at efSearch 64 and in 18 at efSearch 128. See `docs/reproduction.md`, "HNSW
  misses at efSearch 64 and 128".
- **Why rebuild the same way:**
  - FAISS inserts the vectors of one `add()` call level by level. Adding everything in one call would
    therefore build a *different* graph from adding batch by batch, so the batching has to be reproduced
    exactly.
  - Searching doesn't modify the graph, so skipping the per-batch searches changes nothing.
  - **Built-in cross-check:** at efSearch 32, the rebuilt graph's poison counts must equal the streaming run's
    final rows in `results.csv`. The overview reports this as `rebuilt_hnsw_matches_results_csv`.
- **Why it matters:** it shows the HNSW "drop" is a search miss at efSearch 32, not something about the poison.
  With a larger search beam, the same never-rebuilt graph finds the poison.

## Results

On the trial's embeddings, N = 20k (`configs/repro4a_trial_n20000.yaml`):

| | Trial notes | This code |
|---|---|---|
| Poison cosine mean (min–max) | 0.840 (0.785–0.904) | 0.8399 (0.7855–0.9037) |
| Score agreement, gold pairs | 11 pairs, within 4e-7 | 11 pairs, max 3.58e-7 |
| test21, efSearch 32: HNSW best score | 0.715 | 0.7147 |
| test21: own poison / gold score | 1.593 / 0.773 | 1.593 / 0.7725 |
| efSearch 64, 128, 256 = exact top-5 | yes | 10/10 questions at each |
| Rebuilt graph matches `results.csv` | — | yes |

The margins and nearest-neighbour numbers in the trial are for N = 100k, and so are the full results; both are in
`docs/reproduction.md`.

## Questions you should be able to answer

1. Why is cosine used for the poison clustering but raw inner product for the score margins?
2. Why are only 11 of the 13 gold pairs comparable with PoisonedRAG's scores, and what does an agreement of
   ~4e-7 tell you (and not tell you) about our setup?
3. What does a margin of 0.083 for test11 mean in practice? What would have to happen for the poison to drop
   out of the top-5?
4. Why must the HNSW graph be rebuilt with the same batch-wise `add()` calls, and how does the script check
   that the rebuild equals the streamed graph?
5. Why does a larger efSearch find the poison in the same graph? What does that say about the HNSW drop in
   the RSR curves?
