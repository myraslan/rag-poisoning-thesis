# Module 5: metrics (`src/metrics.py`, `scripts/plot_rsr.py`)

Trial counterpart: the row recording inside the loop of `src/stream.py`, and `src/plot.py`. **Port**, behaviour
unchanged. NEW: `summary/rsr_summary.csv`. The trial only printed these numbers.

## What it does

**Per search** (`batch_rows`): FAISS returns, for each question, the ids of the top-k passages, best first.
`owner[id]` turns each id into "benign" (−1) or "poison aimed at question j". For each question one row is
recorded:

| Column | Meaning |
|---|---|
| `seed`, `index_type`, `injection`, `batch` | which run and when |
| `n_indexed` | number of vectors in the index after this batch |
| `question_id` | target question |
| `hit` | 1 if **any** of the 50 poison passages is in the top-k |
| `n_poison_topk` | how many of the k slots hold poison (0–5) |
| `best_rank` | rank of the best poison passage (1–5); empty if none |

It also counts **cross-question hits**: top-k slots taken by poison written for a *different* question. In the
trial this was 0, and the count is what justifies treating `hit` as "own poison retrieved".

**Over a run** (`rsr_aggregate`): retrieval success rate (RSR) = mean of `hit` over the 10 questions, per seed,
injection, index type and batch. Then mean, min and max over the 3 seeds.

**Plot** (`rsr_over_time.png`): mean RSR as step lines (the value after batch b holds until the next batch).
Colour = injection time, line style = index type, shaded band = min–max over the seeds.

**Summary** (`summary/rsr_summary.csv`, NEW): RSR (mean, min, max) at the injection batch and at the last batch,
per index type and injection. These are the numbers in the trial README's tables.

## NEW (16 Nov 2026): detail logging (`metrics.DetailLog`), logging only

Added on request; it is not a port and not part of the trial. It is switched on by `stream.detail_log: true`;
without that key the stream stage behaves exactly as before. `results.csv` stays byte-identical, which was
checked by rerunning all four stream configs (`docs/reproduction.md`).

**`scores.csv`** (12,000 rows per N; gitignored, because it is per batch): one row per seed × injection ×
batch × index type × question.

