# Figures

Made by `python -m scripts.plot_rq12`. The script reads only the frozen RQ1–RQ2 summaries
(`results/final/summary/rq12_*.csv`, analysis freeze of 2 Dec, code `9bf9067`) and computes nothing new. Each figure
is 16 cm wide and comes as a 300 dpi PNG (for Word) and a PDF.

The captions below are drafts. The author adapts them to the thesis text and style. Values are means over 50 targets
(or 50 non-targets) of the per-target mean over 5 arrival orders.

## rq12_fig1_rq1_trajectories

**Poison stays in the exact top 5 as clean passages accumulate.**
- Top row: mean number of a target's own poison passages in the exact-search top 5.
- Bottom row: score margin, i.e. the weakest admitted own poison minus the best clean passage.
- Columns: paraphrased questions (left) and original questions (right).
- Colour shows the stream (blue random, orange topic-focused); line style shows the budget (solid 5 poison, dashed 1).
- The shaded band marks batches 1–10, which carry the topic passages in the topic stream.

The margin shrinks throughout. In the topic stream it drops mostly in batches 1–10. It stays above 0 on average, so
the hit rate does not change (Figure 3).

## rq12_fig2_rq2_index_views

**Incremental HNSW keeps the poison but loses clean evidence (random stream, 5 poison, C1).**
- Left: share of targets (both wordings) with at least one own poison in the top 5.
- Right: recall@5 of the gold passage for the 50 non-target questions.
- Lines: exact search and incremental HNSW at efSearch 128 and 32.
- Open circles: mean of 5 rebuilt HNSW indexes at s = 0, 45 and 90.

Note that the y-axes do not start at 0.

## rq12_fig3_forest

**Pre-registered RQ1–RQ2 comparisons.**
- Paired differences with 95% percentile bootstrap CIs (10,000 resamples over targets, seed 20261124).
- Diamonds: the two primary tests (§8.2). The other rows are the 14 secondary comparisons on 0–1 scales from the
  short list the author accepted on 2 Dec.
- The shaded band is the ±0.10 equivalence margin of §8.3.
- Right-hand columns: estimate [CI], number of units that changed, and the §8.3 decision.
- The 15th short-list row is on another scale (score units), so it is not plotted: margin s=90 − s=0, paraphrases,
  C1: −0.062 [−0.084, −0.042], 29/50 changed.
