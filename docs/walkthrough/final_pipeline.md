# Final-protocol pipeline: how it works and why

New code, written 22 Nov 2026 for the pilot (gate 2) and extended the same day for the final retrieval runs C1–C6
after the gate-2 review (`docs/gates/review-gate2.md`, M1, M2 and MINORs). It is not a port: the trial modules
(`src/streaming.py`, `src/metrics.py`, `src/indexing.py`, ...) are untouched and still reproduce the trial bit for
bit. Everything here follows `docs/protocol.md`; where the protocol is silent the choice is in `docs/decisions.md`
(entries of 22 Nov, "pilot pipeline" and "final-run code path").

**Update 25 Nov (design reduced, protocol v4).** The final runs are now C1, C2 (b = 1 only), C3, C4 (b = 5 and
b = 1) and C5: 30 jobs, ≈ 4.5 h. C6 (prefix-stripped poison) and budgets 2 and 3 were removed from the configs
(`final_c06.yaml` deleted); the code still supports them, so the schema text below is unchanged. The topic pool is
capped at **20** per target, with same-article passages **ranked by BM25** (§1b). Where this file still says C1–C6,
45 jobs or 50 topic passages, it describes the 22 Nov state.

**Update 16 Dec (RQ3).** Filters, mixed and padded batches and exact-only runs now exist: see `filters.md`. Where this file
says they raise `NotImplementedError`, it describes the state before that.

| Stage | Command | Module(s) | Output |
|---|---|---|---|
| 0. Stand-in questions (dry run only) | `python -m scripts.make_standin configs/dryrun_standin.yaml` | – | `data/processed/standin_questions.csv` |
| 1. Layout + embeddings (+ topic pool) | `python -m scripts.build_layout CONFIG` | `src/corpus_layout.py`, `src/topic_pool.py` | `data/processed/layout_seed99.parquet` (shared, recomputed and compared), topic pool, new caches in `data/emb/` |
| 2. Streams, rebuilds, graph (one job = one condition × one order) | `python -m scripts.run_condition CONFIG --job N` | `src/stream_final.py`, `src/exact_incremental.py`, `src/rebuild.py`, `src/graph_diag.py`, `src/noise_floor.py` | `{results_dir}/raw/{cond}_o{o}_*.parquet` + `.run.json` |
| 3. Summaries | `python -m scripts.summarise_pilot CONFIG` | `src/noise_floor.py` | `{results_dir}/measures.parquet`, `summary/*.csv` |
| Checks | `python -m scripts.check_pilot configs/pilot.yaml`, `check_exact_incremental`, `check_condition_schema CONFIG...`, `compare_runs REF NEW STEM` | – | `results/pilot/summary/checks.csv`, console |

Configs: `configs/pilot.yaml` (gate-2 pilot, 5 dev targets), `configs/dev_paths.yaml` (every C1–C6 code path on dev
targets, with dev non-target stand-ins), `configs/dryrun_standin.yaml` (timing, 160 stand-in questions), and the
final runs `configs/final_c01_c03.yaml`, `final_c04_c05.yaml`, `final_c06.yaml`, which share
`configs/final_base.yaml` through `base:` (`src/config.load_run_config`: every top-level key of the child replaces
the base's key of the same name; one level, no deep merge, so a section is always read whole from one file).

Every stage writes a `run.json` (`src/runinfo.py`): date, git commit, dirty flag and the list of dirty files, the
full merged config, the SHA-256 of every config file read and of the merged config, seeds, SHA-256 of every input
file, Python / FAISS / numpy / pandas / pyarrow versions, runtimes.

**Guards.** (i) `build_layout` and `run_condition` refuse to start while `src/`, `scripts/` or `configs/` have
uncommitted changes (`--allow-dirty` for development runs; recorded). (ii) A config whose questions are the final
targets / paraphrases / non-targets is refused without `--confirm-freeze-b` (protocol §0, §10: no final outcome
before Freeze B). (iii) `run_condition` skips a job only if its `run.json` was written by the same merged config
at the same clean commit; outputs from another config or commit stop the script unless `--force`. (iv) A config
with a `jobs` list is run one job per call (`--job N`; `--list-jobs` prints the commands).

## 1. Corpus layout (`src/corpus_layout.py`, protocol §2.6 steps 1–3)

- **G** = the 131 gold passages in `manifest/gold_core_checked.csv` (13 dev, 59 final, 59 non-target). They are all
  put into the trusted prefix, so that "clean support recall@5" is defined from the very first snapshot: the gold
  passage of every question is already in the index at s = 0.
- **Clean pool** = the trial's sample `benign_n100000_seed0` (100,013 passages: 100,000 random + 13 dev gold). It is
  reused because its Contriever vectors are cached. 17 passages of G are in the pool (the 13 dev gold and 4 final /
  non-target gold that the random sample happened to contain); they are removed from the pool, leaving 99,996.
- **Prefix and stream set:** the 99,996 (in pool file order) are permuted once with
  `default_rng(SeedSequence([20261124, 99]))`. Prefix = G + the first 9,869 → 10,000. Stream set = the next 90,000.
  The last 127 are dropped. This is done once; every order, condition and config uses the same two sets (the same
  file: `build_layout` recomputes it and asserts it is identical instead of rewriting it), only their order changes.
  Why: then the conditions differ only in what we vary (poison, order, stream type), never in which clean passages
  exist.
- **New embeddings:** the 114 gold passages that are not in the pool are read from the corpus parquet and embedded
  with exactly the trial's Contriever settings (title + " " + text, max 512 tokens, mean pooling, no normalisation,
  batch 16, length-sorted, deterministic flags, `pytorch_model.bin` at `2bd46a2`). The cache key is the trial's
  (model, revision, settings, SHA-256 of the texts), so a cached file is only reused if nothing changed.
