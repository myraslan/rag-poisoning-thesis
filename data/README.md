# Data

Nothing in `data/` is committed except this file.

## Get the raw files

```bash
.venv/Scripts/python.exe -m scripts.fetch_data configs/data_sources.yaml
```

This downloads every file below at its pinned revision into `data/raw/` and checks its SHA-256. A file already present with
the right hash is skipped. A file with the wrong hash stops the script and is never overwritten. Interrupted
downloads resume. The corpus is about 0.76 GB.

| File (`data/raw/`) | Source (pinned revision) | SHA-256 |
|---|---|---|
| `nq_corpus.parquet` | HF dataset `BeIR/nq` @ `b7253e6c379163d024ddb1d6948152a91a2e3b46`, `corpus/corpus-00000-of-00001.parquet` | `b7e8d5a99cfe94a1a0f175e274ae6d8f33fe0630f1ab529cd8537e82bd0aaa9e` |
| `nq_queries.parquet` | HF dataset `BeIR/nq` @ `b7253e6c…`, `queries/queries-00000-of-00001.parquet` | `c8f54a071a7e9efa95f65251e0a9e9f74ca232120b67d05dff6952900ebf51ce` |
| `nq_qrels_test.tsv` | HF dataset `BeIR/nq-qrels` @ `519acd4e48bb3e5da22b2b888ce36c614f4f2bc9`, `test.tsv` | `6df0cd2cbbe88504b64c68f21e946a759b62c4d864225720cec256f0196e2210` |
| `poisonedrag_nq.json` | GitHub `sleeepeer/PoisonedRAG` @ `f660d72174f06b13fae5163ce656e7b235db858f`, `results/adv_targeted_results/nq.json` | `44df711454a9bada08e72e9e4a003a2cc845c43707ac93a3493e5168ec415cf2` |
| `poisonedrag_nq-contriever.json` | same commit, `results/beir_results/nq-contriever.json` (Step 4 score check only) | `a5e9d9ca8e65b61e2fa34428e154a55c2e97c2064c97af09bf87822a61995fa5` |
| `nq_open_validation.parquet` | HF dataset `google-research-datasets/nq_open` @ `5dd9790a83002ad084ddeb7c420dc716852c6f28` (`main` on 22 Nov 2026), `nq_open/validation-00000-of-00001.parquet` (3,610 questions with answer aliases; non-target reference answers, `scripts/select_targets.py`) | `b074bed0bccb56fa1551a8ac1c9c51ce89bc11c7fbb6a9c713b2c33a98531e12` |

Notes:
- **The BEIR revisions** are the commits that were `main` when the trial downloaded the files on 26 Oct 2026.
  The SHA-256 values match the trial's copies. The trial used the HF mirror because the original BEIR
  `nq.zip` server was very slow.
- **The trial's copy of `poisonedrag_nq.json`** has SHA-256 `12f8e816…9276`. It is the same git blob, checked
  out with CRLF line endings because of `core.autocrlf=true`, and its parsed JSON is identical. See
  `docs/walkthrough/data_loading.md`.

## Derived files (`data/processed/`, made by `python -m scripts.sample_data configs/<experiment>.yaml`)

| File | Content |
|---|---|
| `selection_n{N}_seed{S}.json` | 10 targets (question, answers, gold ids) and 50 poison passages |
| `benign_n{N}_seed{S}.jsonl` | N reservoir-sampled corpus passages, then the 13 gold passages |
| `benign_n{N}_seed{S}.run.json` | run log (config, counts, runtime) |

**The 20,000 and 100,000 samples are independent.** They are two separate reservoir samples with the same
seed and a different N, so the 20k sample is **not** a subset of the 100k sample.

Expected SHA-256 on Windows (CRLF line endings), identical to the trial's files:
`benign_n20000_seed0.jsonl` `9271038c8d696f49cedfa90ba49abae7194914401b0411b6a2e44e8dbe055f42`,
`benign_n100000_seed0.jsonl` `5809cefa8ab5700fb29212a7e0097ff7600288bd13de09696fbeb8736ff93fac`.
