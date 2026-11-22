# Handoff: start here in a new chat

Last updated: Sun 22 Nov 2026 (evening). For a new Claude Code session acting as project manager.

## 1. Instructions (read first)

- **The brief:** `docs/orchestrator-brief.md` — full English translation of the author's orchestrator brief (roles,
  scope, rules, gates, report format). Claude = project manager; reports to the author in English, ≤ 1 page.
- **The plan:** `docs/thesis-plan.pdf` (weekly plan, 16 Nov 2026). Plan wins over the brief.
- **The experiment design:** `docs/protocol.md` (v3, not yet frozen).
- **Standing decisions by the author (22 Nov):** APA citations; AI use is settled by the author (do not raise with
  supervisors); no progress e-mails to Dr. Dag (bi-weekly meetings instead; draft one only on request); answers
  generated on Google Colab; target and paraphrase check was delegated to the manager (done); the author writes the
  first draft of every thesis chapter (agents make outlines only).
- **Logs to keep updated:** `docs/gates/progress-log.md` (what happened, dated), `docs/decisions.md` (technical
  choices), `docs/deviations.md` (every change to proposal/plan/protocol), `docs/ai-usage-log.md` (AI declaration).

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

## 3. In progress when this was written

A code agent (started 22 Nov evening, branch `exp-final`) was implementing the author's two decisions after gate 2:
(1) new measure **gold rank** (exact rank of the best gold passage); (2) topic pool: remove unusable candidates
*before* the 50-per-target cap (exactly 50 per target). Both are already written into `docs/protocol.md` §4.2, §7.
**New session: check** `git log exp-final` for its commits; then re-run `python -m scripts.check_dev_paths
configs/dev_paths.yaml` and `python -m scripts.check_condition_schema` and confirm the pilot C1 order 0 still
reproduces. If the agent did not finish, redo the two changes from protocol §4.2 and §7.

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

- Main folder is on branch **`exp-final`** (latest). `gate1-protocol` (worktree `.claude/worktrees/gate1`) is kept
  equal to it by fast-forward. `lit`, `text`, `exp-pilot` are merged. `main` is still at the 16 Nov reproduction;
  merge into `main` only after Freeze A.
- `.claude/worktrees/` holds agent worktrees (hidden via `.git/info/exclude`); not for the author.
- Not in git (regenerable): `data/`, raw `results/*/raw/`, PDFs in `sources/` (listed in `sources/README.md`).
- Folder map and reading list: `README.md`.
