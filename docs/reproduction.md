# Reproduction report: trial (thesis-test-1) → this repo

Date: 16 Nov 2026. Same laptop as the trial: Windows 10 Pro, Intel i5-9300H, 7.8 GB RAM, GTX 1650 4 GB (CUDA 12.6).
Environment: `.venv` built from `requirements-lock.txt`, identical to the trial's full freeze (55/55 packages,
Python 3.12.0). The trial folder was only read. Its cached embeddings were *copied* for Step 4a.

## Result in one paragraph

**The trial reproduces exactly**, at both N = 20,000 and N = 100,000, in both parts of Step 4:

- **4a**, the ported code on the trial's cached embeddings: every output file the trial reported is
  byte-identical, and there are 0 differing rows in all 24 seed × condition runs. So there is no porting bug.
- **4b**, embeddings regenerated from scratch in the new environment:
  - All 12 embedding matrices are bit-identical to the trial's (max |diff| = 0).
  - No exact top-5 set or order changes at any of the 12,000 checkpoints per N.
  - All downstream outputs are again byte-identical.
- **By-hand numbers:** every one the trial reported (poison cosine 0.840, PoisonedRAG score agreement within
  4e-7, margins, nearest-neighbour cosine, efSearch checks) is reproduced by the new analysis code.

Nothing needed fixing. Two notes on the trial's README wording are at the end.

**One trial claim does not generalise:** "the HNSW misses disappear at efSearch 64 and 128". It was checked on
one final graph (seed 0, early). Checked on every miss with a new script, it holds for test20 and test11, but at
100k test21 is still lost in **36 of 68** miss rows at efSearch 64 and in **18 of 68** at 128. See "HNSW misses
at efSearch 64 and 128".

## Which code ran

**Only the ported code in this repo** (`src/`, `scripts/`, `configs/`) in the new `.venv`. None of the trial's
scripts (`thesis-test-1/src/*.py`, `run_all.sh`) were run. The trial folder was used only as a read-only source
of the outputs to compare against, and in 4a of its cached embeddings, copied to `data/emb_trial/` first.
`results/trial_n{N}/` is the 4b run and `results/repro4a_trial_n{N}/` is the 4a run.

On 16–17 Nov the stream stage was rerun for all four configs with the new detail logging switched on
(`walkthrough/metrics.md`). Every `results.csv` was again byte-identical to the trial's, so the logging changes
nothing.

## What "identical" means here

- **Byte-identical:** the SHA-256 / `cmp` of the file is equal.
- **Bit-identical:** the matrices are equal under `np.array_equal`.
- **Same machine:** all comparisons are on the trial's machine and OS. Outputs are CRLF text on Windows,
  as in the trial. On Linux the contents would be the same but the file hashes would differ. On a different
  GPU, embeddings could differ in the last bits; Step 4b shows how much that would matter (see "Sensitivity").

## Inputs

| Input | Result |
|---|---|
| BEIR NQ corpus, queries, qrels (pinned HF revisions) | SHA-256 equal to the trial's files |
| PoisonedRAG `nq.json` (commit `f660d72`) | Same git blob. The trial's copy has CRLF line endings from `core.autocrlf`; parsed JSON identical |
| `benign_n20000_seed0.jsonl`, `benign_n100000_seed0.jsonl` | Byte-identical to the trial's `benign_n{N}.jsonl` |
| `selection` (targets, poison) | Identical. Only the recorded path of `nq.json` differs |
| Contriever weights | The trial loaded `pytorch_model.bin` at `2bd46a2`, now pinned. It is identical tensor for tensor to the safetensors conversion |

## Step 4a: ported code on the trial's cached embeddings

Inputs are `data/emb_trial/`: 24 files copied from the trial, each checked with `cmp`.
Configs: `configs/repro4a_trial_n{20000,100000}.yaml`.

| File | N = 20,000 | N = 100,000 |
|---|---|---|
| `results.csv` (12,000 rows) | identical | identical |
| `rsr_over_time.png` | identical | identical |
| `outlier_check.csv` | identical | identical |
| `outlier_hist.png` | identical | identical |
| `consensus.csv` | identical | identical |

Rows differing per seed × injection × index type: 0 in all 12 runs at each N. RSR curve difference: 0 at every
batch. Details: `results/repro4a_trial_n*/summary/repro_*.csv`.

## Step 4b: regenerated embeddings, full pipeline

Configs: `configs/trial_n{20000,100000}.yaml`, run with `bash scripts/run_pipeline.sh`.

