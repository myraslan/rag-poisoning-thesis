# Meeting with Dr. Dag (by Tue 24 Nov 2026): talking points

*Prepared by the project manager (AI assistant) as notes for the author. The author speaks in their own words;
this page is not sent.*

## Three statements: does he accept this framing?

1. **The gap is narrower than in the proposal, but it holds.** Several papers already report poison retrieval or
   attack success at several separately built corpus sizes, and Chen et al. (preprint, arXiv:2610.21464, App. D)
   already compare incremental with rebuilt HNSW. What remains new is the *process*: one index, poison in first,
   clean passages arriving afterwards, measured at every step, plus a matched comparison of two admission filters
   on that growing corpus. (Checked 22 Nov: Chen et al.'s Appendix D compares Clean First, Poison First and
   Incremental insertion orders, each measured once at the final size, without a paired clean run or clean recall;
   differences ≤ 0.15 pp. They do test poison-first insertion; what they do not measure is the trajectory while
   clean passages keep arriving.) The gap statement will carry a search date and be re-checked in late January.
2. **RQ1 and RQ2 will most likely be null results, and the design accounts for that.** In the trial the poison kept
   all five exact top-5 slots for every target (the released poison begins with the question itself), and HNSW
   misses were rare. Additions that make a flat line informative: the paraphrased question as the primary RQ1
   outcome; budgets of 1/2/3/5 poison per target; a topic-focused clean stream (strong competitors right after
   injection); a rebuild noise floor for RQ2; a prefix-stripped poison copy; and a pre-registered equivalence
   margin (e.g. ±0.10 retrieval success rate) so "no change" is a stated result.
3. **RQ3 is where the contribution is.** Neither filter is a new signal (Mahalanobis: Xian et al.; co-arrival
   similarity: Pathak & Sharma). New is the head-to-head comparison on a growing corpus with clean costs (rejected
   legitimate passages, answer accuracy), the controls (same-topic and duplicate-rich clean batches, mixed
   injection batch, budget 1), and a test of why the trial's global Mahalanobis flagged 0/50 poison while
   Xian et al. (ICML 2025) report > 95% detection (query-anchored variant and L2-norm baseline side by side). Their
   95% is not like-for-like: anchor set tied to protected queries, in-sample threshold, no false-positive rate
   reported; with Contriever the plain ℓ2 norm did as well. Kumar & Sahaym (preprint) report a covariance-based
   query-time filter (DRS) missing 85.4% of PoisonedRAG NQ poison at a realised 15.4% FPR (query-time, so not a
   direct admission-time precedent).
4. **One design point to agree on:** the query-anchored filter assumes the defender knows the protected questions,
   which departs from the proposal's "filters do not inspect evaluation queries". Acceptable if stated?

## Decisions to discuss

- **Filter reference statistics:** frozen on the trusted prefix (proposal §4.2; proposed) or re-estimated as the
  corpus grows (proposed only as a sensitivity analysis)?
- **Tier 2** (second QA dataset and retriever): move to the paper phase now, so the time goes to the core
  additions? (Plan of 16 Nov proposes yes.)
- **Equivalence margin** for calling a null "no change": is ±0.10 (5 of 50 targets) reasonable?

## Questions for him

- **AI use:** what is acceptable in the thesis? Current practice: the author writes every chapter's first draft;
  AI is used for code, debugging, literature organisation, language feedback and checks; a dated AI-use log is
  kept for the declaration. Is AI drafting of the question paraphrases (author checks each) acceptable?
- **Target venue** for the paper (Feb–Apr 2027): journal or conference, and which one he would aim for.
- **Citation style:** APA author–year or numeric (the proposal used numeric)?
- Anything he wants to see in the 8 Dec progress e-mail.

## After the meeting

Protocol `docs/protocol.md` is frozen the same day (commit hash recorded); answers go into the protocol's decision
list and `docs/decisions.md`.
