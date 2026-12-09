# Independent review: Gate 4 report and RQ1–RQ2 figures (Wed 9 Dec 2026)

**Reviewer:** a fresh agent working read-only. It read only the frozen summaries, opened nothing under
`results/final/raw/`, and did not re-run the analysis.
**Scope:** `docs/gates/gate4-report.md` (first version, commit `883ada7`), `docs/thesis/figures/` and its README,
`scripts/plot_rq12.py`.
**Verdict:** accept after fixes. Every number is correct, and the figures reproduce pixel for pixel from the frozen
summaries. The fixes are to the interpretation.

The manager re-checked MAJOR-1, MAJOR-3 and MAJOR-4 against `rq12_comparisons.csv` and `rq12_trajectories.csv`
before applying the fixes. All three are confirmed.

| id | Finding | Response |
|---|---|---|
| MAJOR-1 | "The poison never leaves the exact top 5 for any paraphrase" is false for C4_b1. One target loses its only poison by s = 5, in all 5 orders (hit 0.988 at s = 2, 0.98 from s = 5). This is the one exact-search burial, and the "no change" label hides it | **Fixed:** the claim is limited to C1, C2_b1 and C4_b5, and the burial is described and added to the table |
| MAJOR-2 | Figure 1 caption: "mean margin above 0, so the hit rate does not change" does not follow | **Fixed:** the caption now says the poison stays in the top 5 per target except for the one burial |
| MAJOR-3 | The recall@5 loss was attributed to incremental HNSW. Rebuilt ef 128 loses the same amount (0.703 vs 0.700; incremental − rebuilt −0.003 [−0.034, 0.029], no change) | **Fixed** in the report and in the figure 2 caption: the loss comes from approximate search |
| MAJOR-4 | "Keeps the poison as well as exact and rebuilt" holds for the hit only. On slots/5 (descriptive rows), incremental − rebuilt meets the §5.3 rule: ef 128 −0.028 [−0.042, −0.017] at s = 90 and −0.022 at s = 45; ef 32 about −0.06 | **Fixed:** the claim is limited to the hit at ef 128, and the slot-level index effect is listed as a risk the results chapter must report |
| MINOR-1 | Two short-listed rows were missing (C1 slots/5 −0.024, 5/50; agreement −0.036, 28/50) | **Fixed:** both added to the table |
| MINOR-2 | The margin row (score units) sat under the ±0.10 header | **Fixed:** the header says the margin applies to 0–1 outcomes only, and the row is marked "score units" |
| MINOR-3 | The CP bound for degenerate rows, the label definitions and the §5.3 floor were not stated | **Fixed:** all three added (report and figure 3 caption) |
| MINOR-4 | RQ1 includes targeted false answers, which come after Freeze C | **Fixed:** the scope is stated, and question 1 is reworded |
| MINOR-5 | Risks missing: the slot-level index effect, the burial, the §5.2 discrepancies, the missed weekly checks | **Fixed:** all four added |
| MINOR-6 | The README's "16 cm wide" is true only for figure 3 | **Fixed** in the README (actual widths given). The figures are not regenerated |
| MINOR-7 | Labels left out the condition and the wording | **Fixed:** report rows and figure 3 caption |
| NOTE-1 | The short list calls `…hit.mean1-90-s0` "mean exposure", but the id is the hit row | For the author when writing the chapter. The accepted id is plotted |
| NOTE-2 | Figure 1: the burial cannot be seen on the count axis; the shading starts at s = 1 | Fixed in the caption. The figure is unchanged |
| NOTE-3 | Figure 2: the exact line is hidden under ef 128 up to s ≈ 27; the y-label says "targets" for a share | Fixed in the caption. Redrawing is left until the thesis figures are finalised |
| NOTE-4 | The gate 1 quotation was not verbatim; "null" undersells an equivalence result | **Fixed** |
| NOTE-5 | `plot_rq12.py` hard-codes "/50" | No change (n = 50 in every row) |

**What the reviewer verified as correct:**
- The SHA-256 of the four summary CSVs equals `rq12.run.json`.
- All report numbers and means are correct.
- The forest plot contains exactly 2 primary + 14 short-listed rows, all values correct.
- Spot checks of figures 1 and 2, including all 12 rebuilt circles, match the CSVs.
- `plot_rq12.py` reads only the summaries, and its output is pixel-identical to the committed PNGs.
