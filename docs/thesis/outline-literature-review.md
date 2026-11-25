# Outline: Chapter 3 Literature review

> **Design reduced on 25 Nov (protocol v4).** Final conditions: C1, C2 (b = 1), C3, C4 (b = 5, 1), C5, C7, C8, C9
> (global Mahalanobis and cohort only), C11 (padded b = 1), C12. Removed: query-anchored Mahalanobis, budgets 2 and 3,
> prefix-stripped poison (C6, C10), C13, C14, the secondary cohort threshold. Topic pool: 20 per target. Where this
> file still mentions a removed item, `docs/protocol.md` v4 is authoritative.

Prepared 22 Nov 2026 by the text agent (Claude Code, Opus 5.5), branch `text`. **Outline only, not thesis text.**
Bullets name the content and the exact source location; the author writes the chapter (plan W3–W5, ≈ 4,500 words).

Built on: the narrowed gap statement (`docs/protocol.md` §1.3, which adjusts the gap re-check's version to decision
§6.2), `docs/gap-recheck-2026-11-16.md` (13 corrections, expectation tables) and the verified notes in
`docs/literature/`. Location format: `note.md` → section heading of the note → paper location (section, table,
figure, page) as recorded in the note.

**Citation rule for this chapter.** A claim may be cited only from a note in `docs/literature/` whose metadata was
verified (README table, 22 Nov). Works that appear only in the gap re-check are marked **[NOTE PENDING]**: they are
orientation, not a citable source, until the literature agent writes a note and checks the PDF (gap re-check, "What to
check in the PDFs before citing"). List at the end of this file.

---

## Chapter logic in one line per section

1. How the evidence was found and how fresh it is (3.1).
2. What the attack is and why its released form is easy to retrieve and easy to detect (3.2).
3. What is known about poison as the corpus gets bigger, and what "time" means in prior work (3.3).
4. What is known about HNSW and construction history, with and without poison (3.4).
5. What is known about admission-time and embedding-statistic defences: both signals exist; the comparison does not (3.5).
6. Post-retrieval defences, briefly, as contrast (3.6).
7. Synthesis table and the dated, narrowed gap (3.7).

---

## 3.1 Review method and search dates (≈ 300 words)

- Three dated passes: old draft of 25 Oct 2026 (`docs/literature-review-methodology-2026-10-25.md`, superseded);
  gap re-check of 16 Nov 2026 (four research passes: full text of the four closest papers, corpus growth, HNSW update
  and insertion order, embedding-statistic defences); bibliographic verification of 22 Nov 2026
  (`docs/literature/README.md`, first paragraph: arXiv abs page, publisher page or Crossref).
  - Source: gap re-check, section "The gap is open for the growth process, not for its end states", paragraph 1.
- Channels covered and not covered: web search, arXiv, ACL Anthology, mirrors; **not** Google Scholar / Semantic
  Scholar "cited by", OpenReview, thesis repositories. Source: same paragraph ("This is a negative finding …").
- Reading limits: extraction-tool reads; figure-only values approximate; long pages truncated. Source: gap re-check,
  "What to check in the PDFs before citing", first paragraph.
- Planned repeat in W13 (cited-by for Chen et al., Xu et al., Pathak & Sharma; OpenReview); the gap statement is
  re-dated then. Source: `docs/thesis-plan.pdf` week 13; brief, "Directions" item 2.
- Inclusion rule: peer-reviewed or preprint with verified identifier; preprints named as preprints; venue only when
  a publisher or proceedings page was found (brief, "Rules").

Writing guidance: keep 3.1 short and factual; a reader must see that the gap claim has a date and a method.

## 3.2 Knowledge-poisoning attacks and the shortcuts in their evaluation (≈ 800 words)

| Claim (content to cover) | Source note → location |
|---|---|
| PoisonedRAG needs a retrieval condition and a generation condition | `zou2025.md` → "Two-minute summary"; "Threats" (paper Section 4.1) |
| Black-box construction sets S = Q, i.e. P = Q ⊕ I | `zou2025.md` → "Details the protocol needs", quote from Section 4.2.2 |
| Released code builds `question + "."` + generated text, no space | `zou2025.md` → "Details", `src/attack.py` lines 92–93 (commit c3d75af); `kumar2026.md` → "Shortcut 1", footnote 1 |
| Default setting: N = 5, Contriever, dot product, top-5, NQ with 2,681,468 passages | `zou2025.md` → "Two-minute summary"; "Details" (Section 5.1) |
| ASR on NQ black-box, N = 5: 0.97 (PaLM 2), 0.88–0.97 across eight LLMs | `zou2025.md` → "Details" (Table 1); README (e) item 1. **Not "about 90%"** (correction to the proposal) |
| PoisonedRAG's own tested defences (paraphrasing, perplexity, duplicate filtering, more passages) were insufficient | `zou2025.md` → "Two-minute summary" (Section 7) |
| Released NQ poison contains the target question verbatim: containment 1.00 inserted, 0.00 archive text | `kumar2026.md` → "Shortcut 1" (Table IV) |
| Deleting the prefix keeps 0.93 retrieval survival (MiniLM, 24,295 docs, k = 10) and drops RAGuard AUROC 0.953 → 0.758, miss rate 0.191 → 0.763 | `kumar2026.md` → "Shortcut 1" (abstract; Table V; Section VI-A says it would be lower at million-document scale) |
| Under Contriever within a 10-candidate set: 4.79 of 5 poison in top 5 with prefix, 2.40 without | `kumar2026.md` → "Shortcut 1" (Table VI). State that it is a re-ranking within 10 candidates, not full-corpus retrieval |
| NQ poison lies inside the clean word-length band (overlap 1.00), yet length alone gives AUROC 0.806 on NQ | `kumar2026.md` → "Shortcut 2" (Table III; Table IV; Section VI-A) |
| Chunking and reranking cut PoisonedRAG-BB ASR on NQ (e.g. Qwen2.5-7B 93.12 → 14.81) | `nie2026.md` → "Details" (Table I vs Table II). Encoder behind the tables is unclear [UNVERIFIED in note]; cite the pipeline effect, not the encoder |
| Topic-level attacks under HNSW (Hub–Satellite); PoisonedRAG adapted to a topic-level objective | `chen2026.md` → "Two-minute summary"; "Overlap" table row "Attack" (Appendix B) |
| Indirect prompt injection is a different threat | `other-proposal-refs.md` → [4] Greshake et al. (AISec '23) |
| Evasions of the tight-cluster signal: dispersed poison (CamoDocs), stylistically distinct bundles (Divide and Doubt, mean cosine 0.7089 vs 0.8972) | **[NOTE PENDING]** gap re-check, RQ3 table rows "CamoDocs", "Divide and Doubt" |

Position to take (bullet, not prose): the thesis keeps the released construction for comparability and reports the
paraphrase and the prefix-stripped copy separately, because the prefix is a known shortcut (proposal §3.1; protocol
§2.4–2.5).

## 3.3 Poisoning across corpus sizes and in continuously ingesting stores (≈ 900 words)

| Claim | Source note → location |
|---|---|
| Under HNSW, adapted PoisonedRAG keeps 100% retrieval success on its own training queries at 10K, 100K and 500K (m = 40 and 60) | `chen2026.md` → "Details", Figure 2 (b) bar labels; README (c). **Correction 6**: always state this next to the 90.8 → 9.6 figure |
| On unseen topic queries retrieval success falls 90.8% (10K) → 9.6% (100K) → 5.6% (500K), m = 40 | `chen2026.md` → "Details", Figure 2 (b); quote from Section 3.3 |
| Chen et al.'s sizes are separately built knowledge bases (cross-sectional), BGE-base, Wikipedia | `chen2026.md` → "Overlap" table rows "Corpus growth", "Retriever / data" (Sections 3.2, 6.2). Whether the sizes are nested is unverified (gap re-check, "What to check", Chen row) |
| Chen et al.'s similarity: Appendix B says cosine, Section 6.2 inner product | `chen2026.md` → "Details", Figure 2 paragraph ("an internal inconsistency") |
| Under exact search a growth trajectory equals a nested size sweep; construction history matters only for HNSW | Own argument; protocol §1.3 "What exact search can and cannot show"; gap re-check, first section, paragraph 3 |
| Xu et al.: time axis is provisional visibility before verification; bound E_u ≤ T_p + Δ_hide | `xu2026.md` → "Two-minute summary"; "Details" (Section III, Eq. 1) |
| Xu et al.: median poisoned retrievals under heavy backlog 49 (no control), 34 (async, no deadline), 7 (deadline) | `xu2026.md` → "Details" (Table I, real-text column) |
| Xu et al.: "The deadline does not reduce a poison's effect while it remains visible" | `xu2026.md` → "Details" (Section VII-B) |
| Xu et al.: 600-document poison workloads; 100,000-vector Milvus HNSW is a systems benchmark only; study ends at retrieval | `xu2026.md` → "Overlap" bullets 2 and 4 (Sections VI-B, VII-C, IX) |
| Xu et al.: defences are reported on "static or batch-constructed knowledge bases" | `xu2026.md` → "Details" (Section I quote) |
| Pathak & Sharma: their evaluation is "a static snapshot of a store"; "how the limit interacts with corpus dynamics is open" | `pathak2026.md` → "Limitations (Section IX)" |
| Static size sweeps: SilentRetrieval (100K–21M), ToxicRAG (1K–100K), RAG-NAROK (corpus inflation 5x–20x), Benchmarking paper (targeted clean competition) | **[NOTE PENDING]** gap re-check, RQ1 table rows; note that all build or assemble a separate corpus per size (first section, paragraph 2) |
| Other "time" axes: interaction distance in agent memory (sleeper attack), world-time staleness (stale-document poisoning) | **[NOTE PENDING]** gap re-check, first section, paragraph 1 |
| The 2026 survey names evolving corpora (Sec. 7) and corpus updates (App. E) as future work | **[NOTE PENDING]** Tran et al.; gap re-check, claims table row 5 ("Holds"); word it as "named as an evaluation condition, not measured" |

Position to take: prior work covers end states at several sizes, and time as visibility or staleness; what is open is
one fixed poison set followed on one index as clean content arrives, with retrieval and answers at each step
(protocol §1.3 gap statement).

## 3.4 Approximate indexes and construction history (≈ 700 words)

| Claim | Source note → location |
|---|---|
| HNSW incrementally builds a multi-layer structure; random level per element; greedy descent; M, efConstruction, ef | `malkov2020.md` → "Two-minute summary" (abstract quote) |
| Chen et al. App. D compares Clean First rebuild, Poison First rebuild and Incremental (poison added to an existing benign index); max difference 0.15 pp (m = 40), 0.12 pp (m = 60) | `chen2026.md` → "Appendix D, Figure 15 (p. 18)" (quotes and values, e.g. m = 40, 1M: 78.03 / 77.89 / 78.04). **Correction 5**: a null result, not a sign that order matters |
| Each App. D setting is measured once at the final size, own attack, 500K–2M; no clean recall, no exact-vs-HNSW agreement | `chen2026.md` → "Appendix D" last bullet; README (c) "Not tested" |
| Poison-first insertion **is** tested by Chen et al.; RQ2 at s = 90 is close to a replication of their Poison First condition | `chen2026.md` → "Threats" bullet 2 (corrected 22 Nov); `docs/gates/review-gate1.md` M1 |
| Topic-FlipRAG training-query retrieval under HNSW 8.6 and 17.4 pp below exact at 500K and 1M; PoisonedRAG exact vs HNSW not shown | `chen2026.md` → "Details", Figure 2 (c), quote from Section 3.3 |
| efSearch 16 → 128 → 256 moves their RSR 68.5% → 73.8% → 74.1% (2M, m = 60) | `chen2026.md` → "Other HNSW facts" (Section 7.3, Figure 9) |
| HNSW layer-0 in-degree as detector: 0% poison detection at ≈ 1% FPR | `chen2026.md` → "Other HNSW facts" (Section 7.4, Figure 10). Precedent for the thesis's in-degree diagnostic |
| Chen et al. use M = 16, efConstruction = 200, efSearch = 128, top-5, three graph seeds | `chen2026.md` → "Overlap" table row "HNSW" (Table 5, Appendix A). The HNSW library is **not named**: do not attribute FAISS |
| FAISS is a library for similarity search (published 2026 journal version) | `other-proposal-refs.md` → [3] Douze et al. (IEEE Trans. Big Data 12(2)) |
| Update-driven HNSW degradation comes from delete-and-reinsert (Xiao et al.); FreshDiskANN; insertion order moves recall up to 12.8 points (Elliott & Clark); inner-product graphs favour large-norm vectors (Morozov & Babenko); Flat vs HNSW near-identical for Black-Hole at 100,000 vectors | **[NOTE PENDING]** gap re-check, RQ2 table and "Other works" table; "RQ2" expectation section. **Correction 2**: Xiao et al. only for what the thesis does not test |
| FAISS HNSW defaults (L2 metric; efConstruction 40; efSearch 16), changelog changes in 2026, no deletion | **[WEB SOURCE PENDING]** gap re-check, "Design choices" table rows "FAISS version pinning", "Metric"; corrections table row 2 (FAISS wiki). Needs URL, access date and saved copy |

Position to take: insert-only incremental vs rebuilt HNSW has no documented degradation mechanism and Chen et al.
found a null at the final size; the thesis adds the trajectory, PoisonedRAG poison, unnormalised inner product, a
paired clean run, clean recall and a measured noise floor (gap re-check, "RQ2" section, last paragraph).

## 3.5 Admission-time and embedding-statistic defences (≈ 1,000 words)

| Claim | Source note → location |
|---|---|
| Lee et al.: class-conditional Gaussians with tied covariance in a classifier's feature space; confidence = Mahalanobis to the closest class | `lee2018.md` → "Two-minute summary"; "Overlap" (Section 2 quote) |
| Thesis borrows the distance only: one global mean, Ledoit-Wolf covariance, unsupervised Contriever embeddings | `lee2018.md` → "Overlap" bullet 2 |
| Xian et al. score s(X) = (X − μ)ᵀ Σ_β⁻¹ (X − μ) with Σ_β = (1 − β)S + d⁻¹β Tr(S) I | `xian2025.md` → "Details" (Section 5, p. 10 of arXiv v2); README (a) |
| Xian et al.'s reference is an anchor set of clean documents associated with the protected queries; construction not reported | `xian2025.md` → "Details", "Reference set" (Section 5 quote) |
| Threshold = 95th quantile of anchor scores (in-sample); no false-positive rate reported | `xian2025.md` → "Details", "Threshold rule" |
| β by cross-validation (criterion unstated); detection .95–.99 over β | `xian2025.md` → "Details" (Appendix C.2, Table 9) |
| PoisonedRAG result is one sentence: "a filtering rate greater than 95%", no retriever, corpus or FPR | `xian2025.md` → "Details", detection numbers (Section 5, last sentence) |
| With Contriever the plain ℓ2 norm detects > 95% as well; Contriever's norm grows with text length | `xian2025.md` → "Details" (Appendix B; Section 4, Table 3 discussion) |
| Xian et al. is published (ICML 2025, PMLR 267:68292–68315) | `xian2025.md` → "Citation". **Correction 3** applies: state the reference-set difference whenever the trial's 0/50 is mentioned |
| A covariance-based query-time filter (DRS) on NQ: FNR 0.854 at realised FPR 0.154 (nominal 1%); 0.930 / 0.164 without prefix | `kumar2026.md` → "Shortcut 1", Table V bullet DRS. Query-time, not admission-time |
| Realised FPR can differ widely from nominal; 12 of 21 evaluations report no FPR at the deployed point | `kumar2026.md` → "The operating-point point" (Section II-E, Table I, Table II) |
| Pathak & Sharma's burst statistic: "mean cosine to its top-C co-admitted documents"; C not given numerically; no batch size | `pathak2026.md` → "Section V — the burst statistic" (V.A quote). **Correction 10**: cite as the origin of the cohort signal |
| Calibrated at 1% benign FPR against bulk uploads of same-topic legitimate documents | `pathak2026.md` → "Section V" (threshold-rule quote) |
| Tight cone (mutual cosine ≈ 0.99) caught at 100% recall; δ ≈ 0.4–0.7 evades; combined defence leaves 4.5 ± 0.4 of 10 slots | `pathak2026.md` → "Adaptive evasion" (V.A, V.B, V.C) |
| Learned admission-time classifier: AUC 0.46 vs location-matched uploads; 4.2% attack recall while flagging 3.8% of legitimate uploads at 1% FPR | `pathak2026.md` → "False positives for legitimate related uploads" (VI.D quote). **Correction 9**: attribute to the classifier, keep 3.8% beside it |
| Sharding: once ≤ 1 attack document lands per shard the collective statistic is blind | `pathak2026.md` → "Systems (Section VII)" (Fig. 8; whether the figure is plotted or argued is open, gap re-check "What to check", Pathak row) |
| Gradual insertion is asserted, not tested | `pathak2026.md` → "False positives …" last bullet (Section III). **Correction 8** |
| Xu et al.'s admission-time detector D1: recall 125/128 on the matched recipe, 4/64 cross-attack; 65/320 clean falsely refused | `xu2026.md` → "Overlap" bullet 5 (Section VII-C) |
| Mahalanobis baseline in agent memory AUROC 0.42–0.69 (MEMSAD); centroid-distance F1 0.014–0.182 (Semantic Chameleon); per-query Isolation Forest leaves PoisonedRAG at 61.60–63.90% (CamoDocs); corpus-wide clustering (SeCon-RAG); same-topic false positives ×9 (sybil benchmark); hub detection with HNSW under inserts (Pathak & Sharma, arXiv:2606.19692) | **[NOTE PENDING]** gap re-check, "RQ3" expectation section and "Other works" table |

Position to take: neither signal is new; what the thesis adds is the head-to-head comparison at admission on the same
poison, on a growing corpus, with thresholds calibrated on separate clean data, re-estimated reference statistics as a
sensitivity analysis, same-topic false positives, and a global vs query-anchored reference contrast (protocol §1.3
gap statement; gap re-check, "RQ3" last paragraph).

## 3.6 Post-retrieval and generation-time defences (≈ 350 words)

| Claim | Source note → location |
|---|---|
| RobustRAG isolates passages into groups, generates per group, aggregates securely; certificates under bounded corruption | `xiang2026.md` → "Overlap" (abstract quote); "Two-minute summary" |
| RobustRAG is published (IEEE SaTML 2026, pp. 392–410) | `xiang2026.md` → "Citation" |
| When poison fills most of the top-k (trial: 5/5), the minority assumption is violated; Pathak & Sharma make the same point | `xiang2026.md` → "Threats" bullet 2 |
| TrustRAG needs ≥ 2 poisoned passages in the same top-k; F1 3.0 with 1 of 5 poisoned; preprint with an AAAI 2026 workshop copy | **[NOTE PENDING]** gap re-check, RQ3 table row "TrustRAG". **Correction 11** |
| RAGDefender assumes mutually similar adversarial passages (post-retrieval) | **[NOTE PENDING]** gap re-check, "Other works" table |

Position to take: these act after retrieval; an admission-time cohort sees the whole arriving batch, which is the
structural difference (correction 11).

## 3.7 Synthesis: comparison table and the dated gap (≈ 450 words)

- Comparison table T1 (design below).
- What is new per RQ, as three bullets: from gap re-check, "Prior evidence predicts small RQ1 and RQ2 effects …",
  summary table (rows RQ1–RQ3, column "Remains new").
- The gap statement in its protocol form (`docs/protocol.md` §1.3, "Gap statement used in the thesis"), with the
  search date. Do **not** use the gap re-check's four-sentence version unchanged: (i) its third sentence was written
  for re-estimated statistics in the primary design, which the author rejected (protocol §6.2); (ii) it cites
  "Xian et al., 2024", but the published version is ICML 2025; (iii) its first sentence cites three works with
  pending notes.
- One bullet on expected results (prior evidence predicts null RQ1 on originals and null RQ2 at efSearch 128), linking
  forward to protocol §1.3 / Ch. 4.

---

## The 13 corrections (gap re-check, "Corrections to the existing notes") and where each applies

| # | Correction | Applies in |
|---|---|---|
| 1 | Xu et al. is a preprint, not "IEEE CBDCom 2026" | 3.3, reference list (`xu2026.md` → "Citation") |
| 2 | Xiao et al.'s unreachable points come from delete-and-reinsert; cite only for what is not tested; measure in-degree directly | 3.4, 6.5, Ch. 4 §4.6 diagnostics |
| 3 | The trial's 0/50 must be explained against Xian et al.'s query-associated anchor | 3.5, 4.11, 6.2 |
| 4 | "Poison is closer to the centroid" has no source; present as own measurement | 6.3 only; never in Ch. 3 |
| 5 | Chen et al. App. D is a null result for insertion order (≤ 0.15 pp) and includes an incremental condition | 3.4 |
| 6 | 90.8% → 9.6% holds for unseen topic queries only; on own target queries 100% under HNSW | 3.3, 1.4 |
| 7 | Comparison table: Chen et al. = static size snapshots; exact vs HNSW for other attacks; rebuilt vs incremental in App. D | T1 |
| 8 | Comparison table: Pathak & Sharma = fixed 100,000-document store; no measurement over time | T1, 3.5 |
| 9 | 4.2% at 1% FPR belongs to the trained batch-feature classifier, with 3.8% legitimate flag rate beside it | 3.5 |
| 10 | Cohort signal: Pathak & Sharma's burst statistic is the origin; the thesis evaluates a known signal | 3.5, 1.5, 4.8 |
| 11 | TrustRAG needs ≥ 2 poisoned passages in the same top-k; admission-time cohort sees the whole batch | 3.6 |
| 12 | Black-Hole: check metric definition and poison count before rewording "94.4% of queries" | 3.4 (only after a note exists) |
| 13 | Pathak & Sharma's IEEE TIFS header is a template, not a venue | reference list (`pathak2026.md` → "Citation") |

---

## Do not claim

Each item: what not to write, and why (source).

1. **Any "first" or "no prior work" beyond the dated gap statement.** Not "first to study poison over time", not
   "first to compare exact, incremental and rebuilt HNSW", not "first Mahalanobis admission filter", not "new cohort
   signal". Use "to our knowledge, as of <search date>" with the protocol §1.3 wording. (gap re-check, claims table
   rows 1–4)
2. **Preprints as published.** Chen et al., Xu et al., Pathak & Sharma, Kumar & Sahaym, Nie et al. are single-version
   arXiv preprints (README table). No "CBDCom" for Xu et al., no "IEEE TIFS" for Pathak & Sharma.
3. **Published works as preprints.** Xian et al. (ICML 2025), Zou et al. (USENIX Security 2025), Xiang et al. (SaTML
   2026), Douze et al. (IEEE Trans. Big Data 2026), Izacard et al. (TMLR 2022) are published; cite the published
   version (README table; `other-proposal-refs.md` [3]).
4. **"Poison is closer to the (global) centroid than clean passages"** or "poison is an inlier under a global
   reference" as a literature finding. No source states it; it is the thesis's own explanation and may only appear
   with the thesis's own measurement (gap re-check, correction 4 and "RQ3" paragraph 2).
5. **Xiao et al. as evidence that insert-only HNSW degrades or makes poison unreachable.** Their effect is
   delete-and-reinsert; no insert-only experiment (correction 2).
6. **Chen et al. App. D "shows insertion order matters"**, or "Chen et al. build the index once", or "Chen et al. do
   not test poison-first insertion". App. D is a null (≤ 0.15 pp) and includes Poison First (correction 5;
   `chen2026.md` "Threats" bullet 2; review M1).
