# Gate 4 report: RQ1–RQ2 results (Wed 9 Dec 2026; gate due Tue 8 Dec)

**Done and where.** Final runs C1–C5 (30 jobs, 30 Nov, code `8b014b7`, Freeze B `26b82f3`). RQ1–RQ2 analysis frozen
after independent review (`docs/gates/review-analysis-rq12.md`), signed 2 Dec (code `9bf9067`), run once on the final
outputs. Summaries: `results/final/summary/rq12_*.csv` (306 comparisons: 2 primary, 15 short-listed, the rest
descriptive). Figures with draft captions: `docs/thesis/figures/` (trajectories, index views, forest plot), made from
the frozen summaries only. Numbers below are copied from `rq12_comparisons.csv` and checked against the forest plot.

**Key numbers** (paired differences over 50 targets, 95% bootstrap CI, targets changed; ±0.10 equivalence margin, §8.3).

| Comparison (C1 = random stream, 5 poison) | Estimate [CI] | Changed | Decision |
|---|---|---|---|
| **RQ1 primary:** paraphrase exact hit, s = 90 − s = 0 | 0.000 [0, 0] | 0/50 | no change |
| **RQ2 primary:** incremental HNSW ef 128 − exact hit, s = 90 | −0.006 [−0.016, 0] | 2/50 | no change |
| Index effect: incremental − rebuilt (§5.3, floor 0.01) | −0.001 [−0.006, 0.002] | 3/50 | none |
| Margin (weakest own poison − best clean), paraphrase | −0.062 [−0.084, −0.042] | 29/50 | change |
| Topic stream (C4, b = 5): paraphrase poison slots/5 | −0.092 [−0.148, −0.044] | 12/50 | change |
| Topic − random stream: slots/5 at s = 10 | −0.082 [−0.135, −0.038] | 11/50 | change |
| Incremental ef 32 − exact hit, s = 90 | −0.046 [−0.088, −0.012] | 8/50 | change (within margin) |
| Incremental ef 128 − exact: non-target recall@5 | −0.060 [−0.120, −0.012] | 7/50 | change |

All other short-listed hit comparisons (originals, budget 1, topic stream, s = 0 and 45, mean over s = 1..90) are
"no change".

**What it means.** Both primary tests are null, as expected at gate 1 ("RQ1 and RQ2 are probably null; the
contribution is in RQ3"). Over 90 batches of clean arrivals the poison never leaves the exact top 5 for any
paraphrase. The stream erodes the poison's lead (margin 0.207 → 0.145), and topic-focused arrivals take some of its
slots, but neither removes it. Incremental HNSW keeps the poison as well as exact search and rebuilt graphs do. It
loses clean evidence for non-target questions (recall@5 0.76 → 0.70).

**Tier 2.** Nothing to recommend: you dropped it on 25 Nov (`docs/deviations.md`).

**Decisions taken without you (figures, 2 Dec).** Only the 2 primary and 14 short-listed comparisons on a 0–1 scale
are plotted. The 15th (margin, score units) is given in the caption. The y-axes of figure 2 do not start at 0. The
captions are drafts for you to adapt.

**Discarded options.** Plotting all 306 comparisons (that would bury the pre-registered ones). A blind pre-flight
before the final analysis (reviewer's NOTE-3; the stop-and-deviate rule was kept instead).

**Risks.**
- Your chapter drafts (literature review + methodology, about 7,000 words) are not in the repo. Gate 4 is incomplete
  without them, and the plan adds the results chapter and the introduction in week 8.
- The thesis's contribution now rests on RQ3. Filters, calibration and the mixed batch are not built yet (week 6).
  B′ must reproduce eight earlier jobs bit for bit, or C1–C5 runs are repeated.
- Freeze A still has no confirmation from Dr. Dag. A late change from him is a deviation and may mean re-running jobs.
- The figures and this report have not been independently reviewed. The analysis code has been.
- Gate 3 (pipeline explained without notes, 1 Dec) is not recorded as done.

**What I need from you.**
1. Chapter drafts. (a) They exist: tell me where, and I add them under `docs/thesis/`. (b) In progress: give a new
   date (I suggest Sun 13 Dec for the literature review; the methodology follows in week 6, "Update Methodology").
2. Gate 3. (a) Done: I record it. (b) Not yet: do it this week, before B′, using
   `docs/walkthrough/final_pipeline.md`. (c) Raise it with Dr. Dag at the next meeting.
3. Independent review of the figures and this report. (a) Yes: a fresh reviewer re-checks every number and figure
   against the frozen CSVs. (b) No: the numbers come straight from the CSV and I checked them.
4. Accept the RQ1–RQ2 results as final for the thesis (yes / no). If yes, I start week 6 (filters, calibration
   sets, B′).
