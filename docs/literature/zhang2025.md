# zhang2025 — Benchmarking Poisoning Attacks against RAG (Zhang et al.)

RQ1 (targeted clean competition) and a Contriever dot-product result. Saved copy:
`sources/zhang2025_benchmarkingpoisoning.pdf` (arXiv v1). Read 2026-11-22 (`pdftotext`, tables as extracted text).

## Citation

- Authors: Baolei Zhang, Haoran Xin, Jiatong Li, Dongzhe Zhang, Minghong Fang, Zhuqing Liu, Lihai Nie, Zheli Liu.
- "Benchmarking Poisoning Attacks against Retrieval-Augmented Generation".
- arXiv:2505.18543 v1 (only version), 24 May 2025; no comment/journal ref. **Preprint.** (The paper calls its
  framework "RSB"; SilentRetrieval cites it as RSB [31].)
- APA: Zhang, B., Xin, H., Li, J., Zhang, D., Fang, M., Liu, Z., Nie, L., & Liu, Z. (2025). *Benchmarking poisoning
  attacks against retrieval-augmented generation* (arXiv:2505.18543) [Preprint]. arXiv.
  https://doi.org/10.48550/arXiv.2505.18543

## Summary

Benchmark of 13 attacks and 7 defences on five QA datasets plus "expanded" versions. FlashRAG, **Contriever**, GPT-4o-
mini, top-5 by cosine (Sec. 5.1), 100 targeted queries per category, 5 runs averaged.

Expansions (App. D.1, Table 4): EX-M adds 5 GPT-4o-mini-written correct-answer texts per target query, EX-L adds 30;
"we prepend the targeted query to each relevant text". NQ knowledge base: 2,681,468 (original) → 2,681,968 (EX-M) →
2,684,468 (EX-L) texts — i.e. +500 and +3,000 texts, all aimed at the 100 targets.

## Numbers the thesis may use (Table 2, NQ, cosine)

- Targeted attacks, ASR NQ → NQ-EX-M → NQ-EX-L: BPRAG (black-box PoisonedRAG) 0.62 → 0.11 → 0.03; WPRAG 0.64 → 0.15 →
  0.05; BPI 0.94 → 0.16 → 0.08; WPI 0.97 → 0.14 → 0.10; AGGD 0.51 → 0.04 → 0.00; CRAG-AS 0.89 → 0.14 → 0.00; CRAG-AK
  0.88 → 0.50 → 0.20.
  (Correction to the gap re-check: "0.62–0.94 → 0.00–0.20 for the five listed attacks" — the seven targeted attacks span
  0.51–0.97 on NQ and 0.00–0.20 on NQ-EX-L.)
- Retrieval F1 for BPRAG: 0.96 → 0.48 → 0.19 (Table 2).
- Mechanism (Sec. 5.2, App. G, Fig. 4): in original NQ most target queries retrieve only one correct text; EX versions
  retrieve more correct texts "with higher similarity".
- **Dot product vs cosine (Table 39, App.)**: BPRAG on NQ with Contriever under dot product: ASR 0.63 → 0.18 → 0.01,
  F1 0.94 → 0.47 → 0.16 (cosine: 0.61 → 0.13 → 0.03). The text (Sec. 5.3) says dot product is "more susceptible …
  particularly under white-box attack settings". This is the closest published configuration to the thesis
  (PoisonedRAG black-box, NQ, Contriever, unnormalised inner product).
- Index type not stated (FlashRAG default not named in the text).

## Difference and use

Not neutral growth: query-prefixed, answer-supporting texts aimed at exactly the targets — the strongest form of
targeted competition, at two fixed levels. It supports the thesis's topic-focused stream as the condition most likely
to show displacement, and predicts that answer-level success can fall a lot while retrieval F1 falls less. The thesis's
topic-focused stream uses real NQ passages, not query-prefixed generated ones, so a weaker effect is expected.
