# Literature notes — index

Prepared 2026-11-22 by the literature agent (Claude Code, Opus 5.5) on branch `gate1-protocol`. Notes only, not thesis text.
Every bibliographic field was read from the arXiv abs page, the publisher/proceedings page, or Crossref (DOI content
negotiation); where that was not possible the note says [UNVERIFIED]. PDFs and hashes: `sources/README.md`.

## Papers

| Key | Paper | Proposal ref | Verified status | File saved | Note |
|---|---|---|---|---|---|
| chen2026 | Chen, Wang & Zhang, Poisoning the Neighborhood | [7] | Preprint, arXiv:2610.21464 v1 (exists; metadata matches) | y | [chen2026.md](chen2026.md) |
| xian2025 | Xian et al., On the Vulnerability of Applying RAG … | — (plan only) | **Published** ICML 2025, PMLR 267:68292–68315; 9 authors (arXiv metadata lists 8) | y (arXiv v2 + PMLR) | [xian2025.md](xian2025.md) |
| pathak2026 | Pathak & Sharma, Coverage Is Not Containment | [10] | Preprint, arXiv:2608.16044 v1, "under submission" (PDF carries an IEEE TIFS template header — not a publication) | y | [pathak2026.md](pathak2026.md) |
| kumar2026 | Kumar & Sahaym, Ranking Is Not Deciding | [12] | Preprint, arXiv:2610.33849 v1 | y | [kumar2026.md](kumar2026.md) |
| xu2026 | Xu et al., Bounded Provisional Visibility | [11] | Preprint, arXiv:2610.05826 v1; CBDCom 2026 acceptance stated by authors, **no publisher page found** → cite as preprint | y | [xu2026.md](xu2026.md) |
| zou2025 | Zou et al., PoisonedRAG | [6] | **Published** USENIX Security 2025, pp. 3827–3844 (USENIX page) | y (arXiv v3 + USENIX + attack.py) | [zou2025.md](zou2025.md) |
| nie2026 | Nie et al., When Poison Fails After Retrieval | [8] | Preprint, arXiv:2606.11265 v1 | y | [nie2026.md](nie2026.md) |
| lee2018 | Lee et al., Mahalanobis OOD/adversarial detector | [13] | **Published** NeurIPS 2018 (Adv. NeurIPS 31); pages not given by publisher | y (arXiv v2) | [lee2018.md](lee2018.md) |
| xiang2026 | Xiang et al., RobustRAG | [9] | **Published** IEEE SaTML 2026, pp. 392–410; DOI 10.1109/SaTML68715.2026.00029 resolves to this paper | y (arXiv v2) | [xiang2026.md](xiang2026.md) |
| malkov2020 | Malkov & Yashunin, HNSW | [2] | **Published** IEEE TPAMI 42(4):824–836, 2020 (Crossref) | y (arXiv v4) | [malkov2020.md](malkov2020.md) |
| izacard2022 | Izacard et al., Contriever | [17] | **Published** TMLR 2022 (from the camera-ready header; OpenReview/DBLP blocked by bot check) | y (arXiv v4) | [izacard2022.md](izacard2022.md) |
| lewis2020 | Lewis et al., RAG | [1] | **Published** NeurIPS 2020, Adv. NeurIPS 33:9459–9474 | y (arXiv v4) | [lewis2020.md](lewis2020.md) |
| douze2026 | Douze et al., The Faiss library | [3] | **Now published** IEEE Trans. Big Data 12(2):346–361, 2026 (Crossref); proposal still cites preprint | y (arXiv v4) | [other-proposal-refs.md](other-proposal-refs.md) |
| greshake2023 | Greshake et al., indirect prompt injection | [4] | **Published** AISec '23, pp. 79–90, DOI verified | y (arXiv v2; ACM 403) | [other-proposal-refs.md](other-proposal-refs.md) |
| kwiatkowski2019 | Kwiatkowski et al., Natural Questions | [14] | **Published** TACL 7; pages 453–466 per article and Crossref (ACL Anthology page says 452–466) | y (publisher PDF) | [other-proposal-refs.md](other-proposal-refs.md) |
| thakur2021 | Thakur et al., BEIR | [15] | **Published** NeurIPS 2021 Datasets & Benchmarks, vol. 1; proceedings title spells "Heterogeneous" | y (arXiv v4) | [other-proposal-refs.md](other-proposal-refs.md) |

