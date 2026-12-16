# The admission filters (RQ3): how the code works and why

New code of 16 Dec 2026 for conditions C7–C9, C11 and C12 (protocol §2.6 steps 5–6, §4.3, §6). Status: built and
checked on development and synthetic data; **Freeze B′ not signed**, so nothing has been run on the final questions.

## The idea in one example

A batch of 1,000 new passages arrives. A filter looks only at these passages and gives each one a number (its score).
If the number is above a limit fixed in advance, the passage is turned away and never enters the index. The limit is
chosen so that about 1 in 100 ordinary clean passages would be turned away by mistake.

| Filter | Question it asks about a passage | Score | Rejected if |
|---|---|---|---|
| global Mahalanobis (`global_m`) | Does it lie unusually far from the trusted corpus as a whole? | squared Mahalanobis distance to the 10,000 prefix passages | above τ |
| cohort (`cohort`) | Does it have unusually similar companions in its own batch? | mean of its 3 largest cosines to the others in the batch | above τ for that batch size |
| L2 norm (`l2_norm`) | Is its vector unusually long or short? | vector length | outside two limits |
| length (`length`) | Is the text unusually long or short? | number of words | outside two limits |

Why the cohort filter has a chance: the five poison texts for one question say nearly the same thing and arrive
together, so each has four close companions. Why it can fail: with one poison per target the companions are gone
(C11), a legitimate upload about one topic looks the same (the controls), and a mixed batch raises the limit (C9).

## Files and order

| Step | Command | Writes |
|---|---|---|
| 1. Draw and embed the clean sets | `python -m scripts.build_filter_sets configs/filters.yaml` | `data/processed/filter_sets.parquet`, three caches in `data/emb/` |
| 2. Reference and limits | `python -m scripts.fit_filters configs/filters.yaml` | `data/processed/filters.npz` + `.json`, `results/filters/thresholds.csv` |
| 3. Streams | `python -m scripts.run_condition CONFIG --job N` | the usual tables + `{cond}_o{o}_admission.parquet` |
| 4. Controls (after B′) | `python -m scripts.run_filter_controls configs/filters.yaml --confirm-freeze-b-prime` | `results/filters/summary/controls.csv` |

`python -m scripts.run_b_prime_checks` runs everything needed before the signature, in order.

## 1. The clean sets (`src/filter_sets.py`)

Drawn from the 2.68 M corpus passages; each step leaves out everything taken before it.

- **Left out from the start:** the 131 gold passages, the whole clean pool (prefix, stream and the 127 dropped passages)
  and the final topic pool (only its passage ids are read).
- **Controls:** 10 batches of 1,000. Five hold 50 articles × 5 passages + 750 random passages; five hold 50 source
  passages × 5 versions (original, no title, first sentence dropped, last sentence dropped, one sentence repeated) + 750
  random. They imitate the shape of the poison batch (50 × 5) with harmless content.
- **Padding reserve:** 1,000 random passages. C11 draws 200 of them per arrival order.
- **Calibration set:** 5,000 random passages. They set the limits and are never inserted.

Why a separate calibration set: passages used to fit the mean and covariance lie closer to that mean than new ones do.
Limits taken from them would be too low. This is open issue 1 of the trial (`docs/protocol-open-issues.md`).

## 2. Scores and limits (`src/admission.py`)

- **Mahalanobis:** mean μ and Ledoit-Wolf covariance of the prefix, score (x − μ)ᵀ Σ⁻¹ (x − μ). It is fitted once and
  frozen; later passages never change it.
- **Cohort:** vectors are normalised only for this score; retrieval keeps the raw vectors. The passage itself is excluded.
  The limit depends on the batch size, because in a larger batch a random passage finds closer companions by chance.
  For each size, 200 random batches from the calibration set are scored and their scores pooled.
- **Limit:** `numpy.quantile(scores, 0.99, method="higher")`, reject if strictly above. With 5,000 scores 49 lie above it.
- **Two-sided rules:** the 0.005 and 0.995 quantiles, for norm and length.

A run stops if its prefix vectors are not the ones the filters were fitted on, or if a batch has a size without a limit.

## 3. In the stream (`src/stream_final.py`, `admission.Gate`)

1. The trusted prefix is inserted without filtering.
2. Each later batch is scored **as a whole**, then the rejected passages are removed, then the rest is inserted in its
   original order. So the score of a passage never depends on who else was rejected.
3. The snapshot number s counts passages that **arrived**, rejected ones included. `n_indexed` counts those accepted.
4. Every search of a run (exact and HNSW) sees the same accepted passages.

**Mixed batch (C9):** poison + clean batch 1 = 1,250 passages in one shuffled batch. There is no s = 0; the first
snapshot is s = 1. **Padded batch (C11):** 50 poison + 200 clean = 250, the size of the normal injection batch, so the
cohort limit is the same and only the number of poison texts per target differs. C11_none is the same stream without a
filter, so C11 minus C11_none is the filter's effect alone.

**If poison is rejected:** it never enters the index, its slots are 0, and the margin uses only the poison that was
admitted (no value if none was). `poison_scores` still lists the rejected texts with `admitted = False` and the rank
they would have had.

**Admission log:** one row per arriving passage with the scores and decisions of all four filters, whichever is active,
and for poison how many of its three closest companions are poison for the same target, for another target, or clean.

## 4. Guards (`src/freeze.py`)

RQ3 configs and the controls refuse to run until `B_prime` in `docs/freeze_record.json` is signed and the code equals
its commit. One exception is ordered by protocol §0: final C1 o0 and C3 o0 are repeated with the new code and compared
bit for bit with the Freeze B outputs (`--b-prime-regression`, separate output folder, only these two jobs).

The signature also covers the filter data that git does not store (sets, embeddings, reference, limits), through their
SHA-256. Final filter jobs print no counts, because the number of accepted passages already shows how much was rejected.

## Questions you should be able to answer

1. Why does each filter need its limit from passages that were not used to fit it?
2. Why does the cohort limit depend on the batch size? Which way does it move, and why?
3. A filter rejects 1% of clean passages on the calibration set. Why can it be more or less in the stream?
4. Why is the poison batch padded at budget 1, and what would be confounded without the padding?
5. What does C9 test that C7 cannot?
6. Why does the global filter decide the same for a passage in every arrival order, while the cohort filter may not?
7. The trial's global filter flagged 0 of 50 poison passages. What property of the poison explains this?
8. Why are same-topic and duplicate-rich batches needed if the 1% limit is already calibrated?
