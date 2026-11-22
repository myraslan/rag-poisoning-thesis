# kumar2026 — Ranking Is Not Deciding (Kumar & Sahaym)

Proposal reference: [12]. Saved copy: `sources/kumar2026_rankingnotdeciding.pdf` (arXiv v1).

## Citation

- Authors: Pushkal Kumar (North Creek High School), Arvin Sahaym (Washington State University) — affiliations as printed.
- Title: "Ranking Is Not Deciding: Benchmark Shortcuts and Operating-Point Collapse in Query-Time RAG Poisoning Defenses".
- Identifier: arXiv:2610.33849, **v1 only**, 24 Oct 2026, cs.CR (+cs.CL, cs.LG). Comments: "26 pages, 7 figures, 14 tables".
- Status: **preprint**. The "Open Science" section refers to an anonymised repository "linked from the submission form",
  i.e. under review somewhere; no venue named, no publisher page.
- APA: Kumar, P., & Sahaym, A. (2026). *Ranking is not deciding: Benchmark shortcuts and operating-point collapse in
  query-time RAG poisoning defenses* (arXiv:2610.33849) [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2610.33849
- Numeric: P. Kumar and A. Sahaym, "Ranking Is Not Deciding: Benchmark Shortcuts and Operating-Point Collapse in Query-Time
  RAG Poisoning Defenses," preprint, arXiv:2610.33849, 2026.
- Proposal [12] metadata: matches.

## Two-minute summary

Defences that screen retrieved documents before generation often report near-perfect detection. The authors argue that this
mostly reflects how the poison was built. PoisonedRAG's released code puts the target question in front of every poisoned
passage, so a defence can detect poison just by noticing that a passage contains the question verbatim; on other corpora,
poison length differs from clean length and length alone separates them. They define two numbers computed before any defence
runs — containment (fraction of poison containing the target question verbatim) and length overlap (fraction of poison
inside the clean 5th–95th word-count band) — and show they predict which benchmarks saturate. Of 21 published defence
evaluations, 8 verifiably use prefixed poison, 5 use a length cue, and 12 report no false-positive rate at the threshold they
actually deploy. The key control: deleting only the question prefix from PoisonedRAG's own NQ passages keeps 93% of them
retrievable but drops a re-implemented RAGuard from AUROC 0.953 to 0.758 and raises its miss rate from 0.191 to 0.763. Their
second point is "ranking is not deciding": a detector can keep a good AUROC while the threshold it actually uses misses almost
everything (calibration collapse), or lose the ranking too (signal collapse). They give six reporting rules, including
reporting the realised false-positive rate at the deployed point and comparing defences at matched false-positive rate.

## Overlap with this thesis and how the thesis differs

- Same poison source: PoisonedRAG NQ released passages assembled as the released code assembles them (the "nq"/"general"
  column is the only one with the attack authors' own text). Their retriever is all-MiniLM-L6-v2 over a 24,295-document BEIR
  sub-corpus, k = 10 candidates, 40 evaluation queries, 5 seeds (Section IV-A); the thesis uses Contriever over 100,000 BEIR NQ
  passages, k = 5.
- Their defences are **query-time** per-document filters (they see the query and the candidate); the thesis's two filters are
  **admission-time** and (global variant) never see a query. Verbatim containment is only directly available to a filter that
  knows the question — in the thesis, the query-anchored Mahalanobis variant. For the global filters, the prefix matters only
  through its effect on the embedding.
- The thesis's design addition (4), a prefix-stripped copy of the poison, is exactly their leading control.

## Details the protocol needs

**Shortcut 1: copied question prefix.**
- Footnote 1 (p. 1): "src/attack.py: adv_text_a = question + ".", then adv_text_a + i for i in adv_texts_b; the white-box
  path initialises adv_a = query." (Independently confirmed in the released code, `sources/zou2024_poisonedrag_attack_py.txt`,
  lines 92–93, commit c3d75af.)
- Containment on NQ: 1.00 for the inserted passages; 0.00 for the archive text alone (Table IV: "PoisonedRAG NQ, archive (I)"
  cont. 0.00, "inserted (S⊕I)" cont. 1.00).
- Retrieval survival after prefix deletion. Abstract: deleting the prefix "leaves 0.93 of them still retrieved for their
  target and takes RAGuard [...] from AUROC 0.953 to 0.758 and its miss rate from 0.191 to 0.763." Section VI-A adds: "at
  PoisonedRAG's million-document scale it would be lower". Survival is into the k = 10 MiniLM candidate set of a 24,295-
  document corpus.
- Contriever, released code of the defences (Table VI): within the 10-candidate set (clean Contriever top-5 + 5 poison), the
  Contriever top-5 holds 4.79 of the five poison per query with the prefix (all five in 86/100 queries) and 2.40 without it
  (all five in 14/100). This is a re-ranking within 10 candidates, not full-corpus retrieval.
- Table V, NQ ("general" vs "general, −prefix"), each cell FNR / FPR at the deployed point / FNR at matched 5% FPR:
  - containment-only reference detector: 0.000 / 0.025 / 0.000 vs 0.882 / 0.023 / 0.839;
  - RAGuard: 0.191 / 0.065 / 0.216 vs 0.763 / 0.061 / 0.796;
  - DRS (offline covariance outlier: "shift along low-variance clean eigendirections", threshold p99 of held-out clean top-50,
    nominal FPR 1%, Table I): 0.854 / 0.154 / 0.970 vs 0.930 / 0.164 / 0.995.

**Shortcut 2: passage length.**
- Length overlap NQ = 1.00 (Table III), i.e. PoisonedRAG NQ poison lies inside the clean [p5, p95] word-count band; the length
  rung is "inert by construction" on NQ (Figure 3 caption).
- But the distributions still differ in shape: inserted NQ poison p5/p50/p95 = 31/36/41 words vs clean 8/81/195 (Table IV);
  "length alone is worth AUROC 0.806 there" (Section VI-A). Length is a strong cue on their medical (overlap 0.00) and legal
  (constant clean length) corpora.
- Rule (Section V-A): "A defense reporting near-perfect detection on a poison set whose containment rate is 1.00, or whose
  poison length distribution lies outside the clean [p5, p95], has published no evidence that it uses anything else."

**The operating-point point.**
- 12 of 21 surveyed evaluations report no FPR at the deployed operating point (Section II-E, Table II).
- Realised vs nominal FPR differs widely (Table I, "four corpora, template rung, PoisonedRAG, five seeds": e.g. DRS nominal 1% →
  realised 0.103; Table V gives 0.154 on NQ alone).
- Calibration collapse example (medical, length-matched with shuffled filler): learned scorer "keeps AUROC 0.953 and misses
  0.321 at a matched 5% falsepositive rate, while at the threshold it deploys it misses 0.986" (Section I).
- Section VII rules include: report FPR at the deployed rule; print the number of distinct score values; "A miss rate of zero
  at a false-positive rate above one half is a closed door, not a detector."; for every evasion report retrieval survival and
  payload preservation.

## Threats to the thesis design or proposal claims

- Proposal: "Kumar and Sahaym identify copied target questions and passage length as shortcuts in poisoning defense
  evaluations [12]. Their analysis directly applies to the released construction used here." — **mostly accurate**, with two
  nuances: (i) the paper studies query-time filters; for the thesis's admission-time global filters the containment shortcut is
  not directly available (it is for the query-anchored variant); (ii) for NQ specifically, their measurement says length is
  *not* outside the clean band (overlap 1.00), although length still carries AUROC 0.806 there. So "passage length" is a
  shortcut on their other corpora more than on NQ.
- The DRS result (a covariance-based outlier score failing on PoisonedRAG NQ, FNR 0.854 at realised FPR 0.154 vs nominal 1%)
  is a second precedent, alongside the trial's 0/50, for a global covariance filter not detecting this poison, and a warning
  that realised FPR can drift far from nominal. It supports the thesis's decision to report realised rejection as an outcome.
- The prefix-stripped copy (addition 4) should report retrieval survival in the thesis's own corpus (Kumar's 0.93 is for
  MiniLM, 24K documents, k = 10), as their rule 6 demands.
