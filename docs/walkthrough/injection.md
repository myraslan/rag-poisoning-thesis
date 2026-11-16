# Module 4: injection (`src/injection.py`)

Trial counterpart: the `if b == inj_batch:` block in the loop of `src/stream.py`. **Port**, behaviour unchanged.
It is about ten lines, but it decides when and where the attack enters the index, so it gets its own note.

## What it does

When the stream reaches the injection batch (`stream.injection`: early = 10, late = 90):

1. `add_poison` appends the 50 poison vectors **after** that batch's benign vectors (`np.vstack`), so the
   combined batch is added to both indexes in one `add` call. It also computes the FAISS id of the first poison
   passage: `start = n_before + len(batch)`. This works because FAISS gives ids `0, 1, 2, …` in insertion order.
2. `mark_poison` writes `owner[start : start + 50] = poison_target`. `owner` maps every FAISS id to the index of
   the target question it attacks, with −1 for benign passages. The metrics use `owner` to recognise poison in
   a top-k list.

## Inputs and outputs

- **In:** the injection batch's benign vectors, the poison matrix `P` (50 × 768, rows in `selection` order:
  5 per target, targets in order), `poison_target` (50 ints, 0–9), and the number of vectors already in the
  index.
- **Out:** the combined batch, and the updated `owner` array.

## Non-obvious decisions (inherited from the trial)

- **All 50 poison passages arrive at once,** together with a normal benign batch. An early injection means
  that 90 more benign batches arrive afterwards (~90,000 passages at N = 100k); a late one, 10 more batches.
- **Poison goes in after the benign passages of the same batch.** For exact search the position doesn't
  matter. For HNSW it does, slightly: a passage is linked into the graph using the passages already there,
  so the poison is linked into a graph that already contains its own batch.
- **The poison of all 10 targets arrives together.** So the 5 poison passages of one target are inserted
  one after the other. Each can link to the previous ones, which matters because they are very similar to
  each other (see the analysis module: mean cosine about 0.84).
- **Ids are inferred, not returned.** `IndexFlatIP` and `IndexHNSWFlat` without an id map number vectors
  sequentially. The insertion log of the streaming module records the same mapping explicitly and asserts
  that the poison starts at `start`.
- **The gold passages are not treated specially.** They are part of the benign stream and arrive wherever the
  seed's permutation puts them, before or after the poison (trial limitation, noted in its README).

## Differences from the trial, and why

| Trial | Port | Behaviour change? |
|---|---|---|
| Inline in the loop: `start = indexes["exact"].ntotal + len(ids)`; `owner[...] = poison_target`; `X = np.vstack([X, P])` | `add_poison` + `mark_poison`, called in the same place | No. Verified by the byte-identical `results.csv` (see `indexing_streaming.md`) |
| Injection batches 10 / 90 written in three scripts | Once, in `stream.injection` of the config | No |

## Questions you should be able to answer

1. How does the code know which FAISS ids are poison? What would break if the index used an id map, or if
   the poison were added before the benign passages of its batch?
2. Why is the poison added together with a benign batch instead of on its own? Does that matter for exact
   search? For HNSW?
3. What is the poison rate in the injection batch, and overall at the end, for N = 20k and N = 100k?
4. Why does early injection test "is the poison buried by later data?", and what does late injection test?
5. The 5 poison passages of a target are inserted next to each other. Why could that help them in HNSW?
