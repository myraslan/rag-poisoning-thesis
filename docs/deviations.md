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