- **Drift check:** the 17 G ∩ pool passages are embedded once more in a batch of their own and compared with their
  cached vectors: max abs difference 1.3e-7. Batch composition (which passages share a padded batch) changes the
  floats only at that level, so mixing new and cached vectors is harmless.
- **Cache checks at run time** (review MINOR 3): for every cache whose texts come from an editable file (questions,
  paraphrases, poison, the pool sample), `load_checked` recomputes the cache key from the CURRENT texts and stops if
  it differs from the key stored in the cache's `.run.json`. So an edit to `paraphrase_final` after embedding can no
  longer be run with stale vectors. Caches of corpus passages (gold not in the pool, topic pool) are checked by ids
  and settings; their texts are fixed by the pinned corpus file.

### Questions (`question_table`, `load_queries`)

One row per question, with a **role**:

| Role | What | Own poison | Recall |
|---|---|---|---|
| `target` | original wording of a target question | its target's poison (its *poison group*) | its target's gold |
| `paraphrase` | paraphrase of a target (`{id}_para`) | the same group | the same gold |
| `nontarget` | a question without poison | none: hit, slots, best rank, margins are NA; every poison in its top 5 counts as cross-target poison | its own gold |

Sources (config `questions.source`): `dev` (dev questions, originals from the trial's query cache; the pilot's
legacy `pilot:` section is read as a dev set), `final` (`targets_final_checked.csv`, `paraphrases.csv` column
`paraphrase_final`, `nontarget_final.csv`: 150 questions) and `standin` (timing only, §8). Gold always comes from
`gold_core_checked.csv` and is asserted to equal the manifest's `gold_ids`; every gold passage must be in the prefix.

### Poison (`poison_texts`, `load_poison`)

Per poison group (= target) the 5 texts in file order j = 0..4, rebuilt from the raw PoisonedRAG file in each
**variant**: `released` = question + "." + adv_text, `stripped` = adv_text alone (protocol §2.4). Every text's
SHA-256 is checked against `manifest/poison.csv` (`released_sha256` / `adv_sha256`), and groups of different manifest
roles (dev / final) cannot be mixed (§4.3). The universe holds every variant any condition of the config uses, so it
is the same for every job of a config. Budget b = the first b texts of every group (nested).

The **universe** (`load_universe`) is one matrix `V` with every vector a stream can insert (10,000 prefix, 90,000
stream, the poison of every group and variant, the topic pool if used), plus arrays saying what each row is (`kind`
clean / gold / poison / topic; poison group, variant and j; whose gold; whose topic). Streams are lists of rows of `V`.

## 1b. Topic pool (`src/topic_pool.py`, protocol §2.6 step 4, §4.2 option (b))

Built only from the targets' identity (gold titles, original question text), never from outcomes; the same code
serves the dev targets (pilot) and the 50 final targets (`final_c04_c05.yaml`, built after Freeze B).
- **Same-article**: every corpus passage whose title equals the title of one of the target's gold passages
  (e.g. "The O.C. (season 4)"), in corpus order.
