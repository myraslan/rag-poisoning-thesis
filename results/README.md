# Results

Raw outputs (per-batch CSVs, top-k IDs, figures, logs) are gitignored. Only small summary CSVs in
`results/<experiment>/summary/*.csv` are committed. Every run writes its config, seeds and insertion order next
to its outputs so it can be traced back.

Per experiment (`results/<experiment>/`):

| File | Committed | Content |
|---|---|---|
| `results.csv` | no | one row per seed × injection × batch × index type × question: `hit`, `n_poison_topk`, `best_rank` |
| `scores.csv` | no | NEW detail log, same rows: own poison scores, best clean passage, margin (`docs/walkthrough/metrics.md`) |
| `insertion/seed{S}_{injection}.csv.gz` | no | faiss id → passage id and batch, in insertion order |
| `stream.run.json` | no | config, versions, per-run runtime and detail-log counts |
| `rsr_over_time.png`, `outlier_hist.png` | no | figures |
| `summary/*.csv` | yes | RSR summary, outlier check, consensus, analysis, `hnsw_misses.csv`, and the `repro_*` comparisons with the trial |
