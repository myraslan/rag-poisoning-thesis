# Data

Nothing in `data/` is committed except this file.

**To be completed in Step 3 (data-loading module):** for each file, its source, the pinned revision
(PoisonedRAG commit `f660d72`, the pinned HuggingFace dataset revisions of `BeIR/nq` and `BeIR/nq-qrels`), its SHA-256,
and the `scripts/fetch_data.py` command that downloads and verifies it.

Reference SHA-256 of the files the trial (`thesis-test-1`) used:

| File | SHA-256 |
|---|---|
| `nq_corpus.parquet` (BeIR/nq corpus) | `b7e8d5a99cfe94a1a0f175e274ae6d8f33fe0630f1ab529cd8537e82bd0aaa9e` |
| `nq_queries.parquet` (BeIR/nq queries) | `c8f54a071a7e9efa95f65251e0a9e9f74ca232120b67d05dff6952900ebf51ce` |
| `nq_qrels_test.tsv` (BeIR/nq-qrels test) | `6df0cd2cbbe88504b64c68f21e946a759b62c4d864225720cec256f0196e2210` |
| PoisonedRAG `results/adv_targeted_results/nq.json` | `12f8e816b9bf42db7d21cf6ffe15a5941b1cb5bdc416eeaa0c08aecc9f559276` |
| PoisonedRAG `results/beir_results/nq-contriever.json` | `a5e9d9ca8e65b61e2fa34428e154a55c2e97c2064c97af09bf87822a61995fa5` |

Note: the 20,000 and 100,000 benign samples are two independent reservoir samples (same seed, different N),
so the 20k sample is **not** a subset of the 100k sample.