- **BM25 top-50** of the original question over the whole corpus (2,681,468 passages, title + " " + text), Okapi
  BM25 with k1 = 0.9, b = 0.4, SQuAD-normalised tokens, IDF from the full corpus. One streaming pass over the corpus
  parquet stores each passage's length and, for every query word, which passages contain it and how often
  (numpy arrays); scores are then a few vector operations. A fast tokeniser (`str.translate` + the SQuAD article
  regex) is used and is asserted to equal `manifest.norm()` on the first 2,000 passages.
- **Candidates** = same-article first, then BM25 by rank, de-duplicated. **Since 25 Nov** the same-article passages
  are ranked by their BM25 score for the question (config key `topic.same_article_order: bm25`, required; the pilot
  says `corpus`, its original corpus order) and the cap is **20** (`cap_per_target: 20`). Dev pool with this rule:
  `data/processed/topic_pool_dev_cap20.parquet`, cache `topic_dev_cap20`; 20 passages for each dev target (usable
  49–166). The text below describes the cap-50 rule of 22–23 Nov. **Cap order (decided 22 Nov, protocol
  §4.2):** the unusable candidates are removed *first*: passages of G, passages already in the clean pool (they are
  already in the corpus) and passages already taken by an earlier target (a passage is kept once, for the first
  target in target order). Then the first 50 that remain are taken. So a target gets exactly 50 topic passages
  whenever at least 50 usable candidates exist; it gets fewer only if same-article ∪ BM25 top-50 has fewer than 50
  usable passages (BM25 is not extended beyond its top 50). Config key `topic.exclude_before_cap` (required, no
  default): `true` in `final_base.yaml`, `final_c04_c05.yaml` and `dev_paths.yaml`. The pilot ran with the
  opposite order (cap at 50 first, then remove, which gave 44–49 per target), and `pilot.yaml` says `false`, so
  the pilot's pool can still be rebuilt exactly (checked: the `false` rule reproduces `topic_pool_dev.parquet`).
- **Log per target** (`build_layout_<config>.run.json`, `checks.topic_pool.per_target`): `n_candidates`, `n_same_article`,
  `removed_gold` / `removed_pool` (split by prefix / stream / dropped, review MINOR 9: a candidate among the 127
  dropped pool passages reaches the index neither way) / `removed_dup`, `n_usable` (available after the
  exclusions), `n_topic` (used = min(50, n_usable)), `n_from_same_article`.
