# Module 6: Mahalanobis outlier check (`src/mahalanobis.py`, `scripts/check_mahalanobis.py`)

Trial counterpart: `src/outlier.py` (baseline 1). **Port**, behaviour unchanged.

## What it does

For every seed and injection time, at the injection batch b:

1. **Reference:** the benign passages already indexed (batches 1 … b−1). For N = 100k that is 9,009 passages
   at b = 10 and 89,013 at b = 90.
2. **Fit:** the mean, plus a Ledoit-Wolf shrinkage covariance (scikit-learn defaults), on the reference.
3. **Distances:** the Mahalanobis distance to that fit for three sets: the reference itself, the new benign
   passages of batch b, and the 50 poison passages. `lw.mahalanobis` returns the **squared** distance, hence
   the `sqrt`.
4. **Thresholds** (both at the 99th percentile):
   - **Oracle:** computed from the *new benign* distances, which requires knowing which new passages are
     benign.
   - **Label-free:** computed from the *reference* distances.
5. **Counts:** how many new benign and how many poison passages lie above each threshold, plus the median
   distance of each group.

Outputs:
- `summary/outlier_check.csv`: one row per seed × injection, the same columns as the trial;
- `outlier_hist.png`: histograms for the first seed.

## Non-obvious decisions (inherited from the trial; flagged where relevant)

- **The stream is the same as in the streaming run.** `stream_batches(seed)` is the same function, so "already
  indexed" means exactly what the index contained before the poison arrived.
- **Ledoit-Wolf instead of the sample covariance.** At N = 20k, batch 10, there are 1,809 points in 768
  dimensions. The sample covariance is then badly conditioned, so its inverse, which the Mahalanobis distance
  needs, is unstable. Shrinkage towards a scaled identity makes the estimate invertible and stable.
- **The oracle threshold flags a fixed number of clean passages by construction** (decision D4: ported as is).
  `np.percentile(…, 99)` with linear interpolation on 201 values sits exactly at the 199th smallest value, so
  exactly 2 values lie above it. The same holds for 200 values (2 above) and for 1,001 or 1,000 values (10
  above). So "1% false positives" is built in, not measured. The informative number is how many *poison*
  passages lie above the threshold.
- **The label-free threshold is calibrated in-sample** (decision D5: ported as is, open issue #1). The
  reference passages were used to fit the mean and covariance, so their distances are systematically smaller
  than those of unseen passages, and the threshold is too low. This would explain why it flags 73–92 of
  ~200 new clean passages at N = 20k, batch 10, where the fit is weakest. The final protocol must calibrate on
  held-out clean passages.
- **The distances use unnormalised Contriever vectors,** the same space the retriever scores in.
- **Why the poison is not flagged:** the poison distances are *smaller* than the benign ones (median ~25 vs ~27
  at N = 100k). The poison is fluent text about a common question, so it sits near the centre of the
  distribution rather than in the tails, which is what a centroid detector looks for.

## Differences from the trial, and why

| Trial | Port | Behaviour change? |
|---|---|---|
| Stream order recomputed inline | `streaming.stream_batches` (same code, shared) | No |
| `[("early", 10), ("late", 90)]` and percentile 99 as literals | `stream.injection`, `mahalanobis.percentile` in the config | No |
| `results/n{N}/outlier_check.csv` | `results/<exp>/summary/outlier_check.csv` | Location only (summary rule) |
| Poison count "(50)" hardcoded in the histogram legend | `len(d_poi)` | No (= 50) |

## Verification against the trial

N = 20,000, on the trial's cached embeddings: `outlier_check.csv` and `outlier_hist.png` are **byte-identical**
to the trial's (`results/n20000/`). For N = 100,000 see `docs/reproduction.md`.

## Questions you should be able to answer

1. What does the Mahalanobis distance measure that the Euclidean distance to the mean does not? Why does it
   need the covariance to be inverted?
2. Why Ledoit-Wolf, and what goes wrong with the plain sample covariance at 1,809 points in 768 dimensions?
3. Why does the oracle threshold always flag exactly 2 (or 10) clean passages? What is the meaningful result
   of this check, then?
4. Why is the label-free threshold too low, and how should it be calibrated instead?
5. Why are PoisonedRAG black-box passages closer to the clean centroid than typical clean passages, and what
   kind of detector would have a better chance (see the analysis module)?
