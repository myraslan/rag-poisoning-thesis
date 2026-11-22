# malkov2020 — HNSW (Malkov & Yashunin)

Proposal reference: [2]. Saved copy: `sources/malkov2016_hnsw.pdf` (arXiv v4, 14 Aug 2018).

## Citation

- Authors: Yu. A. Malkov, D. A. Yashunin.
- Published: *IEEE Transactions on Pattern Analysis and Machine Intelligence*, **vol. 42, no. 4, pp. 824–836, April 2020**,
  doi:10.1109/TPAMI.2018.2889473. Evidence: Crossref metadata via https://doi.org/10.1109/TPAMI.2018.2889473 (content
  negotiation, 2026-11-22: volume 42, issue 4, page 824-836, issued 2020-04-01).
- arXiv: 1603.09320, v1 30 Mar 2016 … v4 14 Aug 2018.
- APA: Malkov, Y. A., & Yashunin, D. A. (2020). Efficient and robust approximate nearest neighbor search using hierarchical
  navigable small world graphs. *IEEE Transactions on Pattern Analysis and Machine Intelligence, 42*(4), 824–836.
  https://doi.org/10.1109/TPAMI.2018.2889473
- Numeric: Y. A. Malkov and D. A. Yashunin, "Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical
  Navigable Small World Graphs," *IEEE Trans. Pattern Anal. Mach. Intell.*, vol. 42, no. 4, pp. 824–836, 2020.
- Proposal [2]: vol/issue/pages **verified** (42, 4, 824–836, 2020).

## Two-minute summary

HNSW is a graph index for approximate nearest-neighbour search. Each inserted element gets a random maximum layer drawn from an
exponentially decaying distribution, so higher layers contain fewer elements. Each layer is a proximity graph; on insertion an
element is connected to nearby elements found by greedy search, using "a heuristic for selecting proximity graph neighbors"
that the abstract says "significantly increases performance at high recall and in case of highly clustered data". A query starts at the top layer, greedily moves towards closer elements, and descends layer by layer; at the
bottom layer it keeps a candidate list whose size is set by the search parameter ef. The structure is built incrementally,
element by element, which is why insertion order and the random level assignment shape the final graph. Key parameters: M
(links per element), efConstruction (candidate list during insertion) and ef (efSearch, candidate list during queries).
Quote (abstract): "Hierarchical NSW incrementally builds a multi-layer structure consisting from hierarchical set of proximity
graphs (layers) for nested subsets of the stored elements."

## Overlap with this thesis and how the thesis differs

- The thesis uses FAISS's HNSW implementation (IndexHNSWFlat), M=16, efConstruction=200, efSearch 32/128; RQ2 depends on the
  incremental-construction property described here (proposal §3.1). No threat.

## Threats to the thesis design or proposal claims

- Proposal §3.1: "Malkov and Yashunin describe HNSW as a layered graph for approximate search [2]. Its search budget and
  insertion history can affect which passages are found even when their exact scores are unchanged." — accurate as a
  paraphrase of the algorithm; the paper itself does not study poisoning.
