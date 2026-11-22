# AI-usage log

For the AI-use declaration. One entry per task: date · tool/model · what the AI did · which part of the work
(thesis section / code / data) · what the author did with it (checked, rewrote, accepted, rejected).

Earlier AI use (proposal preparation, trial-code port 11-17 Nov 2026) is described in the proposal §4.4.1 and in
`docs/decisions.md` / `docs/walkthrough/`; it is summarised here retrospectively.

| Date | Tool | AI did | Part of work | Author's role |
|---|---|---|---|---|
| 2026-11-11 to 17 | Claude Code | Ported the trial code module by module, wrote walkthroughs, ran the reproduction | Code, `docs/walkthrough/`, `docs/reproduction.md` | Reviewed step by step |
| 2026-11-22 | Claude Code (Opus 5.5) as project manager | Set up project docs (brief summary, deviations log, this log) | Project management | To review |
| 2026-11-22 | Claude Code (Opus 5.5), manager | Drafted `docs/protocol.md` (gate-1 draft) and the talking points for Dr. Dag | Protocol / supervisor meeting | To review and decide [DECIDE] items |
| 2026-11-22 | Claude Code, manager | Wrote and ran `scripts/check_hnsw_levels.py` (poison HNSW levels per seed) | Code, RQ2 design | To review |
| 2026-11-22 | Claude Code, experiments sub-agent | Wrote `src/manifest.py`, `scripts/select_targets.py`; ran the target/non-target selection with pre-fixed seeds | Code, data selection (`manifest/`) | Must check the 50 targets by hand |
| 2026-11-22 | Claude Code, literature sub-agent | Verifies metadata of starter papers, saves PDFs, writes notes in `docs/literature/` | Literature (notes only, no chapter text) | To read the papers and notes |
| 2026-11-22 | Claude Code, paraphrase sub-agent | Drafted 50 paraphrases from question, correct answer **and gold passage text** (no access to poison texts or incorrect answers); corrected 22 Nov after review M5 | Data (`manifest/paraphrases_draft.csv`) | Accept/edit/reject each; may discard all if AI drafting is not acceptable |
| 2026-11-22 | Claude Code, reviewer sub-agent | Independent review of the gate-1 protocol draft (`docs/gates/review-gate1.md`) | Protocol quality control | To read; the manager's response is in `docs/gates/review-gate1-response.md` |
| 2026-11-22 | Claude Code, manager | Protocol v2 rewritten in response to the review | Protocol | To review and decide [DECIDE] items |
| 2026-11-22 | Claude Code, blind paraphrase sub-agent | Drafts 50 paraphrases from question + correct answer only (no corpus, no poison) | Data (`manifest/paraphrases_draft_blind.csv`) | Accept/edit/reject each |
| 2026-11-22 | Claude Code, manager | Translated the brief into English; applied the author's gate-1 decisions to the protocol (v3); built the checked target list and `manifest/paraphrases.csv` (3 replacement paraphrases written blind by the manager); rewrote README; deleted trial re-run raw outputs on request | Project docs, protocol, data selection | To review; targets and paraphrases still need the author's manual check |
| 2026-11-22 | Claude Code, manager | Performed the target check (R1–R4) and paraphrase check on the author's instruction; rejected 6 targets + 1 reserve, edited 4 paraphrases, wrote 3; alias notes for Freeze C | Data selection (`manifest/`) | Delegated by the author; author may spot-check `manifest/review_sheet.md` |
| 2026-11-22 | Claude Code (Opus 5.5), text sub-agent | Wrote thesis planning documents only (no chapter prose): skeleton with word budgets, literature-review and methodology outlines, glossary, style guide (`docs/thesis/`, branch `text`) | Thesis structure / writing guidance | To review; author writes every chapter draft |
| 2026-11-22 | Claude Code, literature sub-agent (batch 2) | 19 notes for the gap re-check's additions, DRS located (OpenReview), gap-risk search (no new overlap), `docs/literature/corrections.md` | Literature notes (no chapter text) | To read; reading priority in `docs/literature/README.md` |
| 2026-11-22 | Claude Code, manager | Corrected DRS wording (offline pre-ingestion, not query-time) and added Black-Hole v3 to the gate-1 docs; protocol clarifications | Protocol, meeting notes | To review |
| 2026-11-22 | Claude Code (Opus 5.5), experiments agent | Built the final-protocol pilot pipeline (layout, streaming, rebuilds, graph diagnostics, topic pool, summaries, checks), wrote the 5 dev paraphrases (`manifest/paraphrases_dev.csv`; saw question, correct answer and, via `targets_dev.csv`, the incorrect answer; never gold or poison text), ran the pilot, wrote `docs/walkthrough/final_pipeline.md` and `docs/gates/gate2-pilot.md` | Code, data (dev paraphrases), pilot results | To review; dev paraphrases to accept/edit |
| 2026-11-22 | Claude Code (Opus 5.5), experiments agent | Made the pipeline ready for the final retrieval runs C1–C6 after review gate 2 (incremental exact search bit-identical to FAISS, question roles incl. non-targets, budgets, prefix-stripped poison, condition schema that raises on unknown keys, text-hash cache checks, per-poison scores, noise floor, jobs and resumable-skip rules); wrote the final configs (not run), a dev-target test config and a 160-stand-in timing dry run; re-ran pilot C1 order 0 (identical) | Code, configs, dev/stand-in test runs (no final question embedded or searched) | To review; walkthrough docs/walkthrough/final_pipeline.md |
