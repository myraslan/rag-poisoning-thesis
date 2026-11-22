# elliott2024 — Data, ordering and intrinsic dimensionality vs HNSW recall (Elliott & Clark)

RQ2 (insertion-order effects). Saved copy: `sources/elliott2024_hnswordering.pdf` (arXiv v1; header "A PREPRINT"). The
ACM version was not downloaded; section/table numbers below refer to arXiv v1. Read 2026-11-22 (`pdftotext`).

## Citation

- Authors: Owen Pendrigh Elliott, Jesse Clark (Marqo).
- "The Impacts of Data, Ordering, and Intrinsic Dimensionality on Recall in Hierarchical Navigable Small Worlds".
- arXiv:2405.17813 v1, 28 May 2024 (arXiv DOI field: 10.1145/3664190.3672512).
- **Published** (correction to the gap re-check, which called it an arXiv preprint): *Proceedings of the 2024 ACM
  SIGIR International Conference on Theory of Information Retrieval (ICTIR '24)*, pp. 25–33, ACM,
  DOI 10.1145/3664190.3672512 (Crossref via doi.org, 2026-11-22).
- APA: Elliott, O. P., & Clark, J. (2024). The impacts of data, ordering, and intrinsic dimensionality on recall in
  hierarchical navigable small worlds. In *Proceedings of the 2024 ACM SIGIR International Conference on Theory of
  Information Retrieval* (pp. 25–33). ACM. https://doi.org/10.1145/3664190.3672512

## Summary and numbers

- FAISS HNSW and hnswlib, fixed M = 16, efConstruction = 128 (the median of the vector-database defaults listed
  in Table 1, Sec. 3.1), efSearch 10 and 40; 16 text-embedding models (Table 5; Contriever not among them), seven BEIR sets
  (Table 2).
- Sec. 5.2.2 / Table 5: inserting in **descending** local intrinsic dimensionality (LID) gives on average 2.6 (hnswlib)
  and **6.2 (FAISS)** points higher recall@10 than ascending, at efSearch = 10; maximum difference 5.6 (hnswlib,
  e5-small-v2) and **12.8 points (FAISS, all-MiniLM-L6-v2)**; random order lies in between; same pattern at efSearch
  = 40 (Table 6).
- Category-ordered insertion: up to 7.7 points on a proprietary fashion **image** dataset (ViT-B-32, CLIP), efSearch =
  10 (Sec. 5.3, Tables 8/10) — not text.
- Similarity metric and normalisation: not stated in the text (no cosine/inner-product statement found) [not reported].
- No adversary; no incremental-vs-rebuilt comparison (each order is one fresh build).

## Use

The only paper found showing that insertion order alone moves FAISS HNSW recall by several points on text
embeddings — so a topic-clustered clean stream is where an incremental-vs-rebuilt difference could appear. Effects are
at efSearch 10/40, far below the thesis's 128; at 32 they may be visible. Cite the ICTIR version.
