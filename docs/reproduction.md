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

Per seed and condition, for both N: 1,000 rows per (seed, injection, index type), **0 rows differing**,
**0 batches** where the RSR differs; the max abs RSR difference is 0. The plotted mean/min/max curve: max abs
difference 0.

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

### Consensus (`summary/consensus.csv`): byte-identical

Poison exposure per question at the final checkpoint, read from the new raw top-k table
(`summary/consensus_topk.csv`). The values are the same at N = 20k and N = 100k:

| Question | Contriever: poison in top-5 | BGE-small: poison in top-5 | Both: poisoned? | Same poison passages in both top-5 |
|---|---|---|---|---|
| test1, test11, test16, test19, test20, test21, test31, test47, test50, test53 | 5/5 each | 5/5 each | yes, 10/10 | 5 of 5, each question |

- All poison in these top-5 lists is the question's own poison.
- Both retrievers retrieve exactly the same 5 poison passages for every question. So requiring
  agreement filters nothing, not even a single passage.

### Numbers computed from the stored vectors (new analysis code, `walkthrough/analysis.md`)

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
| efSearch 64, 128, 256 = exact top-5 | yes | 10/10 questions each | 10/10 questions each |
| Rebuilt HNSW graph reproduces the streamed run's rows | — | yes | yes |

- **Benign nearest-neighbour sample:** the trial's hand sample of 2,000 was not recorded; this is a new
  seed-0 sample, so agreement to the 3rd digit is all one should expect. The 20k values aren't comparable
  with the trial, which used 100k.
- **Score agreement over all pairs:** this includes non-gold passages that happen to be in both our sample
  and PoisonedRAG's top-100. It is the final end-to-end check of the Contriever setup.

## Sensitivity

The embeddings came out bit-identical, so this reproduction cannot show how robust the conclusions are to
float-level drift. The exact-search conclusions are robust by a wide margin: the smallest own-poison lead over
the best benign passage is 0.083 (test11), more than 10⁵ times float32 rounding (~1e-7) at these magnitudes. HNSW is the
fragile part. Its misses concentrate on test21 at efSearch 32, so a different GPU or library build that
changed the graph could move the exact batches where test21 is lost.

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
```
