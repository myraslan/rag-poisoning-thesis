# Poison Persistence in Continuously Updated RAG (MSc thesis code and project files)

How long do knowledge-poisoning passages (PoisonedRAG black-box attack, BEIR NQ, Contriever) keep reaching the
top-5 of their target questions while clean passages keep streaming into a FAISS index (exact search vs incremental
and rebuilt HNSW), and how much do two admission filters (global Mahalanobis, cohort similarity) help, at what cost?

## Status (16 Dec 2026, week 7 of 15)

| Step | State |
|---|---|
| October trial ported and reproduced bit for bit (N = 20k, 100k) | done (`docs/reproduction.md`) |
| Research gap re-checked against 35+ papers (16 and 22 Nov) | done: narrower than in the proposal but holds (`docs/gap-recheck-2026-11-16.md`) |
| Experimental protocol | **v4, frozen (Freeze A) 29 Nov** (`docs/protocol.md` §0); 9 conditions; supervisor's confirmation pending |
| 50 final targets, 50 paraphrases, 50 non-target questions | done and checked (`manifest/`) |
| Pilot on 5 development targets (gate 2) | done and independently reviewed (`docs/gates/gate2-report.md`) |
| Final runs C1–C5 (RQ1, RQ2) | **done 30 Nov** (Freeze B, 30 jobs); analysis frozen and run 2 Dec |
| RQ1–RQ2 results (gate 4) | **accepted 9 Dec** (`docs/gates/gate4-report.md`, figures in `docs/thesis/figures/`): both primary tests "no change"; one burial case (topic stream, budget 1, 1/50) |
| Admission filters, calibration sets (RQ3) | built 16 Dec, reviewed; Freeze B′ not signed, no final run yet |
| RQ3 analysis, answer generation | not built yet |
| Thesis text | outlines only (`docs/thesis/`); drafting starts now, full draft 31 Jan |

**Next:** checks of the RQ3 code on the project machine → Freeze B′ and Freeze C → RQ3 runs and answers → experiments
frozen 12 Jan.

## For reviewers: what to read, in order

| # | File | What you learn | Time |
|---|---|---|---|
| 1 | `docs/proposal.pdf` | The signed proposal: research questions and the promised design | 15 min |
| 2 | `docs/gates/meeting-dag-2026-11-24.md` | Problems found since the proposal, the adopted solutions and the evidence for each | 10 min |
| 3 | `docs/protocol.md` | **Methodology**: the full experiment (§1.3 expected results, §4.4 condition grid, §5 index comparison, §6 filters, §8 analysis and decision rules) | 30–45 min |
| 4 | `docs/gap-recheck-2026-11-16.md`, `docs/literature/README.md` | The narrowed research gap; verified notes on each related paper | 30 min |
| 5 | `docs/reproduction.md` | Trial results (test21 under HNSW, efSearch, Mahalanobis 0/50) and how the re-run matched them | 15 min |
| 6 | `docs/gates/gate2-report.md`, `docs/gates/gate4-report.md` | Pilot results on 5 development targets; final RQ1–RQ2 results | 20 min |
| 7 | `docs/thesis/skeleton.md`, `outline-methodology.md`, `outline-literature-review.md` | **Plan** of the thesis chapters | 20 min |
| 8 | `docs/thesis-plan.pdf`, `docs/gates/progress-log.md` | Weekly schedule; dated record of what was done | 10 min |
| 9 | `src/`, `docs/walkthrough/*.md` | The code, with a line-by-line explanation of each module | 1–2 h |

Most useful feedback: is the methodology (item 3) sound and clearly argued, does the gap (item 4) convince, and is
anything in the plan (items 7–8) unrealistic? Comments as GitHub issues or notes per file are welcome.

Logs to consult when needed: `docs/decisions.md` (every technical decision, dated), `docs/deviations.md` (every
departure from proposal/plan/protocol), `docs/gates/weekly-*.md`
(Sunday checks against the plan).

## Folder structure

| Path | Contents | In git? |
|---|---|---|
| `configs/` | One YAML per experiment/stage; `data_sources.yaml` pins every raw file (revision + SHA-256); `protocol_manifest.yaml` = target-selection seeds and rules | yes |
| `src/` | Library code: data loading, embedding, indexing/streaming, injection, metrics, Mahalanobis, consensus, analysis, manifest | yes |
| `scripts/` | Thin entry points: `python -m scripts.<name> <config>` | yes |
| `manifest/` | Selected questions and poison bookkeeping: dev/final/reserve targets, non-targets, exclusions, gold prefix, lengths, target check, paraphrases | yes |
| `docs/` | Proposal, plan, brief, protocol, gap re-check, old literature-review draft (superseded, Oct 2026), decisions/deviations logs, handoff | yes |
| `docs/walkthrough/` | One explanation per code module | yes |
| `docs/literature/` | One note per paper + index; facts the protocol depends on | yes |
| `docs/gates/` | Gate reports, reviews, meeting notes, weekly checks, progress log | yes |
| `docs/thesis/` | Chapter skeleton, outlines, glossary, style guide | yes |
| `data/raw/` | BEIR NQ corpus/queries/qrels, PoisonedRAG files, NQ-open (741 MB; fetched and hash-checked by `scripts/fetch_data.py`) | no |
| `data/processed/` | The 100k clean sample and the trial selection (reused as the clean pool) | no |
| `data/emb/` | Cached Contriever and BGE embeddings of the 100k sample, trial poison and trial queries (reused; saves ~45 min GPU) | no |
| `results/` | Raw outputs (not in git) and small summary CSVs in `results/*/summary/` (in git) | summaries only |
| `sources/` | PDFs of every cited paper (for the USB submission); `sources/README.md` lists them with SHA-256 | README only |
| `notebooks/` | Exploration only; never imported by `src/` | yes |

## Reproduce the trial (only if needed)

```bash
bash scripts/run_pipeline.sh configs/trial_n100000.yaml      # ~20 min with the embedding cache, ~1 h 15 min without
.venv/Scripts/python.exe -m scripts.compare_trial configs/trial_n100000.yaml
```

The N = 20k caches and `data/emb_trial` (copies of the trial's embeddings for Step 4a) were deleted on 22 Nov; the
20k run and Step 4a need them regenerated (`run_pipeline.sh configs/trial_n20000.yaml`; for 4a, copy the trial's
`emb/` files again as described in `docs/reproduction.md`).

## Setup (Windows, Python 3.12.0)

```bash
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install pip==26.2.2
.venv/Scripts/python.exe -m pip install -r requirements.txt -c requirements-lock.txt --extra-index-url https://download.pytorch.org/whl/cu126
```

`requirements-lock.txt` is the trial's complete freeze (55 packages), used as a constraints file for the whole thesis.
