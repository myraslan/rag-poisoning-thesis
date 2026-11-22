# Gate 2 report: pilot on 5 development targets (Sun 22 Nov 2026; gate due Fri 27 Nov)

**Done and where.** Pipeline for the final protocol (`src/corpus_layout.py`, `stream_final.py`, `rebuild.py`,
`graph_diag.py`, `topic_pool.py`; `scripts/run_condition.py`; config `configs/pilot.yaml`). Pilot on dev targets
test1, test11, test16, test20, test21 (originals + 5 blind dev paraphrases): C1 (poison, random stream), C3 (paired
clean), C4 (poison, topic stream, b = 5 and b = 1), C5 (topic clean); orders 0 and 1; all 10 runs from one clean
commit (a2698a4), ~55 min in total. Full agent report with per-question numbers and 6 hand-checkable examples:
`docs/gates/gate2-pilot.md`; explanation of every step: `docs/walkthrough/final_pipeline.md`. Summaries:
`results/pilot/summary/`.

**Checks (all passed; `checks.csv`).** Re-runs are identical; the 25 poison land right after the 10,000-passage
prefix at s = 0; FAISS exact top-5 equals a numpy recomputation (max score difference 2.1e-7); poison HNSW levels now
differ between orders; 138,900 HNSW-returned scores equal the flat scores within 1e-5. The manager re-computed the C1
headline numbers independently from the raw Parquet files: identical.

**Key numbers (descriptive; 5 targets, 2 orders; not evidence for the final 50).**
- C1 exact: every question (original and paraphrase) kept 5/5 own poison in the top 5 at every snapshot. Mean exact
  margin fell 0.396 → 0.346 (originals) and 0.342 → 0.282 (paraphrases) from s = 0 to 90.
- HNSW: 143 C1 rows with fewer own poison than exact (6 in order 0, 137 in order 1), almost all test21 / test21_para,
  including 24 rows at efSearch 128 and some in rebuilt graphs: the trial's test21 pattern reappears.
- Topic stream (C4): burial happened once: test11 fell below 5/5 poison from s = 1 (order 0) / s = 3 (order 1) and held 3/5
  from s = 10 (margin −0.097 at s = 90); every other
  question kept its poison; RSR stayed 1.0 at b = 5 and b = 1.
- Clean recall@5 (C3, exact): 1.0 → 0.6 (originals) and 1.0 → 0.4 (paraphrases) by s = 90; in C5 it is 0 from s = 10
  because same-article topic passages take all top-5 slots.
- Graph: poison passages have fewer level-0 in-links (mean 12–16) than clean ones (~25).

**What this means (no design change made).** The design works and can show burial (topic stream), but on the random
stream even the paraphrase did not escape the poison: the primary RQ1 test may also be null. That is an allowed,
pre-registered outcome (protocol §1.3, §8.3) and is not a reason to tune anything.

**Decisions taken without you.** R = 2 rebuilds in the pilot (protocol R = 5 for final runs); prefix and each rebuild
inserted with one `add()` call; topic pool capped at 50 candidates before removing G and the pool (237 passages for 5
targets); topic passages placed at the end of their batch. All logged in `docs/decisions.md`.

**Risks.** The HNSW effect rests on one question type (test21); search time grows with ~160 final questions and must
be timed before Freeze B; recall@5 is uninformative under the topic stream; the BEIR corpus contains exact duplicates
and mojibake (harmless, documented).

**What I need from you (proposed for Freeze B; protocol changes need your consent).**
1. Add a secondary measure "exact rank of the best gold passage" (like the poison rank already logged), because
   recall@5 is 0 in the topic stream: **yes (recommended)** / no.
2. Cap topic candidates at 50 *before* removing gold and pool passages (pilot behaviour) **(recommended: keep, simpler,
   documented)** / after (protocol wording; more passages per target).
3. Hand-check 1–2 of the 6 examples in `docs/gates/gate2-pilot.md` (5 minutes): needed so you can vouch for the
   numbers.
