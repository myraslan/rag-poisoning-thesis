# Handoff: start here in a new chat

Last updated: Wed 16 Dec 2026 (week 7 of 15). For a new Claude Code session acting as project manager.

## 1. Instructions (read first)

- **The brief:** `docs/orchestrator-brief.md` — full English translation of the author's orchestrator brief (roles,
  scope, rules, gates, report format). Claude = project manager; reports to the author in English, ≤ 1 page.
- **The plan:** `docs/thesis-plan.pdf` (weekly plan, 16 Nov 2026). Plan wins over the brief. Dates revised by the
  author on 9 Dec: see section 4.
- **The experiment design:** `docs/protocol.md` (v4 of 25 Nov; **Freeze A signed by the author 29 Nov**, Dr. Dag's
  confirmation pending). The protocol is frozen: do not edit it, not even whitespace; every change is an entry in
  `docs/deviations.md`.
- **Standing decisions by the author:**
  - APA citations.
  - AI use is settled by the author: do not raise it with the supervisors, and keep no AI-usage log.
  - No progress e-mails to Dr. Dag (bi-weekly meetings instead); draft one only on request.
  - Answers are generated on Google Colab.
  - The author writes the first draft of every thesis chapter; agents make outlines only.
  - **No cuts (9 Dec):** the full design stays, including C11, both control types and the topic stream in the answer
    stage.
  - **The 31 Jan full draft date does not move (9 Dec).**
- **Logs to keep updated:**
  - `docs/gates/progress-log.md`: what happened, dated.
  - `docs/decisions.md`: technical choices.
  - `docs/deviations.md`: every change to proposal, plan or protocol.
  - `docs/gates/weekly-*.md`: Sunday checks against the plan.
- **The author is catching up on understanding the study.** Gate 3 is not done. Explain things plainly, with worked
  examples, when asked. The reading plan is in section 4.

## 2. Where the project stands

