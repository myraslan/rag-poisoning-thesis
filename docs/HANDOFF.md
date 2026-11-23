# Handoff: start here in a new chat

Last updated: Mon 23 Nov 2026. For a new Claude Code session acting as project manager.

## 1. Instructions (read first)

- **The brief:** `docs/orchestrator-brief.md` — full English translation of the author's orchestrator brief (roles,
  scope, rules, gates, report format). Claude = project manager; reports to the author in English, ≤ 1 page.
- **The plan:** `docs/thesis-plan.pdf` (weekly plan, 16 Nov 2026). Plan wins over the brief.
- **The experiment design:** `docs/protocol.md` (v3, not yet frozen).
- **Standing decisions by the author (22 Nov):** APA citations; AI use is settled by the author (do not raise with
  supervisors); no progress e-mails to Dr. Dag (bi-weekly meetings instead; draft one only on request); answers
  generated on Google Colab; target and paraphrase check was delegated to the manager (done); the author writes the
  first draft of every thesis chapter (agents make outlines only). 23 Nov: the author set the AI-use rules aside; no
  AI-usage log is kept (`docs/ai-usage-log.md` deleted).
- **Logs to keep updated:** `docs/gates/progress-log.md` (what happened, dated), `docs/decisions.md` (technical
  choices), `docs/deviations.md` (every change to proposal/plan/protocol).

## 2. Where the project stands (week 3 of 15)

| Item | Status |
|---|---|
| Trial reproduced bit for bit | done (`docs/reproduction.md`) |
| Gate 1: protocol + meeting brief | ready; meeting with Dr. Dag by Tue 24 Nov; then the author signs **Freeze A** |
| Targets (50) + paraphrases + non-targets | done and checked (`manifest/targets_final_checked.csv`, `manifest/paraphrases.csv`, `manifest/review_sheet.md`) |
| Gate 2: pilot on 5 dev targets | done, independently reviewed (`docs/gates/gate2-report.md`, `review-gate2.md`) |
| Code for final runs C1–C6 | ready and verified (`docs/walkthrough/final_pipeline.md`); configs `configs/final_c0*.yaml` written, not run |
| Literature | 35+ verified notes (`docs/literature/`), reading priority in its README |
| Thesis writing | outlines in `docs/thesis/`; author drafts literature review + methodology by 8 Dec |

## 3. Last completed work (23 Nov)

Gold rank (new secondary measure) and the exactly-50 topic cap are implemented on `exp-final` (commits 2c77b5c–5a5fb59)
and verified by the manager: `check_dev_paths` 61/61, `check_condition_schema` passed, incremental-search test 0
differences, pilot C1 order 0 identical. Dev targets now get 49–50 topic passages (test1 only 49: not enough
candidates). Unusable candidates also include passages already taken by an earlier target (needed for "exactly 50").
Nothing is running.

## 4. Next steps

1. Author: meeting with Dr. Dag (brief: `docs/gates/meeting-dag-2026-11-24.md`; author's explainer:
   `docs/gates/briefing-meeting-and-freeze-a.md`).
2. Author says "Freeze A approved" (+ changes) → manager records date, commit and SHA-256 of
   `manifest/targets_final_checked.csv`, `manifest/target_check.csv`, `manifest/paraphrases.csv` in protocol §0.
3. Freeze B: build final layout with `--confirm-freeze-b`, run C1–C6 (45 jobs, ≈ 5.4 h laptop, each < 3 h) → RQ1–RQ2
   results for gate 4 (8 Dec).
4. Gate 3 (1 Dec): author explains the pipeline without notes (`docs/walkthrough/final_pipeline.md`).
5. Week 6 (9–15 Dec): filters, calibration sets, mixed batch (code currently raises NotImplementedError); answer
   generation on Colab (Freeze C first).

## 5. Repository layout and branches

- Two branches only: **`exp-final`** (all work, checked out in the main folder) and `main` (still at the 16 Nov
  reproduction; merge `exp-final` into `main` after Freeze A). The agent branches (`lit`, `text`, `exp-pilot`,
  `gate1-protocol`) and their worktrees were merged and removed on 23 Nov.
- Trial reference: everything from the October trial and its 16 Nov re-run is in `results/trial/`
  (`original/` = copies of the trial's own outputs and logs; `n20000/`, `n100000/` = re-run outputs + summaries;
  `repro4a_*/` = Step 4a summaries). See `results/trial/README.md`.
- Not in git (regenerable): `data/`, raw outputs under `results/`, PDFs in `sources/` (listed in `sources/README.md`).
- Folder map and reading list: `README.md`.
