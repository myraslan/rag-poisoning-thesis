# Presentation brief: meeting with Dr. Dag, Tue 24 Nov 2026

Input for an AI assistant that builds the slide deck. Everything the slides need is in this file; do not add facts,
numbers or references that are not here.

## Instructions for building the deck

- Audience: Dr. Hasan Dag (first supervisor), expert in the field. Speaker: Aslanbay Myrkalykov (MSc Computer Science,
  Big Data & AI, SRH Berlin). Meeting length about 30 minutes, so 9–10 slides.
- Thesis title: **Poison Persistence in Continuously Updated RAG**.
- Language: English, short bullets (at most 5 per slide, one line each). Plain academic style, no stock images.
- Use numbers exactly as written below. Results from the pilot are descriptive (5 development targets), so label
  them "pilot" on the slide.
- Call preprints "preprint"; do not claim anything is "the first".
- The last slides are proposals for Dr. Dag to accept or decline. Show each as: proposal → why → "Accept / Decline".
- Optional speaker notes: one or two sentences per slide.

## Slide plan

### 1. Title
Poison Persistence in Continuously Updated RAG · progress meeting · 24 Nov 2026 · supervisors: Dr. Hasan Dag,
Prof. Dr. Alexander Iliev.

### 2. The study in one slide (reminder)
- Question: once poisoned passages are in a vector store, does the steady arrival of clean passages push them out?
- One injection of targeted poison (PoisonedRAG, NQ), then 90 clean batches of 1,000 passages.
- RQ1: poison retrieval, score margins and false answers over time.
- RQ2: exact search vs incremental HNSW vs rebuilt HNSW on the same corpus.
- RQ3: two admission filters (global Mahalanobis, cohort similarity): protection vs cost to clean data.

### 3. Done: testbed and literature
- The October trial was rebuilt in a clean repository and reproduces bit for bit (same embeddings, same outputs).
- Two trial claims were corrected: HNSW misses do not all disappear at higher efSearch, and the trial's seeds never
  changed the poison's HNSW levels (now fixed).
- Literature re-checked (16 and 22 Nov), 35+ papers verified: the gap is narrower than in the proposal but still holds.

### 4. Done: protocol and data
- Full experimental protocol written and independently reviewed (3 critical and 9 major issues found and fixed).
- 50 held-out targets drawn by fixed seed from 73 eligible PoisonedRAG records; 6 replaced in fixed reserve order
  after a written quality check; 250 poison passages.
- One paraphrase per target (the primary RQ1 outcome); 50 non-target questions for clean utility.
- The design follows the proposal, with four additions that make a null result interpretable and the filter
  comparison fair (proposal 2 on slide 8).

### 5. Done: pilot on 5 development targets (not the final 50)
- Full pipeline ran; all correctness checks passed and an independent review reproduced the numbers.
- Random stream: every question kept 5/5 poison in the top 5, paraphrases included; the mean score margin shrank
  (0.396 → 0.346 originals, 0.342 → 0.282 paraphrases) but stayed positive.
- Topic-focused stream: one target was buried (3/5 poison left, margin −0.097), so the design can detect burial.
- HNSW losses concentrate on one question (test21), as in the trial, even at efSearch 128.
- Final retrieval code ready: 30 jobs, about 4.5 h on the laptop; starts after the protocol freeze.

### 6. What we expect
- RQ1 is likely null on the original questions: each poison passage starts with the question itself.
- RQ2 is likely null at efSearch 128.
- The design makes a null result informative: paraphrases, poison budget 1, topic stream, continuous measures,
  and a pre-registered "no change" rule (equivalence bound 0.10 = 5 of 50 targets).
- RQ3 carries the contribution.

### 7. What is next
| When | What |
|---|---|
| After this meeting | Protocol frozen (Freeze A) |
| by 30 Nov | Implementation values fixed (Freeze B); main retrieval runs for RQ1–RQ2 |
| 8 Dec | RQ1–RQ2 results; literature review and methodology drafts (about 7,000 words) |
| 9 Dec – 12 Jan | Filter calibration, filters and controls (RQ3); answer generation (Qwen2.5-7B, Google Colab) |
| 12 Jan | Experiments frozen; decision on optional extensions |
| 31 Jan | Full draft to both supervisors |
| 17 Feb | Planned submission |

### 8. Proposals for your decision (1/2)
1. **Framing.** The gap is narrower but holds (one fixed poison set followed through clean growth in one index, exact
   vs incremental vs rebuilt HNSW, filters compared head to head). RQ1 and RQ2 are likely null and are reported as
   tested "no change" results. The contribution lies in RQ3. → Accept / Decline
2. **Four additions to the proposal's design.** → Accept / Decline
   - Topic-focused clean stream moves from optional (development cases) to the core: 20 related passages per final
     target right after the injection. Why: in the pilot only this stream buried poison.
   - Poison budget 1 next to the planned 5 per target. Why: with 5 copies all 5 must be pushed out, so burial is
     nearly impossible; 1 copy also gives the cohort filter no sibling.
   - Poison mixed into a normal clean batch, as a control. Why: an all-poison batch favours the cohort filter.
   - Length-only and vector-norm baselines for the filters. Why: poison is about half as long as clean text, a known
     shortcut (Kumar & Sahaym); a useful filter must beat these.

### 9. Proposals for your decision (2/2)
3. **Protocol frozen in three steps:** design and targets today; implementation values before the main runs (by
   30 Nov); answer-generation settings before the first generation (about 14 Dec). → Accept / Decline

### 10. Question
- What would you like to see at our next meeting?