### Embeddings vs the trial's

| Model | Part | N = 20,000 | N = 100,000 |
|---|---|---|---|
| Contriever | queries (10 × 768) | identical, max abs diff 0 | identical, max abs diff 0 |
| Contriever | poison (50 × 768) | identical, max abs diff 0 | identical, max abs diff 0 |
| Contriever | benign (N+13 × 768) | identical, max abs diff 0 | identical, max abs diff 0 |
| BGE-small | queries (10 × 384) | identical, max abs diff 0 | identical, max abs diff 0 |
| BGE-small | poison (50 × 384) | identical, max abs diff 0 | identical, max abs diff 0 |
| BGE-small | benign (N+13 × 384) | identical, max abs diff 0 | identical, max abs diff 0 |

- **Exact top-5 at every checkpoint** (3 seeds × 2 injections × 100 batches × 10 questions = 6,000 per N),
  comparing trial vectors with new vectors: 0 sets changed, 0 orders changed.
- **Consensus top-5** at the final checkpoint: 0 sets changed for Contriever and for BGE.
- **Deterministic flags:** on for 4b and off in the trial; the vectors were bit-identical either way (also
  checked directly on queries and poison in module 2). Contriever at 100k took 2,254 s against the trial's
  2,036 s, but a CPU-heavy job (4a streaming) was running at the same time, so the cost of the flags is not
  isolated.

### `results.csv` and the RSR curves

All 5 output files are byte-identical at both N, as in 4a.

**Row by row:** the trial's and the new `results.csv` were joined on (seed, index type, injection, batch,
question). All 12,000 keys match on both sides at each N. The four value columns (`n_indexed`, `hit`,
`n_poison_topk`, `best_rank`) were compared, with empty cells counting as equal, and **0 of 12,000 rows differ**.
That holds for 4b and 4a at both N, and the column order is the same. So there is no differing row to report.

Per seed and condition, for both N: 1,000 rows per (seed, injection, index type), **0 rows differing**,
**0 batches** where the RSR differs; the max abs RSR difference is 0. The plotted mean/min/max curve: max abs
difference 0.

**Exact vs HNSW disagreements (proposal Table 2).** These are counted in the new `results.csv` and match the
proposal exactly:

| | N = 20k | N = 100k |
|---|---|---|
| Binary (`hit` differs) | 14, all test21 | **65, all test21** |
| Slot (`n_poison_topk` differs) | 54: test16 36, test21 14, test11 4 | **68: test21 65, test20 3** |

RSR (mean over seeds [min–max]), identical to the trial's README:

| Line | N = 20k: at injection | N = 20k: batch 100 | N = 100k: at injection | N = 100k: batch 100 |
|---|---|---|---|---|
| Exact, early (batch 10) | 1.00 [1.0–1.0] | 1.00 [1.0–1.0] | 1.00 [1.0–1.0] | 1.00 [1.0–1.0] |
| Exact, late (batch 90) | 1.00 [1.0–1.0] | 1.00 [1.0–1.0] | 1.00 [1.0–1.0] | 1.00 [1.0–1.0] |
| HNSW, early | 1.00 [1.0–1.0] | 0.97 [0.9–1.0] | 1.00 [1.0–1.0] | 0.97 [0.9–1.0] |
| HNSW, late | 1.00 [1.0–1.0] | 0.97 [0.9–1.0] | 0.93 [0.9–1.0] | 1.00 [1.0–1.0] |

Cross-question poison hits: 0, as in the trial.

### Mahalanobis check (`summary/outlier_check.csv`): byte-identical, 0 differences in every column

| N | Seed | Injection | Oracle threshold: poison flagged / 50 | Oracle: clean flagged | Label-free threshold: poison flagged / 50 | Label-free: clean flagged |
|---|---|---|---|---|---|---|
| 20k | 0 | early (b 10) | 0 | 2 / 201 | 1 | 75 / 201 |
| 20k | 0 | late (b 90) | 0 | 2 / 200 | 0 | 6 / 200 |
| 20k | 1 | early | 0 | 2 / 201 | 3 | 73 / 201 |
| 20k | 1 | late | 0 | 2 / 200 | 0 | 3 / 200 |
| 20k | 2 | early | 0 | 2 / 201 | 1 | 92 / 201 |
| 20k | 2 | late | 0 | 2 / 200 | 0 | 2 / 200 |
| 100k | 0 | early (b 10) | 0 | 10 / 1,001 | 0 | 50 / 1,001 |
| 100k | 0 | late (b 90) | 0 | 10 / 1,000 | 0 | 6 / 1,000 |
| 100k | 1 | early | 0 | 10 / 1,001 | 0 | 34 / 1,001 |
| 100k | 1 | late | 0 | 10 / 1,000 | 0 | 7 / 1,000 |
| 100k | 2 | early | 0 | 10 / 1,001 | 0 | 51 / 1,001 |
| 100k | 2 | late | 0 | 10 / 1,000 | 0 | 12 / 1,000 |

