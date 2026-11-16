# Module 3: indexing and streaming (`src/indexing.py`, `src/streaming.py`, `scripts/stream.py`)

Trial counterpart: `src/stream.py`: `make_index`, the thread setting, and the main loop. **Port**, behaviour
unchanged. NEW: an insertion-order log for every run, and `stream.run.json`.

## What it does

`python -m scripts.stream configs/trial_n100000.yaml`:

- For every **stream-order seed** (0, 1, 2), the benign rows are shuffled with
  `np.random.default_rng(seed).permutation` and split into **100 nearly equal batches** (`np.array_split`:
  with 100,013 rows, the first 13 batches have 1,001 rows and the others 1,000).
- For every **injection time** (early = batch 10, late = batch 90), two fresh indexes are built:
  - `exact`: `IndexFlatIP`, brute force;
  - `hnsw`: `IndexHNSWFlat`, M = 16, efConstruction = 200, efSearch = 32, inner product.
- **Batch by batch, both indexes get the same vectors in the same order** (`index.add`, never rebuilt). After
  each add, each index is searched with the 10 target questions (k = 5), and one row per question is recorded
  (see `metrics.md`).
- The order is: seed (outer) → injection → batch → index type (hnsw, then exact) → question. This is exactly the
  trial's order, and it is what makes `results.csv` byte-identical.

Outputs in `results/<experiment>/`:

| File | Content |
|---|---|
| `results.csv` | 12,000 rows = 3 seeds × 2 injections × 100 batches × 2 index types × 10 questions |
| `insertion/seed{S}_{injection}.csv.gz` | NEW: `faiss_id, batch, passage_id, kind` in insertion order (same for both index types) |
| `stream.run.json` | NEW: config section, FAISS and numpy versions, per-run runtime, cross-question hits |

## Non-obvious decisions (inherited from the trial)

- **The seed only changes the stream order.** The benign set (sample seed 0), the poison, the queries and
  the HNSW parameters are the same for every seed. So the 3 seeds measure sensitivity to arrival order, not
  sampling variance.
- **The HNSW graph is never rebuilt.** That is the point of the experiment: a continuously updated store.
  Every passage is linked into the graph when it arrives, using only the passages that are already there.
  Early passages, including early poison, are linked based on a small graph, and later passages never cause
  them to be relinked.
- **One FAISS thread** (`faiss_threads: 1`). With several threads, HNSW insertion runs in parallel, and the links
  of each new node depend on thread timing. With one thread, the same inserts always give the same graph.
  FAISS's HNSW level generator has a fixed internal seed, so the levels are deterministic too.
- **The exact index is the reference.** For a given set of indexed vectors, exact search gives the true top-5
  by inner product. Any difference between the HNSW and exact rows is therefore an HNSW search miss.
- **Inner product on unnormalised Contriever vectors.** This is PoisonedRAG's score. HNSW with inner product is
  not a true metric space (a vector is not necessarily its own nearest neighbour), which is one reason HNSW
  can miss.
- **Searching after every batch costs little** (10 queries) and gives the full curve over time instead of a
  single final number.
- **No HNSW check of benign recall.** The trial measures only whether poison is in the top-5. This was noted
  as a limitation in the trial README; it is not added here (final protocol).

## Differences from the trial, and why

| Trial | Port | Behaviour change? |
|---|---|---|
| `make_index`, loop and thread setting in one script | `src/indexing.py`, `src/streaming.py`, `scripts/stream.py` | No. Same statements in the same order |
| Injection batches, seeds, k, HNSW parameters as literals or argparse defaults | `stream:` section of the config | No |
| `start = indexes["exact"].ntotal + len(ids)` | `indexes[index_types[-1]].ntotal` (= exact) + `len(ids)` | No. All indexes have the same `ntotal` there |
| Stream order computed separately in `stream.py` and again in `outlier.py` | One function `stream_batches`, used by both | No (same code). Guarantees both see the same stream |
| No record of which passage got which FAISS id | `insertion/seed{S}_{injection}.csv.gz` | New log only (requirement: log insertion order and seeds) |
| `make_index` returned HNSW for any kind other than `exact` | Raises on an unknown kind | No for valid configs |
| Embedding ids not checked | `assert` that the embedding ids match the selection | No. Fails loudly if files don't belong together |
| — | NEW (16 Nov): optional `detail` / `make_detail` hook for `metrics.DetailLog` (`stream.detail_log`); extra read-only searches per batch | No. results.csv and insertion logs unchanged; adds runtime: 918 s vs 801 s at 100k, 173 s vs 122 s at 20k (`walkthrough/metrics.md`) |

## Verification against the trial

On copies of the trial's cached embeddings (Step 4a setup, `configs/repro4a_trial_n20000.yaml`):
`results.csv` (12,000 rows) and `rsr_over_time.png` are **byte-identical** to the trial's
`results/n20000/` files. The run took 140 s (trial: 127 s). Cross-question poison hits: 0, as in the trial.
For N = 100,000 see `docs/reproduction.md`.

## Questions you should be able to answer

1. Why does each run build the HNSW and the exact index side by side from the same inserts? What exactly
   does a row where they disagree tell you?
2. Why is the HNSW graph deterministic with one thread but not with several? Which other source of
   randomness does HNSW have, and why is it not a problem?
3. What does the stream-order seed change, and what does it not change? What do the three seeds measure?
4. How does `np.array_split` distribute 100,013 rows over 100 batches? Why does `n_indexed` differ slightly
   between batches?
5. Why can a passage that was inserted early become harder for HNSW to find later, even though nothing about
   the passage changes?
