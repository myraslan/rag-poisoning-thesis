# xu2026survey — A Survey of Secure RAG / SLOT taxonomy (Xu et al., PolyU)

For the "acknowledged but unmeasured" claim. Not the same Xu as `xu2026.md`. Saved copies:
`sources/xu2026_securesurvey.pdf` (arXiv v5, title "A Survey of Secure Retrieval-Augmented Generation") and
`sources/xu2026_securesurvey_v1.pdf` (arXiv v1, title "Securing Retrieval-Augmented Generation: A Taxonomy of
Attacks, Defenses, and Future Directions"). Read 2026-11-22 (`pdftotext`).

## Citation

- **Published (verified)**: *Findings of the Association for Computational Linguistics: EMNLP 2026*, pp. 5072–5095,
  DOI 10.18653/2026.findings-emnlp.241 (ACL Anthology page and Crossref, 2026-11-22). The arXiv comment on v5
  (12 Oct 2026) says "Accepted at EMNLP 2026" — it is in **Findings**, not the main conference. Correction to the gap
  re-check ("arXiv preprint", cited under the v1 taxonomy title).
- Authors (ACL page): Yuming Xu, Mingtao Zhang, Zhuohan Ge, Haoyang Li, Nicole Hu, Yongqi Zhang, Zhiyuan Wen,
  Chen Jason Zhang, Qing Li (ACL/Crossref store "Li Qing"), Lei Chen. arXiv lists "Jason Chen Zhang".
  [CHECK name forms for APA.]
- APA: Xu, Y., Zhang, M., Ge, Z., Li, H., Hu, N., Zhang, Y., Wen, Z., Zhang, C. J., Li, Q., & Chen, L. (2026). A survey
  of secure retrieval-augmented generation. In *Findings of the Association for Computational Linguistics: EMNLP 2026*
  (pp. 5072–5095). Association for Computational Linguistics. https://doi.org/10.18653/2026.findings-emnlp.241

## What it says that the thesis uses

- Scope: 135 curated works, systematic search covering 1 May 2020 – 30 Apr 2026 (Sec. 2.5); "our review is a snapshot
  through April 30, 2026" (Limitations). So none of the Aug–Oct 2026 admission-time papers is covered.
- SLOT taxonomy: attack Surface S1–S4 × defence Layer L1–L4; S1 = pre-retrieval knowledge corruption, L1 = knowledge-
  base integrity/provenance (before ingestion).
- "Stage mismatch": "42 primary-S1 attacks versus 4 primary-L1 defenses" (Sec. 7; Sec. 6 I2: "corpus admission,
  provenance, monitoring, and remediation require more attention").
- "Signal mismatch": "fluent, retrievable, corpus-fitting S1 attacks challenge anomaly-based L2/L3 defenses"
  (abstract; Sec. 6 I3) — directly in line with expecting a global anomaly score (Mahalanobis) to miss.
- Wording differs by version: v1 says "Future work should therefore pay more attention to admission control,
  provenance tracking, **versioned corpora**, traceback, rollback, and corpus repair"; v5/Findings uses "corpus
  admission, provenance, monitoring, and remediation". Quote the published wording; "versioned corpora" is v1 only.

## Use

Published support for "admission-time defences are rare" (4 of 135 works start at L1) and for the signal mismatch.
Not evidence about growth or persistence.
