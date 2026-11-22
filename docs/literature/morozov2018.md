# morozov2018 — Non-metric similarity graphs for MIPS / ip-NSW (Morozov & Babenko)

Minor (RQ2 background: unnormalised inner product on graph indexes). Saved copy: `sources/morozov2018_ipnsw.pdf`
(NeurIPS proceedings PDF). Read 2026-11-22 (`pdftotext`).

## Citation

- Authors: Stanislav Morozov, Artem Babenko (Yandex).
- "Non-metric Similarity Graphs for Maximum Inner Product Search".
- **Published**: Advances in Neural Information Processing Systems 31 (NeurIPS 2018). Proceedings page
  https://proceedings.neurips.cc/paper_files/paper/2018/hash/229754d7799160502a143a72f6789927-Abstract.html
  (citation meta tags: journal "Advances in Neural Information Processing Systems", volume 31, 2018; no pages given),
  checked 2026-11-22.
- APA: Morozov, S., & Babenko, A. (2018). Non-metric similarity graphs for maximum inner product search. In *Advances
  in Neural Information Processing Systems* (Vol. 31). Curran Associates.
  https://proceedings.neurips.cc/paper_files/paper/2018/hash/229754d7799160502a143a72f6789927-Abstract.html
  (Publisher name "Curran Associates" is the usual NeurIPS publisher; not shown on the page → [UNVERIFIED: publisher].)

## Points used

- Proposes building the similarity graph directly with s(x, y) = ⟨x, y⟩ (ip-NSW) instead of reducing MIPS to
  Euclidean NNS.
- Sec. 3.3 / Table 2: the rate of graph edges that lead to a vector of **larger norm** is 0.75347 (Music-100), 0.92353
  (Yahoo! Music), 0.703605 (Normal-64) for ip-NSW, vs 0.35–0.40 for NSW on reduced data. (Gap re-check's
  "0.70–0.92" is correct.)
- Data: recommendation-factor embeddings (Netflix, MovieLens, Yahoo! Music, Music-100) and Gaussian vectors; not text;
  NSW, not HNSW.

## Use

Background for why FAISS HNSW with METRIC_INNER_PRODUCT on unnormalised Contriever vectors may route towards
large-norm vectors, motivating the protocol's norm logging and L2-norm baseline. Not evidence about poison.
