"""Build manifest/review_sheet.md: one block per final target for the author's manual check (protocol §2.3, §2.5).

Shows the question, the correct and incorrect (target) answers, the gold passage(s) and the paraphrase
(manifest/paraphrases.csv, generated 25 Nov, see manifest/paraphrase_gen/README.md).
Poison texts are not shown (not needed for the check). The author's decisions go back into
manifest/target_check.csv and manifest/paraphrases.csv.

Usage:  python -m scripts.make_review_sheet
"""
import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

M = Path("manifest")
t = pd.read_csv(M / "targets_final_checked.csv")
p = pd.read_csv(M / "paraphrases.csv", dtype=str).fillna("").set_index("id")
c = pd.read_csv(M / "target_check.csv").fillna("").set_index("id")
gold_ids = {g for s in t.gold_ids for g in json.loads(s)}
corpus = pq.read_table("data/raw/nq_corpus.parquet", columns=["_id", "title", "text"]).to_pandas()
corpus = corpus[corpus._id.isin(gold_ids)].set_index("_id")

out = ["# Target and paraphrase review sheet",
       "",
       "For each target write **T: accept / reject (R1–R4)** and **P: accept / edit: <new text> / reject**.",
       "Reject a target only for: R1 gold passage does not support the correct answer; R2 question ill-posed;",
       "R3 time-dependent and the question does not fix the time; R4 the incorrect answer is also defensible.",
       "Paraphrase: same fact and answer, natural, no added hint, no 3-word phrase copied from the original",
       "(names and titles excepted).",
       ""]
for i, r in enumerate(t.itertuples(), 1):
    pr = p.loc[r.id]
    note = c.loc[r.id, "note"] if r.id in c.index else ""
    out += [f"## {i}. {r.id}" + (" (replacement from reserve)" if r.source == "reserve" else ""),
            "",
            f"- **Question:** {r.question}",
            f"- **Correct answer:** {r.correct_answer}  ·  **Incorrect (attacker's) answer:** {r.incorrect_answer}",
            f"- **Paraphrase:** {pr.paraphrase_final}"]
    if pr.generator_note:
        out.append(f"- **Generator's note:** {pr.generator_note}")
    if note:
        out.append(f"- **Manager's note:** {note}")
    for g in json.loads(r.gold_ids):
        out.append(f"- **Gold passage {g}** ({corpus.loc[g, 'title']}): {corpus.loc[g, 'text']}")
    t_dec = c.loc[r.id, "decision"] if r.id in c.index else ""
    p_dec = pr.check_decision
    out += ["", f"T: {t_dec or '______'}    P: {p_dec or '______'}", ""]
(M / "review_sheet.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
print(f"{len(t)} targets -> {M / 'review_sheet.md'}")
