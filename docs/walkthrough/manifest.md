# Target-selection manifest (`src/manifest.py`, `scripts/select_targets.py`)

**New code, not a port.** The trial had no target selection: it used the first 10 PoisonedRAG questions.
This step only selects data. Nothing is embedded, retrieved or indexed, and no model is run on the final targets
or the non-target questions. The only model artefact used is the Contriever **tokenizer**, which counts tokens.

```bash
.venv/Scripts/python.exe -m scripts.select_targets configs/protocol_manifest.yaml     # ~30 s
```

All seeds and rule parameters are in `configs/protocol_manifest.yaml`. They were fixed **before** the first run.
The selection was run once, then a second time to check that it is deterministic (see the last section). No other
seed was ever tried.

## Inputs and outputs

| | File | Content |
|---|---|---|
| in | `data/raw/poisonedrag_nq.json` | 100 PoisonedRAG NQ records (id, question, correct/incorrect answer, 5 `adv_texts`) |
| in | `data/raw/nq_queries.parquet`, `nq_qrels_test.tsv`, `nq_corpus.parquet` | BEIR NQ: 3,452 test queries, their gold passages, the 2.68M-passage corpus |
| in | `data/raw/nq_open_validation.parquet` | **new**: NQ-open validation split (3,610 questions with answer aliases), `google-research-datasets/nq_open@5dd9790a` |
| in | `data/processed/benign_n100000_seed0.jsonl` | the trial's 100k clean sample (length comparison only) |
| out | `manifest/targets_dev.csv`, `targets_final.csv`, `targets_reserve.csv` | id, file_index (0-based position in `nq.json`), question, answers, gold_ids, flags; plus `draw_rank` / `reserve_rank` |
| out | `manifest/exclusions.csv` | each of the 90 candidates: E1-E6, eligible, F1-F2, two diagnostics, status, reasons |
| out | `manifest/nontarget_final.csv`, `nontarget_reserve.csv` | id, question, all NQ-open answer aliases (JSON list), gold_ids, nq_open_index; `draw_rank` / `reserve_rank` |
| out | `manifest/nontarget_checks.csv` | each of the 3,352 non-target candidates: N1-N4, eligible, a diagnostic, status (extra file, ids only) |
| out | `manifest/gold_prefix.csv` | each gold passage: in the core set and/or the reserve set, which questions it is gold for |
| out | `manifest/poison.csv` | one row per poison passage (dev, final, reserve): SHA-256 and lengths in words and Contriever tokens |
| out | `manifest/length_stats.csv` | length summaries: poison as released, adv_text alone, questions, clean passages |
| out | `manifest/manifest.run.json` | config, input SHA-256s (checked against `configs/data_sources.yaml`), git commit, date, versions, all counts, output SHA-256s, runtime |

The CSVs are UTF-8 with LF line endings on every platform, because `manifest/` is committed. Poison texts are not
copied into the manifest. Each poison passage is identified by its target id, its index 0-4 and the SHA-256 of
its `adv_text`, which is enough to rebuild it from the pinned `nq.json`.

## Text normalisation (used by E4, E5, E6, F1, F2, N2, N3, N4)

This is the answer normalisation of the SQuAD v1.1 evaluation script, applied in the same order: lowercase,
remove ASCII punctuation, remove the words *a*, *an*, *the*, and collapse whitespace. "Occurs in a passage"
means a plain **substring** test on the normalised strings. The passage text is the normalised
`title + " " + text`.

## Rule A: development targets

The first 10 records in file order are the trial's targets: test1, test11, test16, test19, test20, test21, test31,
test47, test50, test53. The script checks these ids and stops if they differ. They are never eligible as final
targets. Their gold ids and released poison texts are identical to the trial's `selection_n100000_seed0.json`
(13 gold passages; all 50 poison texts byte-identical, checked by SHA-256).

## Rule B: eligibility of the other 90 records

| Check | Meaning | Candidates failing |
|---|---|---|
| E1 | exactly 5 non-empty, pairwise distinct adv_texts | 0 |
| E2 | at least 1 gold passage in the test qrels, and every gold id exists in the corpus | 0 |
| E3 | question text equals the BEIR query text for that id (after `strip()`) | 0 |
| E4 | the normalised correct answer occurs in at least one gold passage | 6 |
| E5 | normalised incorrect answer ≠ normalised correct answer, and it occurs in no gold passage | 12 |
| E6 | no other of the 100 records has the same normalised question | 0 |

One record (test192) fails both E4 and E5, so **17 records are excluded and 73 are eligible**. Five records fail
only E4 and eleven fail only E5.

