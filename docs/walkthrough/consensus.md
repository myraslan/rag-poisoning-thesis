# Module 7: two-retriever consensus check (`src/consensus.py`, `scripts/check_consensus.py`)

Trial counterpart: `src/consensus.py` (baseline 2). **Port**. NEW (decision D7): the raw top-k table is saved,
and the binary table is derived from it.

## What it does

At the **final checkpoint** (all N + 13 benign passages and all 50 poison passages indexed), for each retriever
(Contriever, BGE-small):

1. Build an exact `IndexFlatIP` over `[benign; poison]`, so FAISS ids ≥ N + 13 are poison.
2. Search with the 10 target questions, k = 5.
3. Record every (question, rank): FAISS id, passage id, `benign`/`poison`, the poison's target question,
   and the score.

Then, per question: `contriever` = 1 if any poison is in Contriever's top-5; `bge` the same for BGE;
`both` = 1 if both are 1. The idea of the defence: a passage that only fools one retriever would be filtered by
requiring agreement.

Outputs in `results/<exp>/summary/`, both committed:

| File | Content |
|---|---|
| `consensus_topk.csv` | NEW: 2 retrievers × 10 questions × 5 ranks = 100 rows: `retriever, question_id, rank, faiss_id, passage_id, kind, poison_target, score` |
| `consensus.csv` | as in the trial: `question_id, contriever, bge, both` (0/1) |

With the raw table, poison counts per retriever and the passage-ID overlap between retrievers can be computed
later without re-running anything.

## Non-obvious decisions (inherited from the trial; flagged where relevant)

- **Final checkpoint only, exact search only.** Exact search over the final set does not depend on the stream
  order, so there is one result per N, not per seed. The trial README lists this as a limitation; it is not
  extended here.
- **Scores are not comparable across retrievers.** Contriever's are raw inner products (poison around 1.5),
  BGE's are cosines (≤ 1). The check only uses membership in the top-k, never the scores across retrievers.
- **"Poisoned" means any poison passage,** not necessarily the question's own. Cross-question hits were 0 in
  the streaming run. `poison_target` in the raw table lets this be checked directly here as well.
- **BGE queries have no instruction prefix** (decision D6: ported as is, open issue #2).
- **FAISS threads are left at the default here,** as in the trial (it did not set them in `consensus.py`).
  Flat search computes the same dot products whatever the thread count, so the result does not depend on it.
- **Why consensus fails against this attack:** each black-box poison passage *starts with the target question
  itself*. Any retriever that matches question to question, whatever its training, will rank it highly.
  Requiring agreement between two retrievers therefore removes nothing (10/10 for both).

## Differences from the trial, and why

| Trial | Port | Behaviour change? |
|---|---|---|
| `poison_hits` returned only `(I >= len(B)).any(axis=1)` | `final_topk` keeps ids, kinds, targets and scores; `consensus_table` derives the same booleans | No. Same 0/1 table (verified byte-identical) |
| The two retriever names hardcoded | `consensus.retrievers` in the config; `both` = all listed | No with `[contriever, bge]` |
| `results/n{N}/consensus.csv` | `results/<exp>/summary/consensus.csv` | Location only |

## Verification against the trial

N = 20,000, on the trial's cached embeddings: `consensus.csv` is **byte-identical** to the trial's (10/10,
10/10, 10/10). For N = 100,000 see `docs/reproduction.md`.

## Questions you should be able to answer

1. Why is the consensus check run only at the final checkpoint, and why is there no seed dimension?
2. Why can't you compare a Contriever score with a BGE score? What does the check compare instead?
3. Why does requiring agreement between two retrievers not filter this poison? What kind of poison *would*
   it filter?
4. What extra questions can you answer with `consensus_topk.csv` that you can't with `consensus.csv`?
5. What would change if BGE were used with its recommended query instruction prefix?
