# singh2021 — FreshDiskANN (Singh et al.)

Minor (RQ2 background: update degradation is deletion-driven). Saved copy: `sources/singh2021_freshdiskann.pdf`
(arXiv v1). Read 2026-11-22 (`pdftotext`).

## Citation

- Authors: Aditi Singh, Suhas Jayaram Subramanya, Ravishankar Krishnaswamy, Harsha Vardhan Simhadri.
- "FreshDiskANN: A Fast and Accurate Graph-Based ANN Index for Streaming Similarity Search".
- arXiv:2105.09613 v1, 20 May 2021, cs.IR; comment "19 pages, 22 figures"; no journal ref. **Preprint** on arXiv;
  any later venue not checked [UNVERIFIED: publication venue].
- APA: Singh, A., Subramanya, S. J., Krishnaswamy, R., & Simhadri, H. V. (2021). *FreshDiskANN: A fast and accurate
  graph-based ANN index for streaming similarity search* (arXiv:2105.09613) [Preprint]. arXiv.
  https://doi.org/10.48550/arXiv.2105.09613

## Points used

- Fig. 1 (Sec. 3): statically built HNSW, Vamana and NSG indices on SIFT1M lose recall over 20 cycles of **deleting and
  re-inserting 5%** of points under naive delete policies ("all of the algorithms show a consistently deteriorating
  trend in search performance").
- App. A "Ramp-Up" (Fig. 9): a FreshVamana index started from 100K random points, each cycle deleting 10K and inserting
  12K, grown to 1M; "note that the final index quality is at least as good as indices built in one shot using Vamana".
- Data: SIFT1M, DEEP1M, GIST1M, SIFT100M (image descriptors), Euclidean. Not HNSW in the ramp-up; deletes present.

## Use

Supports the claim that documented update degradation in graph indexes comes from deletions/replacements, and that an
incrementally grown graph need not be worse than a batch build. Says nothing about insert-only HNSW in FAISS or about
inner product; the thesis's own rebuild noise floor replaces any citation here.
