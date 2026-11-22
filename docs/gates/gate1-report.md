# Gate 1 report (Sun 22 Nov 2026; gate on Tue 24 Nov)

**Done and where** (branch `gate1-protocol`; main untouched)
- Protocol v3, `docs/protocol.md`: three freezes (A 24 Nov; B before any final-target run; C before answer generation),
  conditions C1–C14, decision rules, implementation spec (§11). Your decisions of 22 Nov are recorded as
  [DECIDED 22 Nov]; only the GPU question is open.
- Independent review `docs/gates/review-gate1.md`: "freeze after fixes"; 3 blockers, 9 majors, all fixed or decided
  (`review-gate1-response.md`).
- Manifest `manifest/`: 50 final targets after your check rules (3 rejected → reserves test106, test94, test291),
  50 non-targets; `paraphrases.csv` (blind drafts) waiting for your check.
- Literature: 16 verified notes (`docs/literature/`), PDFs in `sources/`; gap re-check and old review draft stored in
  `docs/`; nested-size-sweep caveat and the adjusted gap statement added to protocol §1.3.
- Brief translated (`docs/orchestrator-brief.md`); all docs now in English. Trial re-run raw files deleted (~650 MB).

**Key numbers**
- 73 of 90 PoisonedRAG records eligible; gold prefix 130 passages.
- Poison is half as long as clean passages (median 49 vs 94 tokens).
- FAISS HNSW levels depend only on insertion position, so in the trial the poison had identical levels in all
  seeds; the protocol now seeds the level generator per order.

**Decisions taken without you**
- Pilot targets test1, 11, 16, 20, 21, no filters.
- Query-anchored Mahalanobis removed from the primary family (near-oracle).
- Padded budgets, topic × b=1 and mixed batch under HNSW added.
- Two-sided L2 baseline.
- Chen et al. wording corrected.

**Discarded**
- Upper-only L2.
- R = 2 rebuilds.
- Contriever-neighbour topic pool.
- Same-topic calibration inside the random 5,000.

**Risks**
- Pilot by 27 Nov leaves 3–4 days for code.
- About 10 h of laptop compute (every job < 3 h).
- RQ1 on paraphrases may still be null.
- Answers need an external GPU.

**What I need from you (before 24 Nov)**
1. Check the 50 targets (`manifest/target_check.csv`, rules R1–R4 in protocol §2.3) and the 50 paraphrases
   (`manifest/paraphrases.csv`): accept / edit / reject.
2. GPU for Qwen-7B: free Colab (T4, slow, session limits) / Colab Pro (paid; I estimate cost first) / other.
3. Citation style: APA author–year (Prof. Iliev's slides) or numeric as in the proposal. Recommended: APA.
4. After the meeting: Dr. Dag's answers on Tier 2, AI use, target venue.
