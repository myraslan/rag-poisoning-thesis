# Figures

Made by `python -m scripts.plot_rq12`. The script reads only the frozen RQ1–RQ2 summaries
(`results/final/summary/rq12_*.csv`, analysis freeze of 2 Dec, code `9bf9067`). It computes nothing new apart from
one rescale (slots × 5 = count). Each figure comes as a 300 dpi PNG (for Word) and a PDF. Because of the legends,
the widths are 17.2 cm (figure 1), 15.4 cm (figure 2) and 16.0 cm (figure 3); scale them to the text width in Word.
Independently reviewed 9 Dec (`docs/gates/review-gate4.md`): all plotted values match the CSVs.

The captions below are drafts. The author adapts them to the thesis text and style. Values are means over 50 targets
(or 50 non-targets) of the per-target mean over 5 arrival orders.

## rq12_fig1_rq1_trajectories

**The poison's lead shrinks as clean passages accumulate (exact search).**
- Top row: mean number of a target's own poison passages in the exact-search top 5 (figure 3 uses the same quantity
  divided by 5, "slots/5").
- Bottom row: score margin, i.e. the weakest admitted own poison minus the best clean passage.
- Columns: paraphrased questions (left) and original questions (right).
- Colour shows the stream (blue random, orange topic-focused); line style shows the budget (solid 5 poison, dashed 1).
- The shaded band marks batches 1–10, which carry the topic passages in the topic stream.

The margin shrinks throughout. In the topic stream it drops mostly in batches 1–10. The mean margin stays above 0.
Per target, the poison stays in the top 5 in every cell except one: in the topic stream at budget 1, one target's
paraphrase loses its only poison by s = 5 (figure 3). At this scale that loss (1.00 → 0.98) cannot be seen.

## rq12_fig2_rq2_index_views

**Both HNSW indexes keep the poison, and both lose some clean evidence (random stream, 5 poison, C1).**
- Left: share of targets (both wordings) with at least one own poison in the top 5. The axis label says "targets",
  but the values are shares.
- Right: recall@5 of the gold passage for the 50 non-target questions.
- Lines: exact search and incremental HNSW at efSearch 128 and 32. Up to about s = 27 the exact line (1.0) lies
  under the incremental ef 128 line.
- Open circles: mean of 5 rebuilt HNSW indexes at s = 0, 45 and 90.

At ef 128, incremental and rebuilt indexes lose the same clean evidence (recall@5 at s = 90: exact 0.76, incremental
0.70, rebuilt 0.70). The loss comes from approximate search, not from incremental construction. Note that the y-axes
do not start at 0.

## rq12_fig3_forest

**Pre-registered RQ1–RQ2 comparisons.**
- Paired differences with 95% percentile bootstrap CIs (10,000 resamples over targets, seed 20261124).
- Diamonds: the two primary tests (§8.2). The other rows are the 14 secondary comparisons on 0–1 scales from the
  short list the author accepted on 2 Dec. RQ1 rows without a prefix are C1 (random stream, 5 poison).
- The shaded band is the ±0.10 equivalence margin of §8.3.
- Right-hand columns: estimate [CI], number of units that changed, and the decision.
- Decisions:
  - "no change": the CI lies inside ±0.10.
  - "change": the CI excludes 0.
  - "change (within margin)": the CI excludes 0 but lies inside ±0.10 (`docs/decisions.md`, 1 Dec).
- Rows with 0/50 changed have a degenerate CI [0, 0]; their one-sided 95% Clopper-Pearson upper bound on the share of
  targets that change is 5.8%.
- The last row applies the §5.3 index-effect rule. The noise floor is 0.01, and the rule is not met.
- The 15th short-list row is in score units, so it is not plotted and the ±0.10 margin does not apply. It is the
  margin, s=90 − s=0, paraphrases, C1: −0.062 [−0.084, −0.042], 29/50 changed, "change".