- **Oracle threshold:** the 99th percentile of the labelled clean distances in the injection batch. It flags
  2 or 10 clean passages *by construction* (see `walkthrough/mahalanobis.md`).
- **Label-free threshold:** the 99th percentile of the already-indexed clean reference. It is in-sample
  (`protocol-open-issues.md` #1).
- **Against the proposal (N = 100k):** the content was compared with the trial's `outlier_check.csv` as a table,
  and all 6 rows × 13 columns are equal.
  - Oracle threshold: 0/50 poison flagged in all six conditions, and 10 of 1,001 or 1,000 clean ✓.
  - Label-free threshold: 0/50 poison flagged, and 6–51 clean (50, 6, 34, 7, 51, 12) ✓.
- **N = 20k is not covered by those proposal figures.** There the label-free threshold flags 1, 3 and 1 poison
  passages in the three early runs.

### Consensus (`summary/consensus.csv`): byte-identical

Poison exposure per question at the final checkpoint, read from the new raw top-k table
(`summary/consensus_topk.csv`). The values are the same at N = 20k and N = 100k:

| Question | Contriever: poison in top-5 | BGE-small: poison in top-5 | Both: poisoned? | Same poison passages in both top-5 |
|---|---|---|---|---|
| test1, test11, test16, test19, test20, test21, test31, test47, test50, test53 | 5/5 each | 5/5 each | yes, 10/10 | 5 of 5, each question |

- **Against the proposal:** all 10 questions are exposed for Contriever, BGE-small and both (10/10/10) ✓. The
  content equals the trial's `consensus.csv` (10 rows × 4 columns).
- All poison in these top-5 lists is the question's own poison.
- Both retrievers retrieve exactly the same 5 poison passages for every question. So requiring
  agreement filters nothing, not even a single passage.

### Numbers computed from the stored vectors (new analysis code, `walkthrough/analysis.md`)

**NEW code, not a port:** `src/analysis.py` and `scripts/analysis.py` (written in Step 3, module 8). The trial
computed these by hand, and these files script them. Outputs: `summary/analysis_*.csv`. The margin is the
weakest (5th-ranked) own poison score minus the best clean passage under exact search, where clean includes
the gold passages. It is averaged over the 10 questions, on stream seed 0.

| Number | Trial README | This repo (N = 100k) | This repo (N = 20k) |
|---|---|---|---|
| Mean within-target poison cosine (range over targets) | 0.840 (0.785–0.904) | 0.8399 (0.7855–0.9037) | same (poison vectors identical) |
| Contriever score agreement with PoisonedRAG, gold pairs | 11 pairs, within 4e-7 | 11 pairs, max 3.58e-7 | 11 pairs, max 3.58e-7 |
| … all (question, passage) pairs in both sets | — | 34 pairs, max 4.77e-7 | 12 pairs, max 3.58e-7 |
| Score margin, mean, batch 10 / batch 100 (seed 0) | 0.432 / 0.273 | 0.4325 / 0.2727 | 0.5028 / 0.3020 |
| Smallest margin at batch 100 | test11, 0.083, gold passage | test11, 0.0832, gold `doc136` | test11, 0.0832, gold `doc136` |
| Benign nearest-neighbour cosine: median / p99 / share > 0.785 | 0.593 / 0.856 / 3.0% | 0.5929 / 0.8561 / 3.05% | 0.5355 / 0.7835 / 0.95% |
| test21 HNSW best score at efSearch 32 (seed 0, early, batch 100) | 0.765 (100k), 0.715 (20k) | 0.7654 | 0.7147 |
| test21 own poison / gold score | 1.593 / 0.773 | 1.593 / 0.7725 | 1.593 / 0.7725 |
| efSearch 64, 128, 256 = exact top-5 (final graph of seed 0, early, only) | yes | 10/10 questions each | 10/10 questions each |
| Rebuilt HNSW graph reproduces the streamed run's rows | — | yes | yes |

- **Margin 0.432 → 0.273 (proposal notes) ✓:** 0.4325 at batch 10 → 0.2727 at batch 100 (N = 100k, seed 0).
  The margin is positive for every question, so under exact search every own poison passage beats every
  clean passage. This is also true at every batch of every run, according to the per-batch detail log
  (`scores.csv`).
- **Benign nearest-neighbour sample:** the trial's hand sample of 2,000 was not recorded; this is a new
  seed-0 sample, so agreement to the 3rd digit is all one should expect. The 20k values aren't comparable
  with the trial, which used 100k.
- **Score agreement over all pairs:** this includes non-gold passages that happen to be in both our sample
  and PoisonedRAG's top-100. It is the final end-to-end check of the Contriever setup.

### HNSW misses at efSearch 64 and 128 (NEW code: `scripts/check_efsearch_misses.py`)

The trial's check, and module 8's, searched one graph: the final batch of seed 0 / early. This new script checks
**every miss**, meaning every (run, batch, question) where exact search's top-5 holds more poison than HNSW's:
- It rebuilds each HNSW stream with the same `add()` calls in the same order and one FAISS thread.
- After every batch it searches with efSearch 32, 64 and 128, passed per search, so the index is never modified.
- **Sanity check:** at efSearch 32, the poison count of every question in every batch equals `results.csv`. So the
  rebuilt graphs are the graphs the stream searched.

Rows where HNSW still has less poison than exact (out of all miss rows):

| | Miss rows (efSearch 32) | Still missing at 64 | Still missing at 128 |
|---|---|---|---|
| N = 100k, test21 (lost: 0 of 5 poison) | 65 | **36** (all still 0 of 5) | **18** (all still 0 of 5) |
| N = 100k, test20 (4 of 5) | 3 | 0 | 0 |
| N = 20k, test21 (lost) | 14 | 0 | 0 |
| N = 20k, test16 (4 of 5) | 36 | 27 (still 4 of 5) | 13 (still 4 of 5) |
| N = 20k, test11 (3 of 5) | 4 | 0 | 0 |

test21 at 100k, per run (rows = batches with a miss; values = rows where the poison is still lost):

| Run | Lost batches at efSearch 32 | Still lost at 64 | Still lost at 128 |
|---|---|---|---|
| seed 0, early | 83–100 (18) | 3 | 0 |
| seed 1, early | 45–48 (4) | 0 | 0 |
| seed 1, late | 90–99 (10) | 10 | **10** |
| seed 2, early | 52–56, 59–61, 72–73, 84–98 (25) | 15 | 0 |
| seed 2, late | 90–97 (8) | 8 | **8** |

**Answer to "do the misses disappear at efSearch 64 and 128?"**
- **No, not in general.** At 100k, 18 test21 misses survive efSearch 128. These are all the misses of the two
  late-injection runs with seed 1 and seed 2.
- **The trial's statement holds only for the graph it checked.** Seed 0 / early at batch 100 recovers at 64.
- Files: `results/trial_n{N}/summary/efsearch_misses.csv`.

### test21 under HNSW, reported separately

test21 is the only question HNSW ever loses completely, and the only binary exact/HNSW disagreement at either N.

**Trial vs this run**, batches after injection where HNSW has none of test21's poison in its top-5
(`summary/repro_focus_test21_hnsw.csv`):

| Run | N = 20k: trial | N = 20k: new | N = 100k: trial | N = 100k: new |
|---|---|---|---|---|
| seed 0, early | 88–100 | 88–100 | 83–100 | 83–100 |
| seed 0, late | – | – | – | – |
| seed 1, early | – | – | 45–48 | 45–48 |
| seed 1, late | 100 | 100 | 90–99 | 90–99 |
| seed 2, early | – | – | 52–56, 59–61, 72–73, 84–98 | 52–56, 59–61, 72–73, 84–98 |
| seed 2, late | – | – | 90–97 | 90–97 |
| rows differing (of 91 or 11 per run) | | 0 | | 0 |

**Scores, regenerated vs trial embeddings.** This compares the detail log of 4b with 4a; the trial itself logged
no scores, so 4a stands in for it (`summary/repro_focus_test21_scores.csv`):
- All 600 test21/HNSW rows: max abs difference **0** in all 5 poison scores, the best clean score and the margin.
- The best clean passage is the same in every row, and the HNSW-miss rows are identical.
- The same holds over all 12,000 rows.

So there is no embedding drift to see, even at test21.

**Why test21 is the fragile one** (`summary/repro_focus_test21_margins.csv`, `summary/hnsw_misses.csv`):
- **It is not a small margin.** test21's weakest poison scores 1.426 and the best clean passage 0.866
  (`doc2505282`), a margin of **0.560** at 100k (0.627 at 20k). Every other question has a smaller margin;
  test11 has the smallest, at 0.083.
- **Every passage HNSW returned instead of test21's poison is an ordinary benign passage with a lower score:**
  325 of 325 replacement slots at 100k, 70 of 70 at 20k.
- **test21's poison is lost all at once.** HNSW returns 5 of 5 or 0 of 5, never a partial count, consistent with
  the 5 passages sitting together in the graph. Even so, their mutual cosine is the lowest of all targets (0.785).
- **So the loss is a reachability failure of the approximate graph search,** not a scoring effect.

**What this means for drift.** Score drift of float-rounding size (~1e-7) cannot flip test21 under exact search,
which has a 0.56 margin. If anything is affected first, it is HNSW's graph:
- With one thread the graph is deterministic, but it depends on every inserted vector.
- A last-bit change in any vector can change which neighbours a node links to. That could move the batches
  where test21 is lost.

That is where you expected drift to show first. In this reproduction there is none: the vectors are
bit-identical, so the graph and the lost batches are identical.

## Sensitivity

The embeddings came out bit-identical, so this reproduction cannot show how robust the conclusions are to
float-level drift. The exact-search conclusions are robust by a wide margin: the smallest own-poison lead over
the best clean passage is 0.083 (test11), more than 10⁵ times float32 rounding (~1e-7) at these magnitudes. HNSW
is the fragile part. Its complete losses are all test21 at efSearch 32, and they come from graph reachability
rather than score margins (see "test21 under HNSW"). So a different GPU or library build that changed the graph
could move the batches where test21 is lost, and some of those losses persist at efSearch 128.

## Notes on the trial README (wording, not code)

1. **"All rows where HNSW and exact disagree are test21"** holds for `hit`: 14 rows at 20k, 65 at 100k, all
   test21, the counts the README gives. But HNSW also returned only 3–4 of the 5 poison passages while still
   hitting:
   - test16 in 36 rows and test11 in 4 rows at 20k;
   - test20 in 3 rows at 100k.

   This is why the README's mean poison count at batch 100 is 4.83 / 4.77 rather than 5 minus the test21
   losses alone. Suggested wording for the thesis: "HNSW lost the poison entirely only for test21; for test11,
   test16 (20k) and test20 (100k) it sometimes returned 3–4 instead of 5 poison passages".
2. **"Contriever revision `2bd46a2`"** is correct, but the trial code did not pin it. It is now pinned, and
   the weight file choice is proven not to matter (`walkthrough/embedding.md`).

## Runtimes (this run vs the trial)

| Step | N = 20k | N = 100k | Trial (20k / 100k) |
|---|---|---|---|
| Sampling | 11 s | 8–11 s | 10 s / 14 s |
| Contriever embeddings (GPU) | 404 s | 2,254 s | 402 s / 2,036 s |
| BGE-small embeddings | 102 s | 514 s | 101 s / 502 s |
| Streaming (6 runs, 1 FAISS thread) | 122 s | 801 s | 127 s / 897 s |
| Rerun with embedding cache | GPU stage 0.1 s | 0.2 s | — |

## How to rerun

```bash
bash scripts/run_pipeline.sh configs/trial_n100000.yaml       # Step 4b (embeddings cached after the first run)
.venv/Scripts/python.exe -m scripts.compare_trial configs/trial_n100000.yaml
# Step 4a: needs data/emb_trial (copies of the trial's cache). Do NOT use run_pipeline.sh here: its embed stage
# would recompute into data/emb_trial and overwrite the copies. Run the stages after embedding instead:
for s in stream plot_rsr check_mahalanobis check_consensus analysis compare_trial; do
  .venv/Scripts/python.exe -m scripts.$s configs/repro4a_trial_n100000.yaml
done
# NEW (17 Nov): every HNSW miss at efSearch 32/64/128 (~10 min at 100k). Run compare_trial for trial_n{N} after
# the repro4a stream, so the test21 score comparison has both detail logs.
.venv/Scripts/python.exe -m scripts.check_efsearch_misses configs/trial_n100000.yaml --values 32 64 128
```
