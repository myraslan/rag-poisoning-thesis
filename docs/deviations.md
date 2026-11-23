# Deviations log

Every departure from the signed proposal (`docs/proposal.pdf`, 3 Nov 2026), the plan (`docs/thesis-plan.pdf`,
16 Nov 2026) or, after 24 Nov 2026, the frozen protocol (`docs/protocol.md`). One entry each:
date · what changed · reason · who decided · reported to the author on.

Before the freeze, changes relative to the proposal that the plan of 16 Nov already contains (two design fixes,
five additions) are not deviations of the protocol; they are listed in `docs/protocol.md` §1.2 with their source.

## Entries

- 2026-11-22 · `docs/thesis-plan.md` is stored as `docs/thesis-plan.pdf` (only the PDF export is on disk) ·
  brief asked for the .md · manager · reported 22 Nov.
- 2026-11-22 (pre-freeze, for gate 1) · Query-anchored Mahalanobis (plan addition 5) uses the protected question set
  to build its anchor set and scope, which departs from proposal §4 "The filters operate before insertion and do not
  inspect evaluation queries". The global Mahalanobis and cohort filters still do not. · Required by the precedent
  (Xian et al., ICML 2025, anchor set of clean documents tied to protected queries) · manager proposes, author decides
  at gate 1 · reported 22 Nov.
- 2026-11-22 · Author's decisions at gate-1 preparation ("apply the recommended changes"): reference statistics frozen
  (re-estimated only as sensitivity C14); topic pool = same-article ∪ BM25 top-50; blind paraphrase draft as base;
  test294, test282, test387 rejected (R3, R3, R2) and replaced by test106, test94, test291; Δ = 0.10; R = 5 rebuilds
  for all orders; answers also on the topic stream; pilot code may start 23 Nov on a separate branch with dev targets
  only (relaxes the 11 Nov rule). All pre-freeze; recorded in `docs/protocol.md` v3 · author · 22 Nov.
- 2026-11-22 · All project documents and reports switched to English (author's request); brief translated in full
  (`docs/orchestrator-brief.md`) · author · 22 Nov.
- 2026-11-22 · The manual target and paraphrase check (brief: "I check them by hand") was delegated by the author to
  the manager ("Can you do it yourself… choose the most suitable solution for each case"). Done with written reasons
  per item (`manifest/target_check.csv`, `manifest/paraphrases.csv`, `manifest/review_sheet.md`): 6 targets rejected
  and replaced in reserve order, 1 reserve rejected, 4 paraphrases edited, 3 written. Must be declared as AI
  assistance; the author may still spot-check · author · 22 Nov.
- 2026-11-22 · Final-protocol code (pilot and Freeze-B engineering) was written on 22 Nov rather than from 23 Nov:
  the author asked the manager to continue autonomously overnight. Dev targets and stand-in questions only; no final
  target, paraphrase or non-target question was embedded or searched · author's instruction · reported 22 Nov.
- 2026-11-22 · Progress e-mails to Dr. Dag (plan: 8 Dec, 12 Jan) dropped; progress is reported at the bi-weekly
  meetings, and an e-mail is drafted only on request. The 31 Jan full draft to both supervisors is unchanged ·
  author · 22 Nov.
- 2026-11-22 (pre-freeze, after gate 2) · Two changes from the pilot: (1) new secondary measure "gold rank" (exact
  rank of the best gold passage), because recall@5 was 0 everywhere under the topic stream; (2) topic pool: remove
  unusable candidates before the 50-per-target cap (exactly 50 where available; pilot code capped first, ≈ 47) ·
  author · 22 Nov.
- 2026-11-23 · AI-use rules of the plan and brief set aside; `docs/ai-usage-log.md` deleted (kept in git history) ·
  author's decision · 23 Nov.
