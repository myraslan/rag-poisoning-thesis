# xian2024drs — "Understanding Data Poisoning Attacks for RAG: Insights and Algorithms" (DRS; Xian, Wang, You & Qi)

Not in the proposal. The gap re-check (16 Nov) could not find it ("from a researcher's memory"). **Found 22 Nov 2026**
via reference [13] of Kumar & Sahaym (arXiv:2610.33849) and independently in CamoDocs' reference list (EMNLP 2026,
`sources/jung2026_camodocs_emnlp.pdf`, "Xun Xian, Tong Wang, Liwen You, and Yanjun Qi. 2025 … openreview.net/forum?id=2aL6gcFX7q").

Saved copy: `sources/xian2024_drs_openreview.json` — the OpenReview submission note and two official reviews as
returned by the OpenReview API search endpoint. **The PDF could not be saved**: openreview.net and both API PDF
endpoints answer HTTP 403 with a browser challenge (2026-11-22). No arXiv version exists (arXiv API searches by
author and title, 2026-11-22); not in Semantic Scholar (title match "not found").

## Citation

- Authors (OpenReview note, now de-anonymised): Xun Xian, Tong Wang, Liwen You, Yanjun Qi.
  (Xun Xian is also first author of the ICML 2025 Mahalanobis paper, `xian2025.md`.)
- Title: "Understanding Data Poisoning Attacks for RAG: Insights and Algorithms".
- OpenReview forum 2aL6gcFX7q; submitted 28 Sep 2024 to ICLR 2025; `venueid` =
  `ICLR.cc/2025/Conference/Rejected_Submission`, venue field "Submitted to ICLR 2025".
- Status: **unpublished; rejected conference submission**. Not peer-reviewed publication. Kumar & Sahaym also call
  it "(unpublished)".
- APA: Xian, X., Wang, T., You, L., & Qi, Y. (2024). *Understanding data poisoning attacks for RAG: Insights and
  algorithms* [Unpublished manuscript submitted to ICLR 2025]. OpenReview. https://openreview.net/forum?id=2aL6gcFX7q

## What is verified (abstract, OpenReview note)

> "we show that more effective poisoning attacks tend to occur along directions where the clean data distribution
> exhibits small variances. Based on these insights, we propose two strategies. First, we introduce a new defense,
> named DRS (Directional Relative Shifts), which examines shifts along those directions where effective attacks are
> likely to occur. Second, we develop a new attack algorithm to generate more stealthy poisoning data (i.e., less
> detectable) by regularizing the poisoning data's DRS."

Reviewer descriptions (secondary; reviews `Vc8RqXd2rn`, `CPW1bx7VtQ` in the saved JSON):
- Setting quoted by a reviewer from the paper: "We assume the defender has access to both the retriever and the
  clean data corpus. When a new test document is proposed for injection into the clean corpus, the defender
  calculates its DRS score … and compares it with the scores of known clean documents." → **an admission-time
  (pre-ingestion) detector**, not a query-time one.
- Second reviewer: "the defense currently focuses on protecting a specific subset of pre-selected queries" → the
  clean reference is **query-local**, like Xian et al. 2025's anchor set.
- Both reviewers: no attack success rates reported for the proposed attack; theory for why low-variance directions
  matter called thin; one questions the food/mathematics example in Sec. 3.1.

How Kumar & Sahaym ran it (their port, `kumar2026.md`): DRS "is fitted as its Algorithm 2 specifies, on the clean
top-50 candidates of the 20 calibration queries: one held-out half defines the directions and … the other supplies
the 99th-percentile threshold" (Sec. IV-A per the Table I caption); Table I lists it as an **offline** defence, "shift along low-variance clean
eigendirections", nominal FPR 1%. Results on PoisonedRAG NQ (MiniLM-L6, 384-d): FNR 0.854 at realised FPR 0.154 with
the question prefix, 0.930 / 0.164 without it (Table V); on templated medical poison FNR 0.700 at FPR 0.035, AUROC
0.882 (Sec. VI, control-ladder text). An earlier draft's near-zero miss rate came from a rank-deficient covariance fit (199 calibration
documents < 384 dimensions; Sec. VIII).

## What it means for the thesis's Mahalanobis explanation

- The DRS insight is about **low-variance directions of the clean distribution**, which are exactly the directions a
  Mahalanobis distance weights most (inverse covariance). It does **not** say poison is close to the centroid, and no
  centroid statement is visible in what could be read. So the gap re-check's worry ("may contain a centroid or
  low-variance-direction result") resolves to: a low-variance-direction claim exists; a "poison is an inlier under a
  global reference" claim was not found [PDF not read — UNVERIFIED for the full text].
- Its reference set is query-local (pre-selected protected queries / clean top-50 of calibration queries), like
  Xian et al. 2025. Together they make two precedents for query-anchored covariance detectors; neither uses a
  global corpus mean and covariance. The thesis's contrast (global vs query-anchored) stays new as far as can be
  seen.
- Kumar's port is a second negative result on PoisonedRAG NQ for a covariance detector (85.4% missed), but with a
  query-local reference, MiniLM, and a realised FPR far above nominal. It is **not** a like-for-like precedent for a
  global Ledoit–Wolf Mahalanobis on Contriever.
- A possible reading the thesis can test, not cite: if the question prefix pulls poison towards the question, the
  shift relative to *topic-local* clean text may lie in low-variance directions (caught by local references), while
  relative to the *global* corpus the same passage is an ordinary topical text (missed). That is the thesis's own
  hypothesis; DRS's abstract is compatible with it but does not state it.

## Threats / corrections

- `docs/protocol.md` §1 and `docs/gates/meeting-dag-2026-11-24.md` (statement 3) call DRS a **query-time** filter
  ("query-time, so not a direct admission-time precedent"). The DRS paper (per the reviewer's quotation) and Kumar's
  Table I ("Off"/offline) put it **at ingestion/offline**. Correct to "an offline covariance-based filter with a
  query-local clean reference".
- Before citing anything beyond the abstract, the PDF must be read (manual download in a browser; save to `sources/`).
