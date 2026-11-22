# Final-protocol pipeline (pilot version): how it works and why

New code, written 22 Nov 2026 for the pilot (gate 2). It is not a port: the trial modules (`src/streaming.py`,
`src/metrics.py`, `src/indexing.py`, ...) are untouched and still reproduce the trial bit for bit. Everything here
follows `docs/protocol.md`; where the protocol is silent the choice is in `docs/decisions.md` (entries of 22 Nov,
"pilot pipeline").

| Stage | Command | Module(s) | Output |
|---|---|---|---|
| 1. Layout + embeddings (+ topic pool) | `python -m scripts.build_layout configs/pilot.yaml` | `src/corpus_layout.py`, `src/topic_pool.py` | `data/processed/layout_seed99.parquet`, `topic_pool_dev.parquet`, new caches in `data/emb/` |
| 2. Streams, rebuilds, graph | `python -m scripts.run_condition configs/pilot.yaml` | `src/stream_final.py`, `src/rebuild.py`, `src/graph_diag.py` | `results/pilot/raw/{cond}_o{o}_*.parquet` + `.run.json` |
| 3. Summaries | `python -m scripts.summarise_pilot configs/pilot.yaml` | – | `results/pilot/measures.parquet`, `results/pilot/summary/*.csv` |
| Checks | `python -m scripts.check_pilot configs/pilot.yaml` | – | `results/pilot/summary/checks.csv` |
| Examples | `python -m scripts.pilot_examples configs/pilot.yaml` | – | `results/pilot/summary/examples.csv` (config `examples`) |

All parameters are in `configs/pilot.yaml`. Every stage writes a `run.json` (`src/runinfo.py`): date, git commit,
dirty flag and the list of dirty files, the full config and its SHA-256, seeds, SHA-256 of every input file, Python /
FAISS / numpy / pandas / pyarrow versions, runtimes.

## 1. Corpus layout (`src/corpus_layout.py`, protocol §2.6 steps 1–3)

- **G** = the 131 gold passages in `manifest/gold_core_checked.csv` (13 dev, 59 final, 59 non-target). They are all
  put into the trusted prefix, so that "clean support recall@5" is defined from the very first snapshot: the gold
  passage of every question is already in the index at s = 0.
- **Clean pool** = the trial's sample `benign_n100000_seed0` (100,013 passages: 100,000 random + 13 dev gold). It is
  reused because its Contriever vectors are cached. 17 passages of G are in the pool (the 13 dev gold and 4 final /
  non-target gold that the random sample happened to contain); they are removed from the pool, leaving 99,996.
- **Prefix and stream set:** the 99,996 (in pool file order) are permuted once with
  `default_rng(SeedSequence([20261124, 99]))`. Prefix = G + the first 9,869 → 10,000. Stream set = the next 90,000.
  The last 127 are dropped. This is done once; every order and condition uses the same two sets, only their order
  changes. Why: then the conditions differ only in what we vary (poison, order, stream type), never in which clean
  passages exist.
- **New embeddings:** the 114 gold passages that are not in the pool are read from the corpus parquet and embedded
  with exactly the trial's Contriever settings (title + " " + text, max 512 tokens, mean pooling, no normalisation,
  batch 16, length-sorted, deterministic flags, `pytorch_model.bin` at `2bd46a2`). The cache key is the trial's
  (model, revision, settings, SHA-256 of the texts), so a cached file is only reused if nothing changed.
- **Drift check:** the 17 G ∩ pool passages are embedded once more in a batch of their own and compared with their
  cached vectors: max abs difference 1.3e-7. Batch composition (which passages share a padded batch) changes the
  floats only at that level, so mixing new and cached vectors is harmless.

The **universe** (`load_universe`) is one matrix `V` with every vector a pilot stream can insert: 10,000 prefix,
90,000 stream, 25 dev poison and (if built) the dev topic pool, plus arrays saying what each row is (`kind`: clean /
gold / poison / topic; which pilot target a poison, gold or topic row belongs to). Streams are lists of rows of `V`.

