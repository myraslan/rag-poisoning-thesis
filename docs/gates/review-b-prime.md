# Independent review of the RQ3 code (B′ candidate), 16 Dec 2026

Reviewer: a fresh agent without access to the manager's conversation, working in a copy of the repository, on development
and stand-in data only. Verdict: **SIGN AFTER FIXES**. It found no error in the filters, the streams or the measures; the
findings concern what the freeze binds and gaps in the checks. One of its tests (an end-to-end attempt to get past the
guard) was refused by the sandbox, so finding 1 was confirmed at guard level only.

| # | Severity | Finding | Response (manager, 16 Dec) |
|---|---|---|---|
| 1 | MAJOR | The guard did not check which config runs; an edited copy of a final config passed | Fixed: only the named, git-tracked final configs are accepted; `results/final` is forbidden for the regression whatever the config says |
| 2 | MAJOR | Thresholds in git-ignored `data/` were not tied to the freeze | Fixed: B′ needs the SHA-256 of every filter data file; the filters also refuse settings they were not fitted with |
| 3 | MAJOR (process) | §0 puts the RQ3 analysis and the consensus check into B′; neither exists | **Open, author decides:** separate freezes proposed in `docs/deviations.md`. `run_filter_controls` no longer prints rates |
| 4 | MINOR | `compare_runs` skipped missing tables silently | Fixed: with `--all-tables` a missing table fails |
| 5 | MINOR | C11 has no unfiltered counterpart | **Open, author decides:** C11_none proposed in `docs/deviations.md` |
| 6 | MINOR | Choices not logged | Logged in `docs/decisions.md` (16 Dec) |
| 7 | MINOR | Mixed conditions crashed when cut before s = 45 | Fixed |
| 8 | MINOR | The mixed-batch shuffle seed was not checked | Fixed: `check_filters` compares the exact order |
| 9 | MINOR | No independent check of the real sets and thresholds | New `scripts/check_filter_data.py`; 18/18 on the real corpus with random vectors in place of the embeddings |
| 10 | MINOR | A non-ASCII file name could crash the guard on Windows | Fixed |
| 11 | NOTE | Under HNSW, filtered and unfiltered runs also differ in insertion positions and levels | RQ3 contrasts stay on exact search (§8.2); the §5.3 caveat will name C7–C9 in the thesis |
| 12 | NOTE | Summary CSVs make later runs record `dirty: true` until committed | In the B′ steps (HANDOFF §4) |
| 13 | NOTE | Only `source: final` triggered the guard | Fixed: naming a final question or poison cache triggers it too |

Deliberate errors planted by the reviewer (8): each was caught by `check_filters`, by `check_dev_filters` or by the run
stopping, except the wrong shuffle seed, which is now covered (finding 8). Neither check is enough alone.

Verified by the reviewer: C1–C5 paths unchanged (21 tables bit-identical, s ≤ 2); a gate that rejects nothing equals C1
exactly; thresholds and reference use clean passages outside the stream, with no question, poison or outcome; the
cases where all poison, one target's poison or a whole batch is rejected; C7 and C8 accept the same clean passages.