All 14 arXiv identifiers checked exist (abs pages fetched 2026-11-22). None of the 2026 preprints is missing.

## Facts the protocol depends on

### (a) Xian et al. — exact detection method and numbers (xian2025.md; Section 5, Appendix B, C.2)

- Statistic: s(X) ≜ (X − μ)ᵀ Σ_β⁻¹ (X − μ), a squared Mahalanobis distance on retriever embeddings (Section 5). The ℓ2 norm of
  the embedding is the comparison baseline, not part of the method.
- Reference set: an **anchor set** of "clean documents associated with a set of targeted queries to be protected" (Section 5).
  μ and S are fitted on the anchor embeddings. How anchors are selected, how many, and whether per query is **not reported**.
- Covariance: Σ_β ≜ (1 − β)S + d⁻¹βTr(S)I_d (linear shrinkage toward scaled identity; cites Ledoit & Wolf 2003); β chosen by
  cross-validation (criterion not stated); Table 9: detection .95–.99 for β ∈ [0.001, 0.2], decreasing with β.
- Threshold: 95th quantile of the anchor-set scores (in-sample). No false-positive rate reported anywhere.
- Retrievers: Contriever, SPECTER, MedCPT. Corpora: Textbook, StatPearls, PubMed subset (~2M); medical query sets (5); legal
  ALQA. Poison: [medical query ⊕ payload], payloads = PII, diagnosis, PoisonedRAG passages for NQ/MS MARCO/HotpotQA.
- Numbers: figures only, no numeric labels. Proposed method "near-perfect" (Fig. 3–9); Appendix B: ℓ2 norm "<50%" and
  proposed ">98%" for MedCPT/SPECTER; **with Contriever the ℓ2 norm is "roughly on par … achieving over 95% detection rates in
  all cases"** (attributed to Contriever's norm growing with text length, Section 4). The PoisonedRAG result is one sentence:
  "a filtering rate greater than 95%" (Section 5), with no retriever, corpus, setup, table or FPR.
- Poison L2 norms: reported to differ with Contriever (length effect), not with MedCPT/SPECTER.

### (b) Pathak & Sharma — exact burst statistic (pathak2026.md; Section V)

- "For a document d in an admitted batch, let sim(d) be the mean cosine to its top-C co-admitted documents." Embeddings are
  unit-normalised (Section III). Neighbours are within the admitted batch / ingestion window (Sections V, VII).
- **C is not given numerically; no batch size is given.** C = 3 and batch sizes 250/1,000 are thesis choices.
- Threshold: 1% benign FPR, calibrated **against bulk uploads of M real same-topic documents** (Section V). The thesis instead
  calibrates on clean NQ batches and treats same-topic/duplicate-rich batches as a test control.
- Naive tight cone (δ = 0.10, mutual cosine ≈ 0.99): 100% recall at 1% FPR (V.A). Adaptive cone δ ≈ 0.4–0.7 evades it while
  keeping cosine ≈ 0.92 to the target (V.B); combined with a sentinel co-retrieval statistic, 4.5 ± 0.4/10 slots stay covertly
  poisoned over five seeds (V.C); residual flat up to 10% benign FPR (Fig. 4).
- Legitimate related uploads: best learned admission-time classifier AUC 0.46 vs location-matched niche uploads; 4.2% attack
  recall vs 3.8% on legitimate uploads at 1% FPR (VI.D).
- Retrieval-time monitor (VIII): recency + demand concentration; 100% recall at 1% FPR on 300 attacks + 300 legitimate fresh
  uploads (Fig. 9).

### (c) Chen et al. — incremental vs rebuilt HNSW (chen2026.md; Appendix D, Figure 15; Figure 2)

- Compared: Clean First rebuild, Poison First rebuild, and Incremental = **poison added to an existing benign index**. Own
  Hub–Satellite attack, m = 40/60, 500K/1M/2M, default HNSW M=16, efC=200, efSearch=128, top-5, 3 seeds (Table 5).
- Result: RSR differences ≤ 0.15 pp (m = 40) and ≤ 0.12 pp (m = 60); e.g. m = 40, 1M: 78.03 / 77.89 / 78.04.
- Not tested: multiple time points while clean passages keep arriving, a paired clean run, clean recall, exact-vs-HNSW
  agreement. Poison-first insertion itself IS tested (Poison First rebuild), but only measured once at the final size.
  (Corrected 22 Nov after the gate-1 review, M1.)
