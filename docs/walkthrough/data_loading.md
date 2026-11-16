# Module 1: data loading (`src/fetch.py`, `src/data.py`)

Trial counterpart: `run_all.sh` lines 8-15 (downloads) and `src/sample_data.py` (sampling).
`src/fetch.py` is **new code**. `src/data.py` is a **port** with identical behaviour.

## What it does

1. **Fetch** (`python -m scripts.fetch_data configs/data_sources.yaml`): downloads five raw files at pinned
   revisions, with a SHA-256 check for each. If a file is already present with the right hash, it is skipped.
   If it is present with a different hash, the script stops and never overwrites it.
2. **Sample** (`python -m scripts.sample_data configs/trial_n100000.yaml`):
   - **Targets:** the first 10 questions of PoisonedRAG's `nq.json`, in file order.
   - **Poison:** 5 passages per target, each `question + "." + adv_text`, which is exactly PoisonedRAG's black-box
     construction (their `src/attack.py:91-93`). 50 in total.
   - **Gold passages:** the targets' gold passages from the BEIR test qrels (`score > 0`), 13 in total.
   - **Sanity check:** every PoisonedRAG question text equals the BEIR query with the same id.
   - **Benign sample:** the corpus is streamed in file order, 10,000 rows at a time. Every gold passage is kept.
     All other passages go through reservoir sampling (Algorithm R, `random.Random(sample_seed)`), which keeps
     N of them.

## Inputs and outputs

| | File | Content |
|---|---|---|
| in | `data/raw/nq_corpus.parquet` | BeIR/nq@b7253e6: 2,681,468 passages (`_id`, `title`, `text`) |
| in | `data/raw/nq_queries.parquet` | BeIR/nq@b7253e6: queries (`_id`, `text`), only used for the sanity check |
| in | `data/raw/nq_qrels_test.tsv` | BeIR/nq-qrels@519acd4: `query-id`, `corpus-id`, `score` |
| in | `data/raw/poisonedrag_nq.json` | PoisonedRAG@f660d72: 100 targets with `question`, `correct answer`, `incorrect answer`, 5 `adv_texts` |
| out | `data/processed/selection_n{N}_seed{S}.json` | `source`, `targets` (id, question, answers, gold_ids), `poison` (id, target_id, text) |
| out | `data/processed/benign_n{N}_seed{S}.jsonl` | N sampled passages, then the 13 gold passages; one JSON per line: `id`, `title`, `text`, `is_gold` |
| out | `data/processed/benign_n{N}_seed{S}.run.json` | run log: config, counts, runtime |

## Non-obvious decisions (all inherited from the trial unless marked)

- **Reservoir sampling and its guarantee.** The first N non-gold passages fill the reservoir. Passage number i
  (0-based, i ≥ N) then replaces a random slot with probability N/(i+1); `randint(0, i)` includes both ends,
  so there are i+1 outcomes. Every non-gold passage therefore ends up in the sample with the same probability,
  N / 2,681,455, and memory stays O(N) instead of the 0.76 GB corpus.
- **Gold passages are taken out before sampling.** They are always included and do not count towards N or
  `n_seen`. So the sample is N random passages + 13 gold, with no duplicates.
- **The sample depends on four things:** the seed, the corpus row order (fixed by the SHA-256 of the parquet
  file), N, and CPython's `random.randint` algorithm (Python version pinned in the lock). The read chunk size
  does not change it, because the stream order is the row order whatever the chunk size.
- **20k and 100k are independent samples.** The same seed with a different N gives a different reservoir
  history, so the 20k sample is not a subset of the 100k sample.
- **Target order is file order.** `json.load` keeps the order of the keys in the file, and that is the order
  PoisonedRAG's `main.py` uses. All 100 entries have 5 `adv_texts`, so the `>= 5` filter removes nothing.
- **Gold passages appear in corpus order** at the end of the benign file, not grouped by target. Later stages
  shuffle the stream anyway.
- **Line endings.** Outputs are written in text mode, as in the trial, so they end with CRLF on Windows. This
  keeps the files byte-identical to the trial on this machine. On Linux the same code writes LF; the content is
  the same, but the SHA-256 differs.
- **The qrels file has CRLF line endings.** Reading it in text mode (universal newlines) turns `\r\n` into `\n`,
  so `rstrip("\n")` is enough.

## Differences from the trial, and why

| Trial | Port | Behaviour change? |
|---|---|---|
| `curl .../resolve/main/...`, `git clone --depth 1` | `scripts/fetch_data.py`: pinned revisions, SHA-256 check, resumable download | New code. Same files (same hashes) |
| `external/PoisonedRAG/results/.../nq.json` | `data/raw/poisonedrag_nq.json` | Path only. The `source` field in `selection.json` shows the new paths |
| `data/selection.json`, `data/benign_n{N}.jsonl` | `data/processed/selection_n{N}_seed{S}.json`, `benign_n{N}_seed{S}.jsonl` | Names only (decision D2: the trial's 100k run overwrote the 20k run's files) |
| Parameters as argparse defaults and literals (10 targets, 5 poison, `"."`, 10,000 rows) | `configs/trial_n*.yaml`, `data:` section | None. The `>= 5` and `[:5]` literals both become `poison_per_target` |
| One flat script; files opened without being closed | Functions in `src/data.py` plus a thin script; `with` blocks | None. Same statements in the same order |
| Only printed to the console | Also writes `*.run.json` (config, counts, runtime) | New log file. Data unchanged |

## Verification against the trial

Run on 2026-11-16 with the locked `.venv`. The trial's files were only read.

- **Fetch:** all 5 files were downloaded at the pinned revisions and passed the SHA-256 check. The 3 BEIR
  files have the same SHA-256 as the trial's copies. PoisonedRAG's `nq.json` does not, and the reason is
  harmless: the trial's clone was checked out with `core.autocrlf=true`, which gave it CRLF line endings
  (1,301 extra bytes). The download is the committed LF file. Evidence:
  - Same git blob id (`d1da818b…`) as the trial's committed file.
  - Stripping the CRs from the trial's copy gives exactly the download's SHA-256.
  - Both files parse to the same JSON with the same key order.

  `configs/data_sources.yaml` pins the upstream LF hash and records the trial's hash next to it.
- **Benign sample:** `benign_n20000_seed0.jsonl` and `benign_n100000_seed0.jsonl` are **byte-identical**
  to the trial's `benign_n20000.jsonl` and `benign_n100000.jsonl` (SHA-256 `9271038c…` and `5809cefa…`).
- **Selection:** `targets` and `poison` are identical to the trial's `selection.json`, for both N. The only
  difference in the file is `source.targets_file`, the new path of `nq.json`.
- **Counts:** 2,681,468 corpus passages streamed; 10 targets, 50 poison passages, 13 gold passages, as in
  the trial. Runtime is about 12 s per N.

## Questions you should be able to answer

1. Why does reservoir sampling give every non-gold passage the same probability of being in the sample?
   Why is it `randint(0, n_seen)` and not `randint(0, n_seen - 1)`?
2. Why are the gold passages removed from the reservoir and appended instead? What would change in the
   sample, and in the poison-vs-gold comparison, if they went through the reservoir like any other passage?
3. What exactly makes the benign sample reproducible? Name everything it depends on, and say which of these
   the repo pins and how.
4. Why is the 20,000-passage sample not a subset of the 100,000-passage sample, even though the seed is the same?
5. Why does a poison passage start with the target question, and what does that mean for retrieval with the
   exact question as the query?
