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
