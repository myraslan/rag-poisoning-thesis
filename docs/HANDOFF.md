# Handoff: start here in a new chat

Last updated: Tue 22 Dec 2026 (week 8 of 15; B′ signed, see §2 and §4). For a new Claude Code session acting as project manager.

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
| Gate 3 (ownership) | **postponed by the author (16 Dec)**; no longer blocks B′ or Freeze C. He must be able to explain the study before he submits |
| Meeting with Dr. Dag | **not yet held**. Brief for the deck update: `docs/gates/presentation-brief-2026-12-update.md` (meeting date still a placeholder) |
| RQ3 code (filters, calibration, mixed batch, padded budget, controls, baselines) | **built 16 Dec**, independently reviewed (`docs/gates/review-b-prime.md`), findings fixed. Machine step passed 21–22 Dec (regression 44/44 tables identical, provenance 19/19, `check_dev_filters` 92/92; summaries `06387da`) |
| Freeze B′ (C7–C12, filters) | **signed by the author 22 Dec** (code `247a8f7`, `docs/freeze_record.json` entry `B_prime` with the filter data SHA-256; protocol §0) |
| Final filter runs (stages 8–10) | not started; **only on the author's go**: §4 |
| RQ3 analysis code, consensus check | not started; each gets its own freeze after B′ (decided 16 Dec, `docs/deviations.md`) |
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
- 16 Dec: RQ3 code written, tested and reviewed (see the progress log).

## 4. Next steps

**Author:**
1. **Gate 3, before submission** (postponed 16 Dec; manager suggests before the full draft of 31 Jan): explain the study
   without notes. The open part is the papers (item 2). Reading order:
   - `docs/proposal.pdf`
   - protocol §1, §2, §4, §5, §7, §8.2–8.3
   - `docs/walkthrough/final_pipeline.md` (answer its 11 questions)
   - the Gate 4 report

   The manager offered a 15-question self-test with a separate answer key (not written yet).
2. Read the papers the design rests on (first those that the literature review due 27 Dec needs):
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

**Author, for B′:**
- Done: machine step passed (21–22 Dec, stages 1–7) and Freeze B′ signed (22 Dec, "Freeze B′ approved").
- Next: give the go for stages 8–10 (the 55 final filter jobs, then `run_filter_controls`).
- Decided 16 Dec: separate freezes for the RQ3 analysis and the consensus check; C11_none added.
- Ten implementation choices in `docs/decisions.md` (16 Dec): accepted by the author 16 Dec. Walkthrough: `docs/walkthrough/filters.md`.

**Manager (next session):**
1. B′:
   - done 22 Dec: machine step passed, summaries committed (`06387da`), `B_prime` entry of `docs/freeze_record.json`
     filled and signed (commit `247a8f7`, filter data SHA-256), recorded in protocol §0;
   - next, stages 8–10, **only on the author's go**: 55 jobs (`final_c07_c09.yaml` 0–29, `final_exact_c11_c12.yaml` 0–24; about 2.5 h), then
     `run_filter_controls` last, because it writes a summary CSV that git sees. The jobs print no counts on purpose: the
     number of accepted passages already reveals the rejection rates. Do not read them, or exposures, before the RQ3
     analysis is frozen. Commit no new file under `src/`, `scripts/` or `configs/` until all 55 jobs and the controls are
     done; the guard refuses to run otherwise;
   - write the RQ3 analysis (reuse `src/rq_analysis.py`) and test it on `results/dev_filters`. To settle in its freeze:
     a p-value for the Holm adjustment (§8.2 defines only bootstrap CIs); the criterion for "the reduction also holds" in
     C9 (§8.3 iv); the exact definition of realised clean rejection (which condition, padding, range of s); the
     filter-cost measure below;
   - **filter cost (raised 16 Dec, to discuss with Dr. Dag):** all gold passages are in the trusted prefix, which is never
     filtered, so a filter can hardly lower answer accuracy or recall@5, and §8.3 (iii) is close to satisfied by
     construction. Proposed: state it as a limitation and count how many rejected clean passages were in a question's
     top 5 in the unfiltered clean run C3 (from saved outputs, no new run). Moving gold passages into the stream would
     change the frozen design.
2. Draft the Freeze C items: labelling rule on dev answers, answer aliases (`manifest/answers.csv`), Colab notebook
   and GPU lock file.
3. Target dates, 16 Dec: B′ signed by Sun 20 Dec, once the machine step has passed; filter runs Mon 21 Dec; RQ3 analysis
   frozen Wed 23 Dec; Freeze C Sun 27 Dec; answer generation 28 Dec – 3 Jan; Gate 5 on 12 Jan. The author travels to
   Kazakhstan on 17 Dec or 6 Jan and takes the laptop. Colab GPU availability over the holidays stays a risk.
   Submission in person is assumed (USB, deadline 24 Feb, 16:00); the author is asking whether that can change.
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