**Questions** (`load_queries`): the 5 pilot dev questions in original wording (vectors from the trial's query cache,
ids checked against the selection file) and their 5 paraphrases (`manifest/paraphrases_dev.csv`, written from question
+ correct answer only, 3-gram rule checked by `build_layout`, embedded like the trial's queries).

**Poison**: the 25 released texts (question + "." + adv_text) of the 5 pilot targets, vectors from the trial's poison
cache; `build_layout` checks every text's SHA-256 against `manifest/poison.csv`.

## 1b. Topic pool (`src/topic_pool.py`, protocol §2.6 step 4, §4.2 option (b))

Built only from the 5 pilot dev targets' identity (gold titles, original question text), never from outcomes.
- **Same-article**: every corpus passage whose title equals the title of one of the target's gold passages
  (e.g. "The O.C. (season 4)"), in corpus order.
- **BM25 top-50** of the original question over the whole corpus (2,681,468 passages, title + " " + text), Okapi
  BM25 with k1 = 0.9, b = 0.4, SQuAD-normalised tokens, IDF from the full corpus. One streaming pass over the corpus
  parquet stores each passage's length and, for every query word, which passages contain it and how often
  (numpy arrays); scores are then a few vector operations. A fast tokeniser (`str.translate` + the SQuAD article
  regex) is used and is asserted to equal `manifest.norm()` on the first 2,000 passages.
- **Candidates** = same-article first, then BM25 by rank, de-duplicated, capped at 50; then G and the pool are
  removed (they are already in the corpus). Result: 237 passages (44–49 per target), embedded with the pinned
  settings.
- Why: the random stream almost never adds passages about the target's topic, so it cannot test burial. The topic
  stream puts the strongest same-topic competitors right after the injection.

## 2. Arrival plan (`stream_final.arrival_plan`, protocol §4.1–4.3, §11.1)

For order o: `SeedSequence([20261124, o]).spawn(6)` gives six independent generators: 0 prefix order, 1 injection-row
order, 2 stream permutation, 3 topic placement, 4 mixed-batch shuffle and 5 padding draw (4–5 unused in the pilot).
Because each purpose has its own generator, the poisoned run C1 and its paired clean run C3 get the *same* prefix
order and the *same* clean stream: C3 is exactly C1 without the 25 poison passages.

1. **Prefix**: the 10,000 prefix rows in generator-0 order, inserted with ONE `add()` call (the prefix is the
   corpus that already exists before the stream starts; a single call is the simplest model of an index built in
   bulk). C3 searches here: this is its s = 0.
2. **Pure injection batch** (C1): the 25 poison rows in generator-1 order, one `add()`; this is s = 0. The checks
   assert that their FAISS ids are exactly 10,000–10,024, right after the prefix.
3. **Clean batches** s = 1..90: the stream set in generator-2 order, cut into 90 consecutive blocks of 1,000, one
   `add()` each.
4. **Topic stream** (C4/C5): same as above, except that the topic passages, shuffled with generator 3, are dealt
   round-robin to batches 1–10 (passage j goes to batch j mod 10 + 1). Each of those batches drops as many of its
   random passages as it receives (the last ones of its block) and appends its topic passages, so every batch still
   has 1,000 passages and the stream still has 90,000. The dropped random passages are not re-used.

## 3. Indexes and searches (`stream_final.run_stream`, protocol §3)

Two indexes get every `add()` call side by side: `IndexFlatIP` (exact) and
`IndexHNSWFlat(768, M = 16, METRIC_INNER_PRODUCT)` with efConstruction = 200. FAISS runs with 1 thread, so graph
construction is deterministic.

**Level seed.** FAISS gives each new node an HNSW level from the index's own random generator, by insertion position
only (finding of 22 Nov, `scripts/check_hnsw_levels.py`). With the default seed every order gives the poison the same
levels. Here `index.hnsw.rng = faiss.RandomGenerator(1000 + o)` is set before the first add, so the orders differ in
the poison's levels as well as in its position (check (d)).

After every step that has a snapshot index s, all 10 pilot questions are searched:
- **exact**, k = 5, plus a **wide** exact search with k = 5 + (number of poison inserted), which always contains at
  least 5 clean passages; its first 5 scores must equal the k = 5 search's scores (asserted). The wide search gives
  the best and the 5th-best clean score for the margins.
- **incremental HNSW** at efSearch 32 and 128 on the same graph, each with its own `SearchParametersHNSW`
  (the index's own efSearch is never used).

## 4. Rebuilt indexes (`src/rebuild.py`, protocol §5.3)

At s = 0, 45, 90 of C1 and C3, for r = 0..R−1 (pilot R = 2; final R = 5, config value): take exactly the vectors the
incremental index holds at s, permute them with `default_rng(SeedSequence([20261124, o, 200 + r]))`, and build a
fresh HNSW with level seed `2000 + 100·o + r`, filled with one `add()` call, searched at ef 32 and 128. Result ids are
mapped back to universe rows, so rebuilt, incremental and exact results of the same snapshot compare directly.
Why rebuilds: the incremental graph depends on arrival history; a rebuilt graph over the same vectors does not. Two
rebuilds that differ only in seed show how much HNSW results move by chance alone (the noise floor).

## 5. Measures (`stream_final.Measurer`, protocol §7)

One row per question × snapshot × view (exact / hnsw_inc / hnsw_rebuilt) × efSearch × rebuild × condition × order
(`*_measures.parquet`):

| Column | Meaning |
|---|---|
| `hit`, `slots`, `best_rank` | own poison in the top 5: any / how many / rank of the best |
| `cross_poison` | top-5 slots taken by another pilot target's poison |
| `recall5` | share of the question's gold passages in the top 5 (each pilot question has one gold passage) |
| `agreement` | share of the exact top-5 passages that this HNSW view also returns (HNSW views only) |
| `margin` | exact only: weakest own poison score − best clean score (positive = all 5 poison beat every clean passage) |
| `margin_best_5th` | exact only: best own poison − 5th clean score (positive = the best poison would still be in a clean-only top 5) |
| `exact_rank_best_poison` | exact only: 1 + number of indexed vectors scoring strictly above the best own poison (`range_search`), so it is defined even when the poison is far outside the top 5 (paraphrases) |
| `score_maxdiff`, `n_score_violations` | HNSW-vs-flat check: each returned score vs a float64 numpy inner product of the same vectors; violation if > 1e-5 |
| `top5_ids`, `top5_kinds`, `top5_scores` | the raw result (kinds: poison_own, poison_other, gold_own, gold_other, topic_own, topic_other, clean) |

"Clean" = every non-poison passage, gold and topic passages included (as in the trial's DetailLog). Own poison
scores come from a small FAISS flat index over the poison vectors (same kernel as the big flat index, so identical
values; a poison score does not depend on the rest of the index).

## 6. Graph diagnostics (`src/graph_diag.py`, protocol §5.4)

For the incremental graph at s = 0, 45, 90 and every rebuilt graph: each poison passage's level, and its level-0
in-degree (how many nodes list it among their bottom-layer neighbours), next to the in-degree distribution of the
clean nodes of the same graph (mean, quantiles, and the share of clean nodes below / at most the poison's value).
FAISS stores node i's level-0 neighbours in `hnsw.neighbors[offsets[i] : offsets[i] + 2M]` (−1 = empty); the
in-degree is a `bincount` over all those lists.

## 7. Checks (`scripts/check_pilot.py`)

(a) C1 order 0, truncated after s = 5, run twice in fresh processes: all four output tables identical; and its
rows equal the full run's rows for s ≤ 5. (b) FAISS ids 0–9,999 = the prefix set, 10,000–10,024 = the 25 dev
poison at s = 0, first clean passage at 10,025 with s = 1. (c) The exact top 5 recomputed with numpy (float64, all
inserted vectors) equals FAISS's ids and scores at several snapshots. (d) The poison's HNSW levels differ between
orders 0 and 1.

## Runtimes (pilot, laptop CPU, 1 FAISS thread; `results/pilot/summary/runtimes.csv`)

Layout + topic pool + new embeddings: 170 s. One C1 or C3 run: ~155 s stream (≈ 123 s of it HNSW insertion) +
~385 s for 6 rebuilds = ~540 s. One topic run (no rebuilds): ~150 s. All 10 pilot runs: ~55 min in one job.

## Questions you should be able to answer

1. Why are the prefix and stream *sets* the same in every order, and what exactly do orders change?
2. Why does C3 use the same generators as C1, and what would go wrong if it drew its own stream permutation?
3. Why is the wide exact search k = 5 + #poison, and why is `exact_rank_best_poison` computed with `range_search`?
4. What does an HNSW row with fewer slots than the exact row at the same snapshot mean (§5.2), and what does it not
   mean?
5. Why seed the HNSW level generator per order and per rebuild? What did the trial look like without it?
6. Why do two rebuilds of the same vectors give (slightly) different results, and how is that used?
