# Response to the gate-1 review (`review-gate1.md`), 22 Nov 2026

Manager's response, finding by finding. "Fixed" = changed in protocol v2 (`docs/protocol.md`). "Author" = needs the
author's decision at gate 1.

| Finding | Response | Where |
|---|---|---|
| B1 decision rules incomplete | Fixed: one primary test for RQ1 and RQ2, a two-test Holm family for RQ3; RQ1 comparator = s=0; rebuild noise floor defined (95th pct of pairwise rebuild differences) and R = 5 for all orders proposed; "useful protection" defined. Margin values: **author** | §5.3, §8.2, §8.3 |
| B2 hygiene vs design | Fixed: hygiene text now separates target identity (allowed, listed) from outcomes (never before Freeze B); anchored M taken out of the primary family, cost reported over all and in-scope arrivals | §6.1, §6.3, §10 |
| B3 target set not freezable | Fixed: written rejection criteria R1–R4, reserve rule. Pre-screen flags test294, test282, test387 for the author. Note: the reviewer's reading of test294 is partly wrong (gold passage: oldest *inaugurated* = Trump, oldest *elected* = Reagan), but test294 is still outdated (Biden 2020, Trump 2024) → R3 | §2.3 |
| M1 Chen overclaim | Agreed and fixed in meeting notes, `docs/literature/chen2026.md`, `docs/literature/README.md`: they test Poison First insertion, measured once at the final size | meeting notes, lit notes |
| M2 RQ3 batch confounds | Fixed: mixed batch (C9) now under HNSW and part of the "useful protection" rule; padded-budget control (constant batch 250); cohort-neighbour composition logged (shared template) | §4.3, §4.4, §6.1, §8.3 |
| M3 RQ1 primary where null predicted | Partly: primary stays the paraphrase (plan addition 1); topic × b=1 cell added; dev topic passages excluded from final runs; topic pool extension (BM25) and answers on the topic stream: **author** | §4.2, §4.4, §8.1 |
| M4 answer references | Fixed: alias rules and author additions before Freeze C; generic non-target aliases reviewed; labelling rule written on dev answers and must cover F1 | §8.1 |
| M5 paraphrase provenance | Agreed: first draft saw gold passages. Provenance corrected in the AI log and protocol; a blind redraft (question + answer only) was produced; which to use: **author** | §2.5 |
| M6 secondary cohort calibration not buildable | Fixed: separate same-topic calibration pool of 500 articles | §2.6 step 7, §6.4 |
| M7 precision at n = 50 | Fixed: Clopper-Pearson bound for the degenerate case; answer equivalence declared unreachable unless few discordant; single clean sample stated as a limitation | §8.2, §8.3 |
| M8 feasibility, free parameters | Fixed: three dated freezes (A/B/C); pilot reduced to C1/C3 (+C4) without filters, as the plan schedules filters in week 6 | §0, §10 |
| M9 20 under-specified points | Fixed: §11 gives a value or rule for each of the 20 points | §11 |
| m1 "population Xian describes" | Fixed ("our operationalisation") | §6.3 |
| m2 DRS is query-time | Fixed in meeting notes and §1.3 | |
| m3 E4/E5 wording | Fixed | §2.2 |
| m4 "11 CSVs" | Fixed (10) in `docs/walkthrough/manifest.md` | |
| m5 provenance of seeds | Stated honestly; configs committed before runs from now on | §2.2 |
| m6 length info seen | Stated | §2.2, §6.6 |
| m7 C13 interaction | Stated | §4.4 |
| m8 compute ×1.5, output volume | Fixed (×1.5; Parquet, ≈ 4 M rows) | §9, §10 |
