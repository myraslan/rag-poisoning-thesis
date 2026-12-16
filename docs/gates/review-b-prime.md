# Independent review of the RQ3 code (B′ candidate), 16 Dec 2026

Reviewer: a fresh agent without access to the manager's conversation, working in a copy of the repository, on development
and stand-in data only. Verdict: **SIGN AFTER FIXES**. It found no error in the filters, the streams or the measures; the
findings concern what the freeze binds and gaps in the checks. One of its tests (an end-to-end attempt to get past the
guard) was refused by the sandbox, so finding 1 was confirmed at guard level only.

| # | Severity | Finding | Response (manager, 16 Dec) |
|---|---|---|---|
| 1 | MAJOR | The guard did not check which config runs; an edited copy of a final config passed | Fixed: only the named, git-tracked final configs are accepted; `results/final` is forbidden for the regression whatever the config says |
| 2 | MAJOR | Thresholds in git-ignored `data/` were not tied to the freeze | Fixed: B′ needs the SHA-256 of every filter data file; the filters also refuse settings they were not fitted with |
| 3 | MAJOR (process) | §0 puts the RQ3 analysis and the consensus check into B′; neither exists | Author, 16 Dec: separate freezes (`docs/deviations.md`). `run_filter_controls` no longer prints rates |
| 4 | MINOR | `compare_runs` skipped missing tables silently | Fixed: with `--all-tables` a missing table fails |
| 5 | MINOR | C11 has no unfiltered counterpart | Author, 16 Dec: C11_none added (`docs/deviations.md`) |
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

## Second independent review, 16 Dec 2026

A new agent, again working in a copy, reviewed the code at `e20d82c`, including the fixes above and C11_none. Verdict:
**FIX BEFORE RUN**. No error in the filters, streams or measures. It confirmed the first review's fixes that it could
test, simulated the whole signing sequence, and confirmed C11_none as the right counterpart of C11.

| # | Severity | Finding | Response (manager, 16 Dec) |
|---|---|---|---|
| 1 | MAJOR (process) | Final jobs printed the number of accepted passages, which reveals the rejection rates before the analysis is frozen | Fixed: final RQ3 jobs print no counts |
| 2 | MAJOR | The check step did not test which code made the outputs; a deliberately broken filter passed on older outputs | Fixed: new `scripts/check_outputs.py` (clean tree, full length, unchanged files, same code as HEAD), first in the check step |
| 3 | MINOR | Any commit, even of a document, blocked resuming | Fixed: a finished job counts if code, configs and requirements are unchanged; instructions clarified |
| 4 | MINOR | A new file under `scripts/` or `configs/` blocks the B′ jobs | Kept strict; order of work in HANDOFF §4 |
| 5 | NOTE | `run_filter_controls` writes a CSV that git sees | Runs last (HANDOFF §4) |
| 6 | NOTE | An interruption while writing the filter files blocked a restart | Fixed: files are written completely, then renamed |
| 7 | NOTE | Arrival orders outside the design passed the guard | Fixed: only jobs listed in the config run on final questions |

**For the RQ3 analysis freeze:** a p-value for Holm, a criterion for the C9 condition, a definition of realised clean
rejection (HANDOFF §4).

**Limitations to state in the thesis:** the pure injection batch holds the same 250 passages in every order, so the
arrival orders do not replicate the filter's decisions on poison; the 50 targets share that batch, so their cohort
decisions are not independent, although the bootstrap treats targets as independent; the cohort thresholds come from one
calibration sample of 5,000 passages; C7 and C9 differ in both dilution and threshold; the Mahalanobis reference contains
the gold passages; one 100,000-passage sample; development targets come from the trial.
