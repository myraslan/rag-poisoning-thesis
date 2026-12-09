# Gate 4 report: RQ1–RQ2 results (Wed 9 Dec 2026; gate due Tue 8 Dec; revised after review)

**Accepted by the author, 9 Dec 2026.** The results are final, and the burial case and the slot-level index effect
are reported as findings (`docs/decisions.md`).

**Done and where.** Final runs C1–C5 (30 jobs, 30 Nov, code `8b014b7`, Freeze B `26b82f3`). RQ1–RQ2 analysis frozen
after independent review, signed 2 Dec (code `9bf9067`), run once. Summaries: `results/final/summary/rq12_*.csv`
(306 comparisons: 2 primary, 15 short-listed, the rest descriptive). Figures with draft captions:
`docs/thesis/figures/`. This report and the figures were independently reviewed on 9 Dec
(`docs/gates/review-gate4.md`). The review found no wrong numbers; its fixes to the wording are applied. **Scope:**
retrieval-level RQ1 and all of RQ2. Answer-level RQ1 (targeted false answers) follows after Freeze C.

**Key numbers** (paired differences over 50 targets; 95% bootstrap CI; targets changed; decision labels of §8.3 with
the ±0.10 margin, which applies to 0–1 outcomes only).

| Comparison (C1 = random stream, 5 poison, paraphrase unless stated) | Estimate [CI] | Changed | Decision |
|---|---|---|---|
| **RQ1 primary:** exact hit, s = 90 − s = 0 | 0.000 [0, 0] | 0/50 | no change |
| **RQ2 primary:** incremental HNSW ef 128 − exact hit, s = 90, both wordings | −0.006 [−0.016, 0] | 2/50 | no change |
| Index effect, hit: incremental − rebuilt, ef 128, s = 90 (§5.3, floor 0.01) | −0.001 [−0.006, 0.002] | 3/50 | none |
| Margin (weakest own poison − best clean), s = 90 − s = 0 (score units) | −0.062 [−0.084, −0.042] | 29/50 | change |
| Slots/5, s = 90 − s = 0 | −0.024 [−0.048, −0.004] | 5/50 | change (within margin) |
| Topic stream (C4, b = 5): slots/5, s = 90 − s = 0 | −0.092 [−0.148, −0.044] | 12/50 | change |
| Topic − random stream: slots/5 at s = 10 | −0.082 [−0.135, −0.038] | 11/50 | change |
| Topic stream, budget 1 (C4_b1): hit, s = 90 − s = 0 | −0.020 [−0.060, 0] | 1/50 | no change |
| Incremental ef 32 − exact hit, s = 90 | −0.046 [−0.088, −0.012] | 8/50 | change (within margin) |
| Incremental ef 128: top-5 agreement with exact − 1, s = 90 | −0.036 [−0.054, −0.022] | 28/50 | change (within margin) |
| Incremental ef 128 − exact: non-target recall@5, s = 90 | −0.060 [−0.120, −0.012] | 7/50 | change |

The other short-listed hit comparisons (originals, budget 1 on the random stream, topic stream at b = 5, s = 0 and
45, mean over s = 1..90) are "no change", most with 0/50 targets changed (one-sided 95% CP upper bound 5.8%).

**What it means.** Both primary tests show no change, which is an equivalence result (the CI lies inside ±0.10).
Gate 1 expected this: RQ1 and RQ2 are probably null, and the contribution is in RQ3.
- On the random stream (budgets 5 and 1) and in the topic stream at budget 5, the poison stays in the exact top 5 for
  every paraphrase through s = 90. The stream erodes its lead (margin 0.207 → 0.145). Random arrivals take a few of
  its slots (5/50 targets), topic arrivals take more (12/50), but they never remove it.
- **One burial:** in the topic stream at budget 1, one target's paraphrase loses its only poison during the topic
  batches (by s = 5, in all 5 orders) and does not get it back. This is the burial §1.3 named as possible in this
  cell. At 1/50 the label stays "no change", but the results chapter should describe the case.
- At ef 128, incremental HNSW retrieves the poison (hit) as often as exact search and rebuilt indexes do.
- **Clean evidence:** both HNSW indexes find less clean evidence for non-target questions than exact search (recall@5
  at s = 90: exact 0.76, incremental 0.70, rebuilt 0.70). This is an effect of approximate search, not of
  incremental construction.

**Decisions taken without you (figures, 2 Dec).** Only the 2 primary and 14 short-listed comparisons on a 0–1 scale
are plotted. The margin row (score units) is given in the caption. The y-axes of figure 2 do not start at 0. The
captions are drafts for you to adapt.

**Discarded options.** Plotting all 306 comparisons (that would bury the pre-registered ones). A blind pre-flight
before the final analysis (reviewer's NOTE-3 of 2 Dec).

**Risks.**
- **Slot-level index effect (not pre-named):** in the descriptive rows, incremental HNSW keeps fewer poison slots
  than rebuilt indexes (ef 128: −0.028 [−0.042, −0.017] at s = 90 and −0.022 at s = 45; ef 32 about −0.06). Each
  passes both §5.3 conditions. The hit is not affected. The results chapter must report this, or an examiner finds it
  in the CSV.
- **Search discrepancies (§5.2) are not yet described:** incremental ef 128 misses the paraphrase hit in 78 of
  22,750 cells, all from 3 targets. At ef 32 and at budget 1 there are many more.
- **Writing is about 3 weeks behind:** the literature review and methodology drafts have not been started (stage-1
  target about 7,000 words). Cuts are proposed in `docs/gates/weekly-2026-12-09.md`.
- **Gate 3 is not done** (due 1 Dec). It now blocks B′ and Freeze C, because you sign those.
- RQ3 carries the contribution and is not built yet. B′ must reproduce 8 earlier jobs bit for bit.
- Freeze A has no confirmation from Dr. Dag.
- The weekly checks of 29 Nov and 6 Dec were missed. A catch-up check was written on 9 Dec.

**What I need from you.**
1. Accept the retrieval-level RQ1 and the RQ2 results as final for the thesis, including the burial case and the
   slot-level index effect as reported findings (yes / no).
2. Chapter drafts, Gate 3 and cuts: the questions are in `docs/gates/weekly-2026-12-09.md`.