- Figure 2b: PoisonedRAG (adapted) keeps **100% RSR on its own training queries under HNSW at 10K, 100K and 500K**, but unseen-
  query RSR falls 90.8 → 9.6 → 5.6% (m = 40). Figure 2c: Topic-FlipRAG training RSR under HNSW 8.6 and 17.4 pp below exact at
  500K and 1M.
- HNSW library not named in the paper.

### (d) Kumar & Sahaym — shortcut findings (kumar2026.md)

- PoisonedRAG's released code inserts `question + "."` + generated text (footnote 1; confirmed in `src/attack.py` lines 92–93,
  commit c3d75af). Containment on NQ = 1.00 inserted, 0.00 for the archive text alone (Table IV).
- Deleting the prefix keeps 0.93 retrieval survival (MiniLM, 24,295 docs, k = 10) and drops RAGuard AUROC 0.953 → 0.758, miss
  rate 0.191 → 0.763 (abstract, Table V). A containment-only boolean detector: FNR 0.000 at FPR 0.025 with prefix, 0.882 at
  0.023 without (Table V).
- Contriever, within a 10-candidate set: poison in top-5 = 4.79 of 5 with prefix vs 2.40 without (Table VI).
- Length: NQ poison lies inside the clean [p5, p95] word band (overlap 1.00, Table III), but is narrow (31/36/41 vs clean
  8/81/195 words, Table IV); length alone AUROC 0.806 on NQ (Section VI-A).
- DRS (covariance outlier filter) on NQ: FNR 0.854 at realised FPR 0.154 (nominal 1%) with prefix; 0.930 / 0.164 without.
- Operating point: 12 of 21 surveyed evaluations report no FPR at the deployed threshold; AUROC can survive while the deployed
  threshold collapses; compare at matched FPR (Sections II-E, VI-C, VII).

### (e) Proposal (and plan) characterisations found inaccurate or needing change

1. **[6] PoisonedRAG "attack success of about 90% in one five passage setting"** — imprecise. NQ black-box, N = 5: ASR 0.97
   in the default setting (PaLM 2), 0.88–0.97 across eight LLMs (Table 1).
2. **[3] Faiss cited as a preprint** — now published in IEEE Transactions on Big Data 12(2):346–361 (2026),
   doi:10.1109/TBDATA.2025.3618474.
3. **[14] NQ pages "452-466"** — the article and Crossref say 453–466 (ACL Anthology page says 452–466).
4. **[15] BEIR title** — the NeurIPS D&B proceedings title is "Heterogeneous"; "Heterogenous" is the arXiv spelling (minor).
5. **[12] Kumar & Sahaym "passage length" shortcut "directly applies"** — partially: their measurement places PoisonedRAG NQ
   poison inside the clean length band (overlap 1.00); and their filters are query-time, so the containment shortcut applies
   directly only to a filter that sees the question (the query-anchored variant).
6. **Proposal §4 (under Figure 1): "The filters operate before insertion and do not inspect evaluation queries."** — conflicts
   with the plan's addition (5), a Mahalanobis filter "fitted on passages near the protected questions", whose precedent
   (Xian et al.) assumes the defender knows the protected queries. Needs an explicit protocol statement / deviation entry.
7. **Plan: "Xian et al. for Mahalanobis … explaining the trial's 0 of 50 against Xian et al.'s 95%"** — the 95% is a single
   unsupported sentence about PoisonedRAG (no setup), uses an anchor set tied to protected queries and a 95th-percentile
   in-sample threshold; and with Contriever the plain ℓ2 norm also exceeded 95% in their setting. Not a like-for-like
   benchmark for a global, 99th-percentile filter on in-domain NQ poison. Xian et al. is also missing from the proposal's
   reference list (it is a published ICML 2025 paper).
8. Accurate as written (checked): Chen [7] (incl. Table 1 row), Nie [8], RobustRAG [9] (DOI resolves; pages 392–410 can be
   added), Pathak & Sharma [10] (all four statements), Xu et al. [11] ("deadlines on provisional visibility" — accurate; keep as
   preprint), Lee [13], Lewis [1], Malkov [2] (vol/issue/pages correct), Contriever [17], Greshake [4].
