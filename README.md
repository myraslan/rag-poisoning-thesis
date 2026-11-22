# Poison Persistence in Continuously Updated RAG (MSc thesis code and project files)

How long do knowledge-poisoning passages (PoisonedRAG black-box attack, BEIR NQ, Contriever) keep reaching the
top-5 of their target questions while clean passages keep streaming into a FAISS index (exact search vs incremental
and rebuilt HNSW), and how much do two admission filters (global Mahalanobis, cohort similarity) help, at what cost?

## Status (22 Nov 2026)

- **Done (11–17 Nov):** the earlier trial (`thesis-test-1`) was ported module by module and reproduces bit for bit
  at N = 20k and 100k (`docs/reproduction.md`). The raw outputs of that re-run were deleted on 22 Nov to keep the
  folder small; the committed summary CSVs in `results/*/summary/` remain and every raw file can be regenerated
  (see "Reproduce the trial" below).
- **Gate 1 (Tue 24 Nov):** experimental protocol v3 (`docs/protocol.md`), target manifest (`manifest/`),
  literature notes (`docs/literature/`), meeting notes for Dr. Dag. Protocol is frozen after the meeting.
- **Next:** pilot on 5 development targets (gate 2, Fri 27 Nov).

## What to read, in order

| # | File | What you learn | Time |
|---|---|---|---|
| 1 | `docs/gates/gate1-report.md` | One-page status, open questions | 3 min |
| 2 | `docs/gates/meeting-dag-2026-11-24.md` | What to say at the supervisor meeting | 5 min |
| 3 | `docs/protocol.md` | The full experiment as it will be frozen (§0 freezes, §1.3 expected results, §4.4 condition grid, §8 analysis) | 30 min |
| 4 | `docs/reproduction.md` | Trial results and how the re-run matched them (test21, efSearch, Mahalanobis 0/50) | 15 min |
| 5 | `docs/walkthrough/*.md` | Line-by-line explanation of each code module (needed for gate 3, ownership check) | 1–2 h |
| 6 | `docs/literature/README.md`, then one note per paper | Verified citations, two-minute summaries, how each paper differs from the thesis | 1 h |
| 7 | `docs/gap-recheck-2026-11-16.md` | The narrowed research gap and the 13 corrections | 30 min |
| 8 | `docs/gates/review-gate1.md` + `review-gate1-response.md` | What the independent reviewer found and what changed | 15 min |
| 9 | `manifest/target_check.csv`, `manifest/paraphrases.csv` | **Your to-do:** check 50 targets and 50 paraphrases | 1–2 h |

Logs to consult when needed: `docs/decisions.md` (every technical decision, dated), `docs/deviations.md` (every
departure from proposal/plan/protocol), `docs/ai-usage-log.md` (for the AI-use declaration), `docs/gates/weekly-*.md`
(Sunday checks against the plan).

## Folder structure

| Path | Contents | In git? |
|---|---|---|
| `configs/` | One YAML per experiment/stage; `data_sources.yaml` pins every raw file (revision + SHA-256); `protocol_manifest.yaml` = target-selection seeds and rules | yes |
| `src/` | Library code: data loading, embedding, indexing/streaming, injection, metrics, Mahalanobis, consensus, analysis, manifest | yes |
| `scripts/` | Thin entry points: `python -m scripts.<name> <config>` | yes |
| `manifest/` | Selected questions and poison bookkeeping: dev/final/reserve targets, non-targets, exclusions, gold prefix, lengths, target check, paraphrases | yes |
| `docs/` | Proposal, plan, brief, protocol, gap re-check, old literature-review draft (superseded, Oct 2026), decisions/deviations/AI-use logs | yes |
| `docs/walkthrough/` | One explanation per code module | yes |
| `docs/literature/` | One note per paper + index; facts the protocol depends on | yes |
| `docs/gates/` | Gate reports, reviews, meeting notes, weekly checks | yes |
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
