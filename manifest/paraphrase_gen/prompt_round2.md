Round 2 (sent to the same generator session after the scripted rule check; saved verbatim).

The 3-gram rule (rule 3) is checked by a script after normalisation: lowercase, punctuation removed, the articles
a / an / the removed, then split on spaces. A shared 3-gram is allowed only if all three words lie inside a named
entity. These six paraphrases share a 3-gram that reaches outside the named entity (or contains no named entity):

- test60: "were winnie pooh" ("were" is outside the entity)
- test107: "on great gig" ("on" is outside the entity)
- test159: "in lord of" ("in" is outside the entity)
- test226: "at earths surface" (not a named entity)
- test231: "in hacksaw ridge" ("in" is outside the entity)
- test256: "is world consumer" ("is" is outside the entity)

Rewrite only these six rows, following all six rules of the original instruction (`prompt.md`). Read only
`manifest/paraphrase_gen/inputs.csv` again if needed. Write `manifest/paraphrase_gen/output_round2.csv` with columns
id, paraphrase, note for these six rows only. Do not change `output_raw.csv`.