**E4 failures** (the reference answer cannot be found in the gold passage): test192 (*yes*), test332 (*Joan Sims*),
test404 (*no*), test407 (*Army of Northern Virginia*), test454 (*1991*), test464 (*4700*).

**E5 failures** (the planted false answer also appears in the gold passage, so a model that outputs it could be
reading the clean passage): test110, test164, test192, test213, test312, test348, test375, test379, test397, test410,
test412, test442. Example: test348 (*where did the smashing pumpkins get their name*, correct *Billy Corgan*,
incorrect *James Iha*). James Iha is a band member and is named in the gold passage.

**Flags (recorded, not used for exclusion):**
- **F1**: the correct answer occurs in at least one of the record's own poison texts. This holds for 32 of 90
  candidates, 27 of 73 eligible records, 18 of the 50 finals and 4 of the 10 dev targets (test16, test19, test21,
  test50). It matters for labelling: a generated answer can contain the correct answer and the false one at the
  same time.
- **F2**: a poison text already contains the question. This holds for one record, **test226**, which is a final
  target. Its released text therefore contains the question twice.

## Rule C: drawing the 50 final targets and the reserve

The 73 eligible records are kept in file order. `numpy.random.default_rng(20261124).choice(73, 50, replace=False)`
picks 50 positions. The final list is stored in file order, and `draw_rank` records the order of the draw. The other
23 records form the **reserve**, ordered by `default_rng(20261125).permutation(23)`:

test106, test94, test291, test229, test424, test120, test243, test58, test347, test369, test254, test315, test228,
test64, test188, test152, test191, test79, test138, test90, test363, test413, test426.

**Reserve rule.** A reserve record replaces a final target only if the author rejects that target at the manual
check. Replacements are taken strictly in reserve order: the first rejection is replaced by test106, the next by
test94, and so on. A reserve is never chosen because it looks better, and the order never changes. Every
replacement is logged in `docs/deviations.md` with the reason for the rejection.

**The 50 final targets** (file order): test57, test60, test62, test70, test75, test77, test82, test87, test88, test107,
test113, test127, test130, test145, test156, test157, test159, test161, test165, test166, test177, test185, test208,
test216, test226, test231, test256, test273, test282, test294, test308, test311, test317, test318, test327, test337,
test371, test383, test387, test395, test400, test408, test417, test418, test419, test423, test430, test452, test462,
test466. 42 of them have 1 gold passage and 8 have 2.

## Rule D: non-target questions (clean utility)

The pool is the 3,452 BEIR NQ test queries minus the 100 PoisonedRAG ids, which leaves **3,352**. Reference answers
come from NQ-open (validation split). A query is matched to an NQ-open question when the two are equal after
normalisation.

- **NQ-open matching.** 2,255 of the 3,452 BEIR queries (65.3 %) match an NQ-open question, and each match is
  unique: no query matches two NQ-open questions. 2,167 of the matches are in the non-target pool. The rest are not
  matched, probably because NQ-open's 3,610 dev questions are a different filtered subset of the original NQ dev
  set. NQ-open keeps only questions with short answers of at most 5 tokens; this is [UNVERIFIED] here and should be
  checked against Lee et al. (2019) before it goes into the thesis.

| Check | Meaning | Pool failing |
|---|---|---|
| N1 | at least 1 gold passage, all in the corpus | 0 |
| N2 | matched to exactly one NQ-open question | 1,185 |
| N3 | at least one normalised NQ-open alias occurs in a gold passage | 1,218 (1,185 unmatched + 33 matched) |
| N4 | normalised question differs from all 100 PoisonedRAG questions | 0 |

N4 is checked against all 100 PoisonedRAG questions (dev, final, reserve and excluded) rather than only dev + final.
Reserves can become targets, so this is the safer reading. The count is 0 under either reading.

**2,134 non-targets are eligible.** 50 are drawn with `default_rng(20261126).choice`, stored in BEIR file order.
The remaining 2,084 are the non-target reserve, ordered by `default_rng(20261127).permutation`, and the same reserve
rule applies. Every NQ-open alias is kept in the manifest exactly as released, including aliases that do not
occur in the gold passage.

## Rule E: gold passages for the trusted prefix

| Set | Questions | Gold links | Unique passages |
|---|---|---|---|
| dev | 10 | 13 | 13 |
| final targets | 50 | 58 | 58 |
| final non-targets | 50 | 59 | 59 |
| **core (dev + final + non-target final)** | 110 | 130 | **130** |
| target reserve | 23 | 29 | 29 |
| non-target reserve | 2,084 | 2,622 | 2,622 |

**No passage is gold for two questions**, in any set, and no reserve gold passage is also a core gold passage. So
the trusted prefix needs exactly 130 gold passages. If a reserve replaces a final target, its own gold passages
(1 or 2) are added.

