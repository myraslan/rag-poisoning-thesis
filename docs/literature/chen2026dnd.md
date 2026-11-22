# chen2026dnd — Divide and Doubt (Chen et al., Duke)

RQ3 (evasion of the tight-cluster signal; **Contriever within-bundle cosine for PoisonedRAG**). Saved copy:
`sources/chen2026_divideanddoubt.pdf` (arXiv v1). Read 2026-11-22 (`pdftotext`, raw and layout). Not the same Chen as
`chen2026.md`.

## Citation

- Authors: Tianhao Chen, Yuhan Wei, Weifei Jin, Zhengyuan Jiang, Yuepeng Hu, Neil Zhenqiang Gong (Duke University).
- "Divide and Doubt: Diverse Distributed Poisoning for Retrieval-Augmented Generation".
- arXiv:2609.27090 **v1 only**, 22 Sep 2026, cs.CR; no comment. **Preprint.**
- APA: Chen, T., Wei, Y., Jin, W., Jiang, Z., Hu, Y., & Gong, N. Z. (2026). *Divide and doubt: Diverse distributed
  poisoning for retrieval-augmented generation* (arXiv:2609.27090) [Preprint]. arXiv.
  https://doi.org/10.48550/arXiv.2609.27090

## Summary

DnD writes the B = 5 poison passages for a question in deliberately different styles (pairwise ROUGE-L capped:
max 0.25, mean 0.220, App. B), plus one "doubt" passage that questions the evidence for the correct answer. Baseline PR =
PoisonedRAG "from its official implementation" (Sec. 5.1), black-box (BB, question-facing text) and white-box (WB,
HotFlip prefix). HotpotQA and NQ, 100 questions each, three LLMs, Contriever top-5, Vanilla + eight defences.

## Numbers

- Table 7, App. A.5 (within-bundle Contriever cosine of the exact B = 5 passages; mean-pooled, ℓ2-normalised, 512 tokens):
  HotpotQA-BB: DnD S_mean 0.7089 vs PR 0.8972 (S_max 0.7684 vs 0.9351); **NQ-BB: DnD 0.6335 vs PR 0.8457 (S_max 0.7349
  vs 0.8997)**. WB: HotpotQA 0.6610 vs 0.7031; NQ 0.6075 vs 0.6555.
  Column-to-condition mapping reconstructed from the running text ("On HotpotQA and NQ, respectively, DnD reduces
  S_mean by 0.1884 and 0.2122" under BB); the extracted table layout is ambiguous → check Table 7 visually before
  citing the NQ values.
- Sec. 5.2 (HotpotQA, Table 1, averaged over three LLMs): strict ASR under TrustRAG PR 2.33% → DnD 29.00% (BB),
  36.33% (WB); under SeCon-RAG 2.33% → 26.33% (BB), 2.67% → 38.00% (WB).
- Table 4, App. A.2: poison retrieval recall before any defence, averaged over both datasets, DnD-BB: 85.9% (Contriever), 42.6%,
  81.1% (ANCE) for the three retrievers.

## Relevance

- The NQ-BB PoisonedRAG value 0.8457 is an independent published measurement close to the trial's within-target
  cosine 0.840 (same released construction, Contriever, but a re-generated poison set) — useful to cite beside the
  thesis's own measurement.
- A diverse bundle at ≈0.63–0.71 mean cosine is the published adaptive case the cohort filter would face (Tier 3).
- Only post-retrieval defences; no ingestion-time or corpus-level detector; static corpora. Whether DnD's BB
  "question-facing variant" keeps the literal question was not checked (App. B) [not read].