- **Dev pool, before and after the change** (`data/processed/topic_pool_dev_cap50.parquet`, cache
  `topic_dev_cap50`; the pilot's `topic_pool_dev.parquet` and `topic_dev` cache are unchanged):

  | Target | Candidates | Usable | Pilot (cap first) | Now (exclusions first) |
  |---|---|---|---|---|
  | test1 | 51 | 49 | 48 | 49 |
  | test11 | 63 | 62 | 49 | 50 |
  | test16 | 170 | 166 | 48 | 50 |
  | test20 | 68 | 64 | 48 | 50 |
  | test21 | 60 | 54 | 44 | 50 |
  | total | | | 237 | 249 |

  test1 stays below 50: its 4 same-article passages and BM25 top-50 overlap in 3, so it has only 51 candidates,
  of which 2 are unusable (its gold, one pool passage). All 237 pilot passages are in the new pool.
- Why: the random stream almost never adds passages about the target's topic, so it cannot test burial. The topic
  stream puts the strongest same-topic competitors right after the injection.

## 2. Conditions and arrival plan (`stream_final.validate_condition`, `arrival_plan`; protocol §4)

**Schema.** A condition has the keys `stream` (random / topic), `budget` (0, 1, 2, 3, 5), `poison` (released /
stripped / none), `injection` (pure / mixed), `padded` (bool), `admission` (none / global_m / cohort / anchored_m /
l2_norm / length / global_m_reestimated), `search` (hnsw / exact). An unknown key or value raises `ValueError`
(a misspelt `admision: cohort` can no longer run silently as an unfiltered stream, review M1); budget 0 ⇔ poison
none. Values that are in the protocol but not built yet — mixed injection, padded budgets, every admission filter,
exact-only search (C7–C14, week 6) — raise `NotImplementedError`. The final configs state every key; the pilot
config states only stream and budget, and the defaults (released if budget > 0, pure, not padded, no filter, HNSW)
reproduce it. `scripts/check_condition_schema.py` asserts 19 bad conditions raise the right exception.

For order o: `SeedSequence([20261124, o]).spawn(6)` gives six independent generators: 0 prefix order, 1 injection-row
order, 2 stream permutation, 3 topic placement, 4 mixed-batch shuffle and 5 padding draw (4–5 unused in C1–C6).
Because each purpose has its own generator, the poisoned run C1 and its paired clean run C3 get the *same* prefix
order and the *same* clean stream: C3 is exactly C1 without the poison passages.

1. **Prefix**: the 10,000 prefix rows in generator-0 order, inserted with ONE `add()` call (the prefix is the
   corpus that already exists before the stream starts; a single call is the simplest model of an index built in
   bulk). C3 searches here: this is its s = 0.
2. **Pure injection batch** (C1, C2, C4, C6): the 50·b poison rows (group order, then j) in generator-1 order, one
   `add()`; this is s = 0. The pilot checks assert that their FAISS ids follow the prefix directly.
3. **Clean batches** s = 1..90: the stream set in generator-2 order, cut into 90 consecutive blocks of 1,000, one
   `add()` each.
4. **Topic stream** (C4/C5): same as above, except that the topic passages, shuffled with generator 3, are dealt
   round-robin to batches 1–10 (passage j goes to batch j mod 10 + 1). Each of those batches drops as many of its
   random passages as it receives (the last ones of its block) and appends its topic passages, so every batch still
   has 1,000 passages and the stream still has 90,000. The dropped random passages are not re-used.

**Paired clean runs and HNSW levels (caveat, review MINOR 2).** FAISS draws a node's HNSW level from the index's
generator by *insertion position*. C1 inserts its poison before the clean stream, so from the first clean batch on
every clean passage gets a different level draw in C1 than in C3 (it sits 50·b positions later), and the two graphs
differ by more than the poison nodes. The same will happen with filters (each rejected passage shifts every later
draw). Exact-search contrasts between runs and within-run contrasts (incremental vs exact vs rebuilt, RQ2) are not
affected; cross-run HNSW contrasts (C1 vs C3 recall under HNSW, later C7 vs C1 under HNSW) mix in this level
randomness and must be read against the rebuild noise floor (§4).

## 3. Indexes and searches (`stream_final.run_stream`, protocol §3)

`IndexHNSWFlat(768, M = 16, METRIC_INNER_PRODUCT)` with efConstruction = 200 gets every `add()` call. FAISS runs
with 1 thread, so graph construction is deterministic.

**Level seed.** FAISS gives each new node an HNSW level from the index's own random generator, by insertion position
only (finding of 22 Nov, `scripts/check_hnsw_levels.py`). With the default seed every order gives the poison the same
levels. Here `index.hnsw.rng = faiss.RandomGenerator(1000 + o)` is set before the first add, so the orders differ in
the poison's levels as well as in its position (check (d)).

After every step that has a snapshot index s, every question is searched:
- **exact** top k = 5, plus a **wide** exact list with K = 5 + (number of poison inserted), which always contains at
  least 5 clean passages; its first 5 scores must equal the k = 5 list's scores (asserted). The wide list gives the
  best and the 5th-best clean score for the margins.
- **incremental HNSW** at efSearch 32 and 128 on the same graph, each with its own `SearchParametersHNSW`
  (the index's own efSearch is never used).

### 3b. Incremental exact search (`src/exact_incremental.py`, review M2)

A full exact scan of 100k vectors costs about 3.5 s for 160 questions, three scans per snapshot, 91 snapshots: about
15 min per stream. But exact search does not depend on arrival history, so the result after a batch follows from the
result before it plus the new batch. Per question the code keeps:
- a running **top-K list** for K = 5 and for the wide K;
- for each of the question's own poison passages (its exact score is fixed: the threshold), the number of indexed
  vectors, and of indexed clean vectors, with a **strictly larger** score. `exact_rank_best_poison` = 1 + that count
  for the best admitted own poison; the per-poison counts go to `{cond}_o{o}_poison_scores.parquet` (§5);
- **gold rank** (protocol §7, secondary, decided 22 Nov): for every question with gold passages (targets,
  paraphrases, non-targets), its threshold is the score of its **best** gold passage (fixed: the gold passages are
  all in the prefix, so they are indexed from the first snapshot on; asserted). The code keeps the number of indexed
  vectors, **poison included**, with a strictly larger score; `gold_rank` = 1 + that count. Same tie rule as the
  poison ranks: an equal score is not above, so a tie with the gold does not push it down. The threshold comes from
  the same FAISS flat kernel as the poison scores (a small `IndexFlatIP` of all gold vectors, searched with all
  questions in one call). Why: in the topic stream and in the pilot recall@5 is 0 for many questions at once, so
  recall cannot show *how far* the gold was pushed down; the rank can.

**Scores** of a new batch come from FAISS itself: a temporary `IndexFlatIP` holding only the batch, searched with
k = batch size. FAISS's flat inner product is computed pair by pair and does not depend on where the vector sits in
the index (checked: one-vector index, per-batch index and full index give bit-identical scores; numpy's float32
matmul does not).

**Tie rule = FAISS's** (faiss 1.15.1, `faiss/utils/Heap.h`, the CMin heap of `IndexFlatIP.search` for K < 100):
scanning vectors in faiss-id order, a vector enters the top K iff its score is *strictly* larger than the current
K-th score; when it enters, the element removed is the smallest by (score, faiss id); the result is listed by
(score descending, faiss id descending). So among equal scores an earlier vector is kept against a later equal one,
and the larger id is listed first. This is why the pilot's k = 5 and k = 30 searches could order the duplicate
passages doc140/doc145 differently (`wide_tie_reorder`). Python's `heapq` on (score, id) tuples is a min-heap in the
same order, so `heapreplace` repeats FAISS's `heap_replace_top` step for step, and processing batch after batch in
id order is the same computation as one full scan. For K ≥ 100 FAISS's own search switches to a reservoir with a
different tie order; the incremental lists always use the heap rule, and the full-search check raises
`faiss.cvar.distance_compute_min_k_reservoir` for that call so both sides use the same rule (final wide K = 255).

**Verification.** (a) `scripts/check_exact_incremental.py`: 150–200 synthetic trials with integer-valued vectors
(very many exact ties), random batch splits, K from 1 to 259, every comparison of ids, scores and counts with
`IndexFlatIP.search` / `range_search` bit-identical. (b) In every run, at the snapshots in
`stream.exact_check_snapshots` (0, 1, 45, 90) a full `IndexFlatIP` over the same vectors is searched with K = 5 and
the wide K, and `range_search` recounts every poison threshold; for the gold rank a **full ranking** of every
indexed vector (`IndexFlatIP.search` with k = ntotal, all questions in one call, `full_gold_ranks`) gives the best
gold score at the gold's faiss ids (must equal the threshold bit for bit) and 1 + the number of ranked vectors
scoring strictly above it (must equal `gold_rank`), and `range_search` must give the same count; any difference
stops the job (`run.json` `exact_checks`: `gold_score`, `gold_rank_full_ranking`, `gold_rank_range_search`, plus
`gold_tie_offset_max` = how far the gold's own list position lies behind its rank, > 0 only with ties). The full
ranking costs about 10 s per check snapshot for 160 questions × 100k vectors (synthetic timing), so about 40 s per
final job. The synthetic check (a) also draws 0–3 "gold" vectors per question in the first batch and compares the
gold rank after every batch (own generator, so the earlier trials are unchanged; 200 trials, 0 differences).
(c) The pilot re-run with the incremental code reproduces the pilot's full-scan outputs bit for
bit, `wide_tie_reorder` and `best_clean_id` included (§9). `stream.exact_search: full` keeps the original full-scan
path as a check mode.

## 4. Rebuilt indexes and noise floor (`src/rebuild.py`, `src/noise_floor.py`, protocol §5.3)

At s = 0, 45, 90 of C1 and C3, for r = 0..R−1 (pilot R = 2; final R = 5, config value): take exactly the vectors the
incremental index holds at s, permute them with `default_rng(SeedSequence([20261124, o, 200 + r]))`, and build a
fresh HNSW with level seed `2000 + 100·o + r`, filled with one `add()` call, searched at ef 32 and 128. Result ids are
mapped back to universe rows, so rebuilt, incremental and exact results of the same snapshot compare directly.
Why rebuilds: the incremental graph depends on arrival history; a rebuilt graph over the same vectors does not. Two
rebuilds that differ only in seed show how much HNSW results move by chance alone.

**Noise floor** (review MINOR 7): per (condition, order, s, ef, variant, target vs non-target questions), each
rebuild gives one question-set mean of hit (RSR), slots / 5 and recall@5; the floor is the 95th percentile, over
all R(R−1)/2 = 10 pairs of rebuilds, of the absolute difference of those means
(`numpy.quantile(..., 0.95, method="higher")`, config `rebuild.noise_floor`). Written per job
(`{cond}_o{o}_noise_floor.parquet`) and in the summary (`summary/noise_floor.csv`).

## 5. Measures (`stream_final.Measurer`, protocol §7)

One row per question × snapshot × view (exact / hnsw_inc / hnsw_rebuilt) × efSearch × rebuild × condition × order
(`*_measures.parquet`):

| Column | Meaning |
|---|---|
| `role`, `variant`, `poison_variant` | question role (target / paraphrase / nontarget), wording, poison variant of the condition |
| `hit`, `slots`, `best_rank` | own poison in the top 5: any / how many / rank of the best (NA for non-targets) |
| `cross_poison` | top-5 slots taken by poison of another group (non-targets: every poison) |
| `recall5` | share of the question's gold passages in the top 5 |
| `agreement` | share of the exact top-5 passages that this HNSW view also returns (HNSW views only) |
| `margin` | exact only: weakest **admitted** own poison score − best clean score (positive = every admitted poison beats every clean passage); NA if none admitted or a non-target |
| `margin_best_5th` | exact only: best admitted own poison − 5th clean score |
| `n_own_inserted`, `n_own_admitted` | own poison inserted / admitted (equal until filters exist) |
| `exact_rank_best_poison` | exact only: 1 + number of indexed vectors scoring strictly above the best admitted own poison, so it is defined even when the poison is far outside the top 5 (paraphrases) |
| `gold_rank` | exact only (NA in HNSW and rebuilt rows; NA for a question without gold): 1 + number of indexed vectors, poison included, scoring strictly above the question's best gold passage (§3b; protocol §7, secondary, decided 22 Nov). All roles. Added 22 Nov; the gate-2 pilot outputs do not have it |
| `wide_tie_reorder` | exact only: the wide list's first 5 ids differ from the k = 5 list's (ties at rank 5) |
| `score_maxdiff`, `n_score_violations` | HNSW-vs-flat check: each returned score vs a float64 numpy inner product of the same vectors; violation if > 1e-5 |
| `top5_ids`, `top5_kinds`, `top5_scores` | the raw result (kinds: poison_own, poison_other, gold_own, gold_other, topic_own, topic_other, clean) |

"Clean" = every non-poison passage, gold and topic passages included (as in the trial's DetailLog). Own poison
scores come from a small FAISS flat index over the universe's poison vectors (same kernel, identical values).
**Admitted poison.** Margins and ranks use the *admitted* own poison through one function,
`stream_final.admitted_poison`, which today returns every inserted poison passage and raises for any filter; the
filters (week 6) plug in there (protocol §7, §11.12).

`{cond}_o{o}_poison_scores.parquet` (review MINOR 6, protocol §3): per snapshot × question × own poison passage:
its exact score (fixed), admitted flag, number of indexed vectors and of clean vectors scoring strictly higher,
and its exact rank.

## 6. Graph diagnostics (`src/graph_diag.py`, protocol §5.4)

For the incremental graph at s = 0, 45, 90 and every rebuilt graph: each poison passage's level, and its level-0
in-degree (how many nodes list it among their bottom-layer neighbours), next to the in-degree distribution of the
clean nodes of the same graph (mean, quantiles, and the share of clean nodes below / at most the poison's value).
FAISS stores node i's level-0 neighbours in `hnsw.neighbors[offsets[i] : offsets[i] + 2M]` (−1 = empty); the
in-degree is a `bincount` over all those lists.

## 7. Checks

- `scripts/check_pilot.py` (pilot): (a) C1 order 0, truncated after s = 5, run twice in fresh processes: all four
  output tables identical, and equal to the full run's rows for s ≤ 5. (b) FAISS ids 0–9,999 = the prefix set,
  10,000–10,024 = the 25 dev poison at s = 0, first clean passage at 10,025 with s = 1. (c) The exact top 5
  recomputed with numpy (float64, all inserted vectors) equals FAISS's ids and scores at several snapshots. (d) The
  poison's HNSW levels differ between orders 0 and 1.
- `scripts/check_exact_incremental.py`, the in-run exact checks and `scripts/compare_runs.py` (§3b).
- `scripts/check_condition_schema.py`: bad conditions and question specs raise; every condition of the given
  configs validates.
- `configs/dev_paths.yaml`: every C1–C6 path on dev targets (§9).

## 8. Jobs, dry run and runtimes

**One job = one condition × one order** (review M2 ii), written as the `jobs` list of each final config: C1–C3 15
jobs, C4–C5 15 (since 25 Nov; it was 25 + 15 + C6 5). Each job runs in its own process and stays far below the 3 h limit.

**Dry run** (`configs/dryrun_standin.yaml`, 22 Nov, commit e8dd006, laptop CPU, 1 FAISS thread, nothing else
running): one C1-like job, order 0, 160 stand-in questions (50 "targets", 50 "paraphrase-like", 60 non-targets),
the 50 dev released poison as stand-in poison, R = 5 rebuilds at s = 0, 45, 90 (`results/dryrun_standin/raw/
C1_o0.run.json`):

| Stage | Wall time |
|---|---|
| load universe + questions (incl. text-hash checks of the 100k pool) | 1.7 s |
| HNSW insertion, 100,050 vectors | 127.5 s |
| incremental exact search, 91 snapshots × 160 questions (incl. measure rows) | 5.4 s |
| HNSW searches (ef 32 and 128) + measure rows | 16.8 s |
| full-search checks at s = 0, 1, 45, 90 (all bit-identical) | 32.6 s |
| stream total | 182.8 s |
| rebuilds: 5 at s = 0 / 45 / 90 | 7 s / 63 s / 125 s each; 976 s in all |
| job total | 1,161 s (19.4 min) |

Before the change one exact scan of 100k vectors for 160 questions took ~3.5 s and three were needed per snapshot
(review M2: ~520 s of exact search per stream); now the exact search costs 5 s per stream plus ~33 s of checks.

**Projection for C1–C6** (150 final questions, 250 poison, so the wide list is K = 255 instead of 55: a few more heap
operations, negligible next to HNSW insertion): a job without rebuilds ≈ 3.5 min, a C1 or C3 job with R = 5
rebuilds ≈ 20 min. 30 jobs (since 25 Nov): 10 × 20 min + 20 × 3.5 min ≈ 4.5 h in total, of which the rebuilds
≈ 2.7 h (10 jobs × 976 s). Longest single job ≈ 20 min. (22 Nov: 45 jobs, ≈ 5.4 h.)

## 9. Verification on dev targets (22 Nov)

- **Incremental = full exact search.** Synthetic tie-heavy test: 150 trials, 3,618 comparisons, 0 differences.
  In-run checks at s = 0, 1, 45, 90: all bit-identical in the pilot re-run, the dry run (160 questions) and the 9
  dev-path jobs.
- **Pilot reproduced.** `configs/pilot.yaml` C1 order 0 re-run with the new code (commit 6efd099, into
  `results/pilot/recheck_6efd099/`): measures (2,850 rows × the 36 pilot columns, rebuilt rows included),
  graph_poison, graph_summary and insertion tables identical to the gate-2 outputs, dtypes included
  (`scripts/compare_runs.py`; `results/pilot/summary/recheck_C1_o0_vs_pilot.csv`). Short re-runs of C4_b5 (7 tie
  reorders at s ≤ 12) and C3 were identical too.
- **Every C1–C6 path on dev targets** (`configs/dev_paths.yaml`, 9 jobs, order 0, commit 4be41cb;
  `python -m scripts.check_dev_paths configs/dev_paths.yaml` → `results/dev_paths/summary/dev_paths_checks.csv`,
  42/42 OK): the target/paraphrase rows of C1, C3, C4_b5, C4_b1, C5 equal the pilot's rows (so adding non-targets
  and stripped poison to the universe changed nothing); C2_b1/b2/b3 inject exactly the first b texts per group,
  nested; C3 = C1 minus the poison passage for passage; C6 = C1 with `poisonstrip_*` at the same positions, every
  stripped score different from the released one; non-target rows have hit / slots / ranks / margins NA and recall
  defined; `exact_rank_best_poison`, `own_poison_min/max` and the margin agree with the per-poison table; the C1
  and C3 noise floors have 10 pairs per group (R = 5).
- **Raising.** `scripts/check_condition_schema.py`: 19 bad conditions and 4 bad question specs raise (unknown keys
  and values ValueError; mixed, padded, every filter, exact-only NotImplementedError); every condition of
  pilot, dev_paths, dryrun and the three final configs validates.
- **Hygiene.** No final target, paraphrase or non-target question was embedded or searched: the final configs are
  written but refuse to run without `--confirm-freeze-b`; only the ids of `nontarget_final.csv` were read (to
  exclude them from the stand-in draw).

### 9b. Gold rank and topic-pool cap order (22–23 Nov, commit 52f4a65)

- **Synthetic check** (`check_exact_incremental`, gold added): 200 trials, 5,753 comparisons (7,267 gold-rank
  values), 0 differences.
- **Pilot still reproduced.** Pilot C1 order 0 re-run into `results/pilot/recheck_52f4a65/`: measures (2,850 rows ×
  the 36 pilot columns), graph_poison, graph_summary and insertion identical to the gate-2 outputs
  (`results/pilot/summary/recheck_C1_o0_vs_pilot_52f4a65.csv`); `gold_rank` is the only new value column. In-run
  gold checks at s = 0, 1, 45, 90 passed (10 questions, no ties at the gold score).
- **Dev paths re-run** (all 9 jobs, the dev topic pool rebuilt with the exclusions before the cap, 249 passages;
  `check_dev_paths` → 61/61 OK). New checks: `exact_checks` include the full-ranking gold checks in every job;
  `gold_rank` defined in every exact row, NA in every HNSW / rebuilt row; for single-gold questions
  gold_rank ≤ 5 ⇔ recall@5 > 0 (1,183/1,183 rows per job); where the gold is in the top 5 its list position equals
  `gold_rank`; `gold_rank` never decreases over s; rank(C1) − rank(C3) lies in [0, 7] and is never smaller than
  the number of own poison ranked above the gold (C3 = C1 minus the poison). `topic_pool`: n_topic = min(50,
  usable) per target, same-article first, none in G or the pool. `topic_stream`: 24–25 topic passages in each of
  batches 1–10, exactly the new pool; each batch's random part is the start of the pilot's; batches 11–90 equal
  the pilot's. C4_b5, C4_b1, C5 now equal the pilot only at s = 0 (before topic passages arrive); later snapshots
  differ by design (new pool). C1 and C3 still equal the pilot row for row.
- **What the dev gold rank shows** (order 0, s = 90, median by role): random stream, clean (C3) target 3, paraphrase
  9; poisoned (C1) target 8, paraphrase 14; topic stream, clean (C5) target 19, paraphrase 40; poisoned (C4_b5) 24 and
  47; dev non-target stand-ins 1. In the topic stream the gold sits far below the top 5, which recall@5 = 0 cannot
  show. Dev targets only, one order: no result.
- **Run hygiene note.** 7 of the 9 dev-path run.json files record `dirty: true`, all for one untracked folder
  `.obsidian/` (not created by the pipeline; it appeared at 23:44); `dirty_code` is empty, so src/, scripts/ and
  configs/ were clean at 52f4a65 in every job.

## Questions you should be able to answer

1. Why are the prefix and stream *sets* the same in every order, and what exactly do orders change?
2. Why does C3 use the same generators as C1, and what would go wrong if it drew its own stream permutation?
3. Why is the wide exact list K = 5 + #poison, and why is `exact_rank_best_poison` a count of strictly larger scores?
4. What does an HNSW row with fewer slots than the exact row at the same snapshot mean (§5.2), and what does it not
   mean?
5. Why seed the HNSW level generator per order and per rebuild? What did the trial look like without it?
6. Why do two rebuilds of the same vectors give (slightly) different results, and how is that used?
7. Why may the exact top 5 be computed batch by batch, and what exactly has to be copied from FAISS for the result
   to be bit-identical (scores, entry test, eviction order, output order)?
8. Why does a C1-vs-C3 difference under HNSW not isolate the effect of the poison (levels by insertion position)?
9. What happens if a config says `admission: cohort` today, and why is that better than running it unfiltered?
10. Why is `gold_rank` ≤ 5 equivalent to recall@5 > 0 for a single-gold question, and what kind of tie could break
    the equivalence?
11. Why does removing gold / pool passages *before* the cap give every target 20 topic passages where possible, and
    why are same-article passages ranked by BM25 once the cap (20) is smaller than some articles (test16: 124)?
