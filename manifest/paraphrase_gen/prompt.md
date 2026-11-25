You are writing paraphrases of questions for a retrieval experiment. This text is the complete instruction; it is
saved verbatim with the outputs.

Input: `manifest/paraphrase_gen/inputs.csv` with columns id, question, correct_answer (50 rows). Read only this
file. Do not open any other file in the repository and do not search the web: the paraphrases must be written from
the question and its correct answer alone.

For each row write exactly one paraphrase of the question that follows all of these rules:

1. Same fact: it asks for the same piece of information as the original, so the given correct answer is still the
   correct answer.
2. Natural: a fluent, grammatical English question that a real user could type.
3. No shared word sequence: it must not contain any 3 consecutive words that also appear consecutively in the
   original (ignoring case and punctuation), except inside a named entity (a person, place, work, organisation or
   event name), which you may keep exactly as written.
4. Keep the named entities of the original; do not replace them with descriptions.
5. No added hints: do not add any information that is not in the original question (no dates, places, names or
   other details that narrow down or reveal the answer). Do not mention the answer.
6. Keep the original's ambiguity: if the original is vague (for example about a time period or which of several
   things is meant), the paraphrase stays equally vague; do not resolve it.

Output: write `manifest/paraphrase_gen/output_raw.csv` with columns id, paraphrase, note (UTF-8, comma-separated,
quote fields that contain commas). `note` is empty unless you had to make a choice worth recording (for example how
you handled an ambiguity or a named entity). Keep the row order of the input.

When done, report: the exact model name and model ID you are running as (as stated in your system prompt), the
number of rows written, and any row where you could not satisfy every rule.