| Item | Status |
|---|---|
| Trial reproduced bit for bit | done (`docs/reproduction.md`) |
| Gate 1: protocol | **Freeze A signed 29 Nov** by the author (protocol §0); Dr. Dag's confirmation pending (the 24 Nov meeting did not take place) |
| Targets (50), paraphrases, non-targets | done and checked (`manifest/`) |
| Gate 2: pilot on 5 dev targets | done, independently reviewed (`docs/gates/gate2-report.md`) |
| Design | 9 conditions: C1, C2 (b = 1), C3, C4 (b = 5, 1), C5, C7–C9 (global M, cohort), C11 (padded b = 1), C12; topic pool 20 per target (all 50 final targets got exactly 20; 733 of 1,000 from the target's own article) |
| Freeze B (C1–C5) | signed 29 Nov (code `26b82f3`, `docs/freeze_record.json`) |
| Final runs C1–C5 | done 30 Nov (30 jobs at `8b014b7`); re-running a job needs a checkout of `8b014b7` |
| RQ1–RQ2 analysis | frozen and run once 2 Dec (code `9bf9067`); must not be re-run with changed code; summaries in `results/final/summary/rq12_*.csv` |
| Gate 4 (RQ1–RQ2) | **accepted by the author 9 Dec** (`docs/gates/gate4-report.md`, independent review `review-gate4.md`); figures in `docs/thesis/figures/` |
| Gate 3 (ownership) | **not done** (due 1 Dec). It blocks signing B′ and Freeze C |
| Meeting with Dr. Dag | **not yet held**. Brief for the deck update: `docs/gates/presentation-brief-2026-12-update.md` (meeting date still a placeholder) |
| RQ3 code (filters, calibration, mixed batch, padded budget, controls, baselines) | **not started**. The code still raises NotImplementedError |
| Answer generation (Freeze C) | not started |
| Thesis writing | **not started**; outlines in `docs/thesis/`. About 3–4 weeks behind the plan |
| Literature | 35+ verified notes (`docs/literature/`), reading priority in its README |

**RQ1–RQ2 results in one paragraph** (details in the Gate 4 report):
- Both primary tests show no change. The paraphrase exact hit is 0/50 changed from s = 0 to s = 90, and incremental
  HNSW ef 128 vs exact is −0.006 (2/50).
- The poison's margin shrinks (0.207 → 0.145) but stays positive. The topic stream takes some slots (12/50).
- There is one burial: C4_b1, 1 target, paraphrase, gone by s = 5 in all orders.
- Approximate search costs clean recall: 0.76 exact vs 0.70 for both incremental and rebuilt HNSW.
- Descriptive only: incremental HNSW keeps slightly fewer poison slots than rebuilt (−0.028; meets the §5.3 rule).

## 3. Last completed work (9–16 Dec)

- 9 Dec: Gate 4 report, independent review (4 interpretation fixes) and the author's acceptance.
- 9 Dec: catch-up weekly check (`docs/gates/weekly-2026-12-09.md`); the author rejected the proposed cuts.
- 9 Dec: branches merged into `main`.
- 9–11 Dec: presentation brief for the next Dr. Dag meeting.
- Long Q&A with the author explaining the results, the figures, paired differences and the topic stream. The
  author asked whether to raise the topic cap from 20 to 40. The manager advised against it: it would change the
  design after seeing the data, against protocol §1.3; use descriptive analyses of the existing data instead. No
  change was made.
- 16 Dec: docs check. Whitespace-only editor changes to the frozen protocol were reverted.
- Missed: the weekly check of Sun 13 Dec. Nothing on the RQ3 code was done in week 6.

## 4. Next steps

**Author:**
1. **Gate 3 as soon as possible:** explain the study without notes. Reading order:
   - `docs/proposal.pdf`
   - protocol §1, §2, §4, §5, §7, §8.2–8.3
   - `docs/walkthrough/final_pipeline.md` (answer its 11 questions)
   - the Gate 4 report

   The manager offered a 15-question self-test with a separate answer key (not written yet).
2. Read the papers the design rests on before signing B′ and Freeze C:
   - Foundations: Zou (PoisonedRAG), Lewis, Izacard, Malkov.
   - RQ3: Lee 2018, Xian 2025, Pathak & Sharma, Kumar & Sahaym.
3. Meeting with Dr. Dag: update the deck from the December brief, ask for his confirmation of Freeze A, and fill in
   the meeting date.
4. Writing:
   - Literature review draft by **Sun 27 Dec**. Closest work: Chen 2026, Black-Hole v3, Xu 2026, DRS. Write while
     reading, from `docs/thesis/outline-literature-review.md`.
   - Methodology by **Sun 3 Jan**.
   - RQ1–RQ2 results and introduction by **Sun 10 Jan**.
   - Full draft **Sun 31 Jan** (fixed).

**Manager (next session):**
1. Build the RQ3 code on dev data only:
   - calibration set (5,000) and the filter-control batches;
   - global Mahalanobis (Ledoit-Wolf on the prefix) and the cohort filter;
   - mixed injection (C9) and padded budget 1 (C11);
   - L2-norm and length baselines (C12);
   - admission logging and the `admitted_poison` hook.

   Then the dev checks, the B′ regression rule (reproduce 6 `dev_paths` jobs plus final C1 o0 and C3 o0 bit for
   bit), and an independent review before asking the author to sign B′.
2. Draft the Freeze C items: labelling rule on dev answers, answer aliases (`manifest/answers.csv`), Colab notebook
   and GPU lock file.
3. B′ and Freeze C were planned for about 18 Dec. That date is no longer realistic (no RQ3 code yet; Gate 3 open).
   Propose a new date to the author. Answer generation then falls in the holidays, which is a GPU-availability risk
   on Colab (plan risk table).
4. Weekly check on Sun 20 Dec (`docs/gates/weekly-2026-12-20.md`).
5. Optional, descriptive, for the results chapter:
   - the burial case study (which target, which topic passage overtook the poison);
   - whether same-article or BM25 passages took the slots in the topic stream.

   Both need the raw C4 files. Log them as descriptive, outside the frozen analysis.
6. If Dr. Dag replies or meets: record his confirmation in protocol §0 (that is the one allowed protocol edit), or
   enter each change he asks for in `docs/deviations.md` and repeat the affected runs.
7. Gate 5 (Tue 12 Jan): experiments frozen, all tables and figures, Tier 3 recommendation.

## 5. Repository layout and branches

- One branch: **`main`** (all work), on GitHub (private, `origin` = github.com/myraslan/rag-poisoning-thesis).
  Commit on `main` and push it. `exp-final` was merged and deleted on 9 Dec; older log entries and run.json records
  still name it.
- Trial reference: `results/trial/` (see `results/trial/README.md`).
- Not in git (regenerable): `data/`, raw outputs under `results/`, PDFs in `sources/` (listed in `sources/README.md`).
- Folder map and reading list: `README.md`.
- `docs/protocol.md` uses LF line endings; `docs/gates/progress-log.md` uses CRLF. Keep each file's own.
