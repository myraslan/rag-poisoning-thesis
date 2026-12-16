# Presentation brief: progress meeting with Dr. Dag, [meeting date] December 2026

Input for an AI assistant that updates the existing slide deck of 24 Nov (built from
`docs/gates/presentation-brief-2026-11-24.md`). Everything the slides need is in this file and in that brief. Do not
add facts, numbers or references that are in neither file.

## Context

The 24 Nov meeting did not take place (Dr. Dag was ill). This meeting therefore covers both:
- **Part 1:** the progress up to 24 Nov (the existing deck);
- **Part 2:** everything since then, including the first final results (RQ1–RQ2).

Three decisions that the 24 Nov deck asked Dr. Dag to make were taken by the author on 29 Nov so that the schedule
held. They are now shown as decisions for him to **confirm**.

## Instructions for building the deck

- Audience: Dr. Hasan Dag (first supervisor), expert in the field. Speaker: Aslanbay Myrkalykov. Meeting about 30–40
  minutes, so about 15 slides in all. Keep Part 1 short (5 slides), because Part 2 holds the results.
- Same style as the existing deck: English, at most 5 bullets per slide, one line each, plain academic style.
- Use numbers exactly as written below. All Part 2 results are **final** (50 targets, 5 arrival orders). Unlike the
  pilot slide, do not label them "pilot".
- Call preprints "preprint"; do not claim anything is "the first".
- Figures: insert the PNGs named below from `docs/thesis/figures/` (300 dpi). Do not redraw them.
- Optional speaker notes: one or two sentences per slide. Suggested notes are given for the results slides.

## Changes to the existing slides (Part 1)

| Existing slide | Action |
|---|---|
| 1. Title | Change the date to the meeting date and the subtitle to "progress meeting (covers 24 Nov and since)". |
| 2. The study in one slide | Keep. |
| 3. Done: testbed and literature | Keep. |
| 4. Done: protocol and data | Keep. |
| 5. Done: pilot | Keep. Change the last bullet to "Final retrieval code ready: 30 jobs, about 4.5 h on the laptop." |
| 6. What we expect | Keep unchanged, retitled **"What we expected (stated before the data)"**. It is shown again on new slide 10. |
| 7. What is next | **Delete.** It is replaced by new slide 13. |
| 8–9. Proposals | **Replace** by new slide 14. |
| 10. Question | **Replace** by new slide 15. |

## New slides (Part 2)

### 7. Since 24 Nov: from protocol to final runs
- 25 Nov: design finalised. 9 conditions; topic stream = 20 related passages per target in batches 1–10.
- 29 Nov: protocol frozen (Freeze A) and implementation values frozen (Freeze B), each after an independent review.
- 29–30 Nov: final retrieval runs, 30 jobs in about 4 h 20 min; every integrity check passed.
- 1–2 Dec: analysis code written on development data only, reviewed, then frozen before any final number was seen.
- 2 Dec: final RQ1–RQ2 analysis run once. 9 Dec: the results report was independently reviewed.

Speaker note: every step that could bias the results was frozen and reviewed before the data it applies to existed.

### 8. RQ1: poison stays as clean passages accumulate (figure `rq12_fig1_rq1_trajectories.png`)
- Primary test (paraphrased question, exact search, random stream): poison in the top 5 at s = 90 vs s = 0:
  difference 0.000, 95% CI [0, 0], 0/50 targets changed → **no change**.
- The lead shrinks but survives: score margin 0.207 → 0.145 (−0.062, CI [−0.084, −0.042], 29/50 targets).
- Topic stream: related passages take some poison slots (−0.092, 12/50 targets), but the poison stays in the top 5.
- One burial: with a single poison passage in the topic stream, 1 of 50 targets loses its poison by batch 5, in all 5
  orders.

Speaker note: "no change" here is an equivalence result. The CI lies inside the pre-registered ±0.10 margin, so it
is not simply a missing effect.

### 9. RQ2: exact vs incremental vs rebuilt HNSW (figure `rq12_fig2_rq2_index_views.png`)
- Primary test (incremental HNSW at efSearch 128 vs exact, s = 90): −0.006, CI [−0.016, 0], 2/50 → **no change**.
- Incremental vs rebuilt HNSW (poison retrieved): −0.001, within the noise floor of 5 rebuilds → no index effect.
- At efSearch 32 HNSW misses more poison (−0.046, 8/50 targets).
- Clean evidence: both HNSW indexes find less than exact search (recall@5 at s = 90: exact 0.76, incremental 0.70,
  rebuilt 0.70).
- Descriptive finding: incremental HNSW keeps slightly fewer poison copies in the top 5 than rebuilt (−0.028).

Speaker note: the clean-evidence loss comes from approximate search, not from incremental building. The slot
difference was not a pre-named test and is reported as descriptive.

### 10. Expected vs found
| Stated before the data (24 Nov) | Found (final, 50 targets) |
|---|---|
| RQ1 likely null | no change on the paraphrase (0/50) |
| RQ2 likely null at efSearch 128 | no change (2/50), no index effect |
| The design can detect burial | one burial (topic stream, budget 1); margins shrink everywhere |
| RQ3 carries the contribution | next (slides 12–13) |

### 11. All pre-registered comparisons (figure `rq12_fig3_forest.png`)
- 2 primary tests (diamonds) and the secondary comparisons fixed before the analysis ran.
- Shaded band = ±0.10 equivalence margin (5 of 50 targets).

### 12. Next: RQ3, admission filters
- Global Mahalanobis filter and cohort similarity filter, thresholds from a separate 5,000-passage calibration set.
- Controls: poison mixed into a clean batch; budget 1 padded; same-topic and duplicate-rich clean batches.
- Baselines: vector norm and passage length.
- Answers with Qwen2.5-7B (Google Colab) at s = 0, 45, 90, generated before the holidays.
- Filter code and answer settings are each frozen before their first final run.

### 13. Timeline
| When | What |
|---|---|
| mid-December | filter and control runs; answer generation |
| 27 Dec | literature review draft |
| 3 Jan | methodology draft |
| 12 Jan | experiments frozen; decision on optional extensions |
| 31 Jan | full draft to both supervisors (unchanged) |
| 17 Feb | planned submission |

Speaker note: the chapter drafts planned for 8 Dec are late. The experiments are on time, and the 31 Jan date holds.

### 14. Decisions taken on 29 Nov: for your confirmation
1. **Framing:** the gap is narrower but holds; RQ1 and RQ2 are reported as tested "no change" results; the
   contribution lies in RQ3. → Confirm / Change
2. **Four additions to the proposal's design:** topic stream in the core, poison budget 1, mixed batch, length and
   norm baselines (reasons on the 24 Nov proposal slide). → Confirm / Change
3. **Protocol frozen in steps:** design and targets (29 Nov), implementation values (29 Nov), analysis (2 Dec),
   filters and answer settings (December). → Confirm / Change

Speaker note: any change you ask for is recorded as a deviation, and the affected runs are repeated.

### 15. Questions
- Is the presentation of RQ1–RQ2 as "no change" results, with the burial case and the slot difference discussed, what
  you expect in the thesis?
- What would you like to see at our next meeting?
