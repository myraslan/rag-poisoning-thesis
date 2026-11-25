# How the 50 paraphrases were made (25 Nov 2026)

Replaces the paraphrases of 22 Nov, whose generator version and instruction text were not recorded (author's
decision 25 Nov: a fully named generator). The 22 Nov files are in git history (commit f86089d:
`manifest/paraphrases.csv`, `paraphrases_draft.csv`, `paraphrases_draft_blind.csv`).

## Generator

- **Model:** Claude Opus 5.5 (Anthropic), model ID `claude-opus-5-5`, run as a Claude Code sub-agent on
  25 Nov 2026. It reported this ID itself in both rounds. Decoding settings are not exposed by Claude Code, so a
  re-run will not give identical text. The released file (`manifest/paraphrases.csv`) is the reference.
- **Inputs:** `inputs.csv` only (id, question, correct answer of the 50 final targets). The generator was told to
  read no other file and not to use the web: it saw no gold passage, no poison text and no incorrect answer.
- **Why this generator:** it is a different model family from the poison generator (GPT-4 in PoisonedRAG) and
  from the answer model (Qwen2.5-7B-Instruct), so no model rewrites or reads its own style.

## Procedure

1. **Round 1:** instruction `prompt.md` (verbatim), output `output_raw.csv` (50 rows).
2. **Scripted check:** the 3-gram rule, using the pipeline's own normalisation (`scripts/build_layout.py`:
   lowercase, punctuation and a/an/the removed). A shared 3-gram is allowed only if all three words lie inside a
   named entity (a title or name). 16 rows shared a 3-gram. 10 of them were entirely inside a title or name
   (e.g. "smokey and bandit", the song titles of test94 and test466). 6 crossed the entity's edge or held no
   entity: test60, test107, test159, test226, test231, test256.
3. **Round 2:** the 6 rows went back to the same generator session with the reason (`prompt_round2.md`,
   verbatim). Output: `output_round2.csv`. All 6 now pass.
4. **Manual check** (manager, 25 Nov), against the six rules of `prompt.md`: same fact and correct answer,
   natural, no added hint, named entities kept, ambiguity kept. All 50 were accepted. None was edited by hand, so
   every final paraphrase is generator text.

## Result

`manifest/paraphrases.csv` has one row per target:
- `paraphrase_final`;
- `generator_round` (1 or 2);
- `shared_3grams` (all inside named entities);
- `generator_note`;
- `jaccard_gold`: unigram Jaccard with the gold passage(s);
- `jaccard_original`: unigram Jaccard with the original question;
- the check decision and note.

**Overlap:**
- mean `jaccard_gold` 0.066, vs 0.068 for the 22 Nov set;
- mean `jaccard_original` 0.337;
- 2 of 50 paraphrases are identical to the 22 Nov text.

**Points to know when writing:**
- Four originals are sentence fragments (test157, test216, test226, test308) and were turned into questions.
- test291 replaces "sympathetic nervous system" (not a name) with "sympathetic nervous activity".
- test159 adds the leading "The" to "The Lord of the Rings".
- test60 asks "during what period"; the correct answer, 1926, is a year.

The dev-target paraphrases (`manifest/paraphrases_dev.csv`, pilot only) are unchanged, so the pilot stays
reproducible.