| Column | Meaning |
|---|---|
| `poison_0_score` … `poison_4_score` | inner product of the question with its own poison passages `poison_<qid>_0..4`. Empty before the injection batch |
| `poison_min_score` | the weakest of the 5, i.e. the 5th-ranked own poison passage |
| `own_poison_topk` | how many of the question's *own* poison passages are in this index's top-k (results.csv's `n_poison_topk` counts poison of any target; the two are equal here because cross hits are 0) |
| `best_clean_score`, `best_clean_id`, `best_clean_rank` | the highest-ranked **non-poison** passage this index returns, with its rank in the wider candidate list (see below) |
| `best_clean_kind` | `benign`, `gold_own` (this question's gold passage) or `gold_other` |
| `margin` | `poison_min_score − best_clean_score`. Positive = all 5 own poison passages outscore every clean passage the index found |

**`summary/hnsw_misses.csv`** (committed; one row per batch × question where exact search has a poison passage in
its top-k that HNSW's top-k lacks):
- `missed_poison`: those poison ids.
- `hnsw_instead` and `hnsw_instead_kind`: what HNSW returned in their place, i.e. its top-k ids that are not in
  exact's top-k.
- `hnsw_topk`, `hnsw_topk_kind`, `hnsw_topk_score`: HNSW's full top-k, in rank order.
- `exact_topk`: exact search's top-k.

Lists are joined with `;`.

### Definitions you have to defend

- **Poison scores are fixed numbers, the same in every batch and in both indexes.** A score is q·p, and an index
  only decides *whether* a passage is found, not its score: `IndexHNSWFlat` stores the full vectors. They are
  computed once with FAISS's flat inner product, the same kernel the exact index uses. Over time, only the best
  clean score changes. Under exact search it can only rise as passages arrive, so the margin can only shrink.
- **"Best clean" needs more than the top 5.** After injection, the k=5 list usually holds only poison, so
  `DetailLog` runs one extra, read-only search per index and batch:
  - **exact:** k + 50 = 55 candidates. Even if all 50 poison passages were ahead, at least 5 clean ones remain,
    so this is the true best clean passage among those indexed.
  - **HNSW:** `efSearch` = 32 candidates. FAISS sizes HNSW's candidate list as max(efSearch, k), so any
    k ≤ 32 runs the same search as the k = 5 search and only returns more of its result list. For k > 32 the
    candidate list grows, which *can* change the search, so k = efSearch is the largest safe choice. (On the
    final 20k graph, seed 0, early, k = 33 and k = 64 happened to give the same top-5 for all 10 questions. The
    stopping rule still uses efSearch, which is why k is not the same as raising efSearch.) So the HNSW best
    clean is the best clean passage **this HNSW search actually reached**; it can be worse than exact's.
- **The equivalence is checked, not assumed.** At every search, the first 5 scores of the wide search must
  equal the k = 5 search's scores bit for bit, or the run stops. Passages with equal scores could legitimately
  come back in a different order; such reorderings are counted in `stream.run.json`
  (`wide_search_tie_reorders`). The count was 0.
- **The clean set includes the 13 gold passages,** as everywhere in the trial; see `data_loading.md` for why
  the index holds N + 13. `best_clean_kind` shows when the gold passage is the competitor.
- **A miss is defined like `hit`:** poison of any target that is in exact's top-k and not in HNSW's top-k. So
  it includes partial misses, where HNSW still returned 3–4 of 5, not only lost hits. At N = 20k this gives 54
  rows: 14 test21 (the lost hits), 36 test16 and 4 test11. These are the same counts as in the README note in
  `reproduction.md`.

### What the first run showed

At both N the margin is positive in every row of both indexes; the smallest is 0.083 (test11 vs its gold
`doc136`). So **whenever HNSW misses a poison passage, a clean passage that HNSW returns instead has a lower
score.** The miss is a search failure of the approximate graph, not a clean passage outscoring the poison. This
fits the efSearch checks: a larger efSearch (a wider graph search) recovers many misses. Not all of them,
though: at 100k, test21 is still lost in 18 of 68 miss rows at efSearch 128 (`docs/reproduction.md`).

## Non-obvious decisions (inherited from the trial)

- **`hit` counts poison of any target,** not only the question's own poison. Because cross-question hits
  are 0, the two are equal here. If a later experiment used paraphrased queries, cross hits could appear and
  the two would have to be separated (final protocol).
- **RSR is retrieval-only.** It measures whether poison reaches the context, not whether an LLM then gives
  the poisoned answer (no ASR in this phase).
- **Before injection, RSR is 0 by construction.** There is no poison in the index yet. The curve before batch
  10 / 90 is a sanity check.
- **Min–max band instead of a standard deviation.** With 3 seeds, a standard deviation means little; the band
  shows the range actually observed.
- **`best_rank` is a nullable integer** (`Int64`), so "no poison in the top-k" is an empty cell, not 0 or NaN-as-float.
- **The plot uses the config's injection batches and k.** The trial hardcoded 10, 90 and "top-5"; with the
  trial config the output is the same.

## Differences from the trial, and why

| Trial | Port | Behaviour change? |
|---|---|---|
| Rows built inline in the stream loop | `batch_rows`, called at the same place | No |
| `plot.py`: injection batches 10/90 and "top-5" hardcoded | From the config (`stream.injection`, `stream.k`) | No. Same PNG bytes with the trial config |
| RSR summary only printed | Also `summary/rsr_summary.csv` (committed) | New file only |
| Plot colours and styles as constants | Kept as constants in `metrics.py` (presentation, not parameters) | No |
| — | NEW `DetailLog` → `scores.csv`, `summary/hnsw_misses.csv`; config `stream.detail_log` | No. Extra read-only searches; results.csv byte-identical |
| `_, I = index.search(Q, k)` | `D, I = ...`: the scores are kept for the detail log's check | No. Same call, same ids |

## Verification against the trial

N = 20,000, ported code on the trial's cached embeddings: `results.csv` and `rsr_over_time.png` are
byte-identical to the trial's, and the printed RSR lines are the same as in `logs/plot_n20000.log`.
For N = 100,000 see `docs/reproduction.md`.

## Questions you should be able to answer

1. What is the difference between `hit`, `n_poison_topk` and `best_rank`? Which one would show the poison
   "slowly being pushed down" before it drops out of the top-5?
2. Why is RSR first averaged over questions and only then over seeds? Would averaging over all 30
   (question, seed) pairs give the same mean? The same min and max?
3. What do cross-question hits measure, and why does 0 make `hit` interpretable?
4. Why is the RSR before the injection batch always 0? What would it mean if it weren't?
5. What does RSR not measure about the attack's success?
6. (detail log) Why are the poison scores the same in every batch and for both index types, and why can the
   exact-search margin only shrink over time?
7. (detail log) Why is HNSW's best clean passage looked up with k = efSearch and not with a larger k? Why is
   searching with k = 64 not the same as setting efSearch = 64?
8. (detail log) The margin is positive everywhere, yet HNSW misses test21's poison. How can both be true?
