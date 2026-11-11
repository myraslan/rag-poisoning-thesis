# Open issues for the final protocol

Things the trial does that are kept unchanged **for the reproduction only**, and that the final protocol
(after 24 Nov 2026) must address. Each item says where it comes from and what has to change.

## 1. Label-free Mahalanobis threshold is calibrated in-sample

- **Trial behaviour:** `threshold_ref` = 99th percentile of the Mahalanobis distances of the already-indexed
  clean passages, i.e. the same passages Ledoit-Wolf was fitted on.
- **Problem:** in-sample distances are systematically smaller than distances of unseen passages, so the
  threshold is too low. This would explain why at batch 10 (N = 20,000; 1,809 reference passages in
  768 dimensions) it flags 73-92 of ~200 new clean passages.
- **Final protocol:** calibrate the label-free threshold on clean passages **not** used to fit Ledoit-Wolf
  (held-out split of the already-indexed clean passages).

## 2. BGE-small queries have no instruction prefix

- **Trial behaviour:** queries are embedded with `BAAI/bge-small-en-v1.5` as plain text (CLS pooling,
  L2-normalised), with no prefix.
- **Problem:** BGE recommends the prefix `"Represent this sentence for searching relevant passages: "` for
  short-query-to-passage retrieval (optional for v1.5). Without it, the second retriever in the consensus check
  may be weaker than in standard use.
- **Final protocol:** decide whether to use the prefix and justify it; if used, report its effect.