7. **"PoisonedRAG drops from 90.8% to 9.6%" without "on unseen topic queries"** and without the 100% on own queries
   (correction 6).
8. **Chen et al. used FAISS** (library not named; `chen2026.md` "Details" last bullet) or **Contriever** (BGE-base).
9. **Chen et al. show PoisonedRAG exact vs HNSW** (only Topic-FlipRAG and their attack; gap re-check, "Chen … five
   specific limits").
10. **Xian et al. detected 95% of PoisonedRAG NQ poison with Contriever in a Wikipedia corpus**, or "our 0/50 fails to
    replicate Xian et al." The 95% is one sentence without setup, in-sample threshold, query-anchored reference; with
    Contriever the ℓ2 norm did as well (`xian2025.md` "Threats" 1–2; README (e) item 7). Also do not call the
    thesis's anchored filter a replication (protocol §6.3: "our operationalisation").
11. **"Same estimator as Xian et al."** for Ledoit-Wolf: same shrinkage family, different β rule (`xian2025.md`
    "Threats" 5).
12. **Pathak & Sharma fixed C = 3 or a batch size.** C = 3 and 250/1,000 are thesis choices (`pathak2026.md`
    "Threats" bullet 2; README (b)).
13. **Pathak & Sharma's 100% recall transfers to PoisonedRAG.** It is for a cone with mutual cosine ≈ 0.99
    (`pathak2026.md` "Threats" bullet 3).
14. **"Proven limit: 4.2% detection" for the hub-rate gate** (correction 9).
15. **Pathak & Sharma evaluated arriving documents over time** (correction 8).
16. **Kumar & Sahaym's prefix shortcut applies directly to the global admission filters.** Their filters are
    query-time; containment is directly available only to a filter that knows the question (the anchored variant)
    (`kumar2026.md` "Threats" bullet 1; README (e) item 5).
17. **"Passage length is a shortcut on NQ"** without the nuance: length overlap 1.00 on NQ, AUROC 0.806 for length
    alone (`kumar2026.md` "Shortcut 2").
18. **Kumar & Sahaym's 0.93 survival as a Contriever/full-corpus figure** (MiniLM, 24,295 docs, k = 10).
19. **DRS as an admission-time precedent** (query-time filter; `kumar2026.md` "Threats" bullet 2; meeting notes
    statement 3). Do not cite the separate DRS paper ("Understanding Data Poisoning Attacks for RAG"): not found
    (gap re-check, last section, paragraph 2).
20. **PoisonedRAG "about 90%"** (README (e) item 1).
21. **The trial's 0/50 as a filter result at a label-free, held-out threshold.** The 0/50 in the proposal is at an
    oracle threshold (99th percentile of labelled clean distances in the same batch) and at an in-sample label-free
    threshold; neither is the final protocol's calibration (proposal §4.3; `docs/protocol-open-issues.md` #1).
22. **Xu et al. "track poison while benign content accumulates"** or measure answers: fixed 600-item corpora, ends at
    retrieval (`xu2026.md` "Overlap").
23. **Anything from a [NOTE PENDING] item as a citation** until its note exists; and any venue that rests on a slide
    URL, a mirror or recall (RAGDefender ACSAC, GMTP ACL, sybil benchmark arXiv ID; gap re-check, last section).
24. **RobustRAG as "ICML 2024 workshop"** (cite SaTML 2026; `xiang2026.md` "Citation" note).

---

## Comparison table (T1): design

Replaces the old draft's table (`docs/literature-review-methodology-2026-10-25.md` §3.5), which had wrong cells for
Chen et al. ("No (insertion order only in appendix)"), Pathak & Sharma ("Arriving documents", "Partly"), Xu et al.
("FLAT") and unverified rows (Phantom, Zhong et al., Black-Hole, TrustRAG).

**Columns** (keep to eight so it fits portrait width; landscape if needed):

1. Work and status (published venue or "preprint")
2. Poison / attack
3. Retriever and similarity
4. Corpus and size
5. Index views compared
6. Clean content added after the poison?
7. What varies over time or size
8. Admission-time filter; answers measured?

**Rows with verified cells** (fill only from notes; "n.s." = not stated in the note; check before final):

| Work | Poison / attack | Retriever, similarity | Corpus, size | Index views | Clean after poison | Varies over | Admission filter; answers |
|---|---|---|---|---|---|---|---|
| Zou et al. (2025), USENIX Security | PoisonedRAG black-box (S = Q) and white-box (HotFlip), N = 5 | Contriever (also Contriever-ms, ANCE); dot product | NQ 2,681,468 (+ HotpotQA, MS MARCO) | n.s. in note | No | Separate datasets only | Tested defences: paraphrasing, perplexity, duplicate filtering, more passages; answers yes (ASR) |
| Chen, Wang & Zhang (2026), preprint | Hub–Satellite (own); PoisonedRAG and Topic-FlipRAG adapted to topic level | BGE-base; cosine (App. B) / inner product (Sec. 6.2) | Wikipedia 10K–2M, built separately per size | HNSW; exact vs HNSW for Topic-FlipRAG and own attack; Clean First / Poison First / Incremental (App. D) | No (Incremental adds poison to a benign index; each setting measured once) | Corpus size (cross-sectional) | No admission filter (hubness/in-degree, RAGDefender, perplexity, paraphrasing, reranking); answers yes |
| Xu et al. (2026), preprint | Query-repetition passage inspired by PoisonedRAG | all-MiniLM-L6-v2 (real-text); synthetic vectors | 600 items (poison experiments) | HNSW (Milvus) for recall/latency only | Continuous ingestion inside a fixed 600-item corpus; poison leaves by hiding/expiry, not displacement | Seconds of provisional visibility | Visibility protocol + detector D1 (repetition, neighbour distance); retrieval only |
| Pathak & Sharma (2026, arXiv:2608.16044), preprint | Coordinated embedding-space cones, m = 10, k = 10; HotFlip and fluent realisations | BGE-large; cosine, unit-normalised | Fixed 100,000-document BEIR mix | Live HNSW index (parameters n.s.) | No; "static snapshot" | Nothing over time | Burst and co-retrieval statistics at admission, 1% FPR vs same-topic uploads; answers yes (88% planted) |
| Xian et al. (2025), ICML | Query ⊕ payload (PII, diagnosis, PoisonedRAG passages) | Contriever, SPECTER, MedCPT; FAISS | Medical corpora (≈ 126K, ≈ 301K, ≈ 2M); legal ALQA | n.s. | No | Nothing over time | Query-anchored Mahalanobis, 95th in-sample percentile, no FPR; answers: check note/PDF |
| Kumar & Sahaym (2026), preprint | Released PoisonedRAG NQ ± question prefix | all-MiniLM-L6-v2, k = 10; Contriever re-ranking within 10 candidates | BEIR NQ sub-corpus of 24,295 documents (Section IV-A); medical and legal corpora | No ANN | No | Nothing over time | Query-time filters only (RAGuard, DRS, …); detection metrics |
| Nie et al. (2026), preprint | PoisonedRAG-BB, RAG Paradox, Joint-GCG, CRCP | Contriever / ANCE / DPR (BGE-m3 unclear) | NQ, HotpotQA, MS MARCO (sizes n.s.) | Retriever-only vs chunking + reranking | No | Pipeline stages | None at admission; answers yes |
| Xiang et al. (2026), SaTML | Bounded corruption of retrieved passages | n.s. | Three QA / long-form datasets | Post-retrieval | No | Nothing over time | Isolate-then-aggregate; certified answers |
| **This thesis** | Released PoisonedRAG NQ black-box, 5 per target (+ budgets 1–3, prefix-stripped) | Contriever, unnormalised inner product; BGE-small for consensus only | BEIR NQ 100,000 (10,000 prefix + 90,000 stream) | Exact, incremental HNSW, rebuilt HNSW (s = 0, 45, 90) on the same stream | Yes: 90 batches of 1,000 after injection | Clean arrivals since injection (s = 0–90) | Global Mahalanobis and cohort (primary), anchored Mahalanobis, L2, length (secondary); answers at s = 0, 45, 90 |

Sources for the verified rows: `zou2025.md`, `chen2026.md`, `xu2026.md`, `pathak2026.md`, `xian2025.md`,
`kumar2026.md`, `nie2026.md`, `xiang2026.md` (sections "Overlap" and "Details"); thesis row from protocol §2–§8.

**Rows to add only after a note exists** [NOTE PENDING]: SilentRetrieval, RAG-NAROK, ToxicRAG, Benchmarking paper
(size and competition); Pathak & Sharma arXiv:2606.19692 (inserts under HNSW, defender-side quantities); Black-Hole;
TrustRAG. Keep T1 to ≤ 12 rows; move the rest to text.

Caption guidance: state in the table note that cells come from the papers as read on <date>, that "preprint" means
no publisher page was found, and that n.s. means not stated in the parts read.

---

## Sources still needing a note before citing

From the gap re-check ("What to add to the reference list" and the three tables). The literature agent writes these;
until then they are **[NOTE PENDING]**.

| Work | Identifier (as given in the gap re-check) | Needed for |
|---|---|---|
| SilentRetrieval | arXiv:2605.28074 (KDD '26 per mirror, unverified) | 3.3, T1 |
| ToxicRAG (Lu et al.) | arXiv:2609.11082 | 3.3 |
| RAG-NAROK (Kafi & Khalil) | arXiv:2609.25469 | 3.3, T1 |
| Benchmarking Poisoning Attacks against RAG (Zhang et al.) | arXiv:2505.18543 | 3.3 (topical competition, supports topic stream) |
| Pathak & Sharma, "When Global Gating Is Enough" | arXiv:2606.19692 | 3.4/3.5 |
| Tran et al. survey | arXiv:2608.24977 | 3.3 |
| Xu et al. RAG security taxonomy; Mu et al. review | arXiv:2604.08304; arXiv:2603.21654 | 3.3 ("acknowledged but unmeasured") |
| Elliott & Clark | arXiv:2405.17813 | 3.4 |
| Xiao et al. | arXiv:2407.07871 | 3.4 (what is not tested) |
| FreshDiskANN | arXiv:2105.09613 | 3.4 |
| Morozov & Babenko, ip-NSW | NeurIPS 2018 | 3.4 (inner product on graphs) |
| Black-Hole (Li et al.) | arXiv:2604.05480 | 3.4 |
| Munyampirwa et al. | arXiv:2412.01940 | 3.4 (optional) |
| CamoDocs (Jung et al.) | arXiv:2608.28389; EMNLP 2026 main | 3.2, 3.5 |
| Divide and Doubt (Chen et al.) | arXiv:2609.27090 | 3.2, 3.5 |
| TrustRAG (Zhou et al.) | arXiv:2501.00879 | 3.6 |
| RAGDefender; SeCon-RAG; MEMSAD; Semantic Chameleon; polymorphic sybil benchmark (Lee & Kim) | arXiv:2511.01268; 2510.09710; 2605.03482; 2603.18034; mirror only | 3.5, 3.6 |
| Sung et al. | arXiv:2611.04264 (abstract only, after 25 Oct) | 3.3 (to rule out) |
| Ledoit & Wolf (2003/2004), covariance shrinkage | not yet identified | 2.5, 4.8 |
| OWASP LLM08:2025; BEIR NQ dataset cards; model cards (Contriever, BGE-small, Qwen2.5-7B-Instruct); FAISS documentation and changelog | URLs in proposal [5], [16], [18], [19]; gap re-check | 1.1, 4.3, 4.6, 4.9 (web sources: access date and saved copy) |

APA collisions to resolve when these are added (see `style-guide.md` §3): two "Pathak & Sharma (2026)" → 2026a/b;
"Chen et al. (2026)" for both Chen, Wang & Zhang and Divide and Doubt; "Xu et al. (2026)" for both Bounded
Provisional Visibility and the taxonomy.