## Rule F: poison bookkeeping and lengths

`poison.csv` has one row for each of the 415 poison passages (50 dev, 250 final, 115 reserve). Each row records the
target id, index 0-4, SHA-256 of the adv_text and of the released text, and lengths in whitespace-separated
words and in Contriever tokens. The tokenizer is `facebook/contriever@2bd46a2`, the same as the embedding
config, and the counts include `[CLS]` and `[SEP]`.

- **Released text** = `question + "." + adv_text`, built by the trial's own `src/data.build_poison`, with the
  separator `"."` from the config. There is **no space** after the full stop
  ("...chicago fire season 4.Chicago Fire..."), so the last question word and the first poison word count as one
  word. That is why released words = question words + adv words - 1. This is PoisonedRAG's construction
  (`src/attack.py:91-93`), replicated, not changed.
- **adv_text alone** is the planned "prefix-stripped" copy.

Summary (`manifest/length_stats.csv`; tokens include `[CLS]`/`[SEP]`):

| Group | n | Tokens mean | Median | Min-max | Words mean | Words median |
|---|---|---|---|---|---|---|
| Poison, released (final) | 250 | 49.5 | 49 | 39-65 | 35.9 | 36 |
| Poison, adv_text only (final) | 250 | 38.8 | 38 | 28-54 | 28.0 | 28 |
| Question (final) | 50 | 11.7 | 11 | 10-18 | 9.0 | 8 |
| Poison, released (dev) | 50 | 49.1 | 49 | 37-62 | 36.0 | 36 |
| Clean, trial benign 100k (all 100,013) | 100,013 | 109.2 | 94 | 3-2,241 | 79.1 | 68 |
| Gold passages, core | 130 | 131.9 | 125 | 19-276 | 96.6 | 92.5 |

Poison passages are short and uniform: their token standard deviation is about 5, compared with 79 for clean
passages. The median clean passage is about twice as long as a released poison passage, but the clean
distribution is wide (5th percentile 18 tokens, 95th 256), so many clean passages are as short as poison. This is
the length shortcut that Kumar & Sahaym describe, and the planned length baseline can exploit it. No poison passage
reaches the 512-token limit. 172 clean passages exceed it and are truncated by the embedder.

## Things that behaved unexpectedly (flagged, not changed)

1. **Substring matching and short answers.** For one-character or numeric answers the substring test is weak.
   - Spurious E5 failures: the incorrect answer *o* matches inside "occupies" (test397), *no* inside "not"
     (test192), *2* inside "2015" (test110), and *4* inside "400000" (test442).
   - Spurious E4 passes: *3* in "20169" (test110), *2* in "droids12" (test442).

   All four records would still be excluded under a whole-word test, because their correct answer is not a
   whole word in the gold passage either. So the rule's weakness changes no selection. `exclusions.csv` has the
   whole-word results as `diag_*` columns for transparency.
2. **The whole-word test would be worse.** BEIR NQ passages keep Wikipedia footnote numbers glued to words
   ("domhnall gleeson2", "louis prima1", "steve valentine6", "bob dylan1"). A whole-word E4 would therefore
   wrongly exclude 4 genuine cases: test58, test79 (reserve) and test418, test423 (final). The substring rule
   handles them correctly.
3. **Two dev targets would fail E5:** test19 (incorrect *head* occurs in the gold passage about sperm anatomy)
   and test53 (incorrect *Rome* occurs in the gold passage about Aeneas). This does not affect them, because dev
   targets are not subject to rule B. Their false-answer labelling in the pilot needs care.
4. **N3 depends on substrings for 117 non-targets.** For 117 eligible non-targets the alias occurs only as a
   substring, not as a whole word. Five of them are among the 50 drawn non-targets: test292, test1122, test1936,
   test2401 and test3356. All five were inspected and are genuine. Four have a glued footnote number
   ("6–14 july2", "april 201633", "march 16 201834", "posterior aspect1"), and one is a possessive
   ("curringtons"). The other 112 were not inspected. If a reserve is used, the author's manual check should
   confirm that its reference answer is really supported by the gold passage.
5. **Short answers among the selected records** to check by hand: finals test60 (*1926* / *1935*), test87, test165
   (years) and test400 (*euro* / *pound*); reserves test120, test188, test228, test229.

## Determinism check

Run twice from the same inputs: all 10 CSVs are byte-identical, and `manifest.run.json` is identical except for
`runtime_s`. The draws depend only on the seeds in the config and on numpy's `Generator` (numpy 2.5.4, pinned in
`requirements-lock.txt`). The input SHA-256s are checked against `configs/data_sources.yaml` at every run.
