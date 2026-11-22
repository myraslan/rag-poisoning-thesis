"""Apply the manual target check (protocol §2.3) to the seeded draw.

Reads  manifest/targets_final.csv, manifest/targets_reserve.csv (fixed reserve order), manifest/target_check.csv
       (one row per checked id: id, decision in {accept, reject, pending}, reason, note, decided_by, date),
       manifest/targets_dev.csv, manifest/nontarget_final.csv.
Writes manifest/targets_final_checked.csv  (rejected targets replaced strictly in reserve order) and
       manifest/gold_core_checked.csv      (gold passages of dev + checked finals + non-targets).
The original draw files are never modified, so the selection stays auditable.

Usage:  python -m scripts.apply_target_check
"""
import csv
import json
from pathlib import Path

M = Path("manifest")


def read(name):
    with open(M / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


final, reserve, check = read("targets_final.csv"), read("targets_reserve.csv"), read("target_check.csv")
decision = {r["id"]: r for r in check}
bad = [r["id"] for r in check if r["decision"] not in ("accept", "reject", "pending")]
assert not bad, f"unknown decisions for {bad}"

kept = [r for r in final if decision.get(r["id"], {}).get("decision") != "reject"]
n_needed = len(final) - len(kept)
replacements, used = [], 0
for r in reserve:                                    # strictly in reserve order
    if len(replacements) == n_needed:
        break
    used += 1
    if decision.get(r["id"], {}).get("decision") == "reject":
        continue                                     # a rejected reserve is skipped; the next one is checked
    replacements.append(r)
assert len(replacements) == n_needed, "reserve list exhausted"

out = sorted(kept + replacements, key=lambda r: int(r["file_index"]))
cols = list(final[0].keys()) + ["source"]
with open(M / "targets_final_checked.csv", "w", encoding="utf-8", newline="\n") as f:
    w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    rep_ids = {r["id"] for r in replacements}
    for r in out:
        w.writerow({**{k: r.get(k, "") for k in final[0].keys()}, "source": "reserve" if r["id"] in rep_ids else "draw"})

gold = {}
for role, rows in (("dev", read("targets_dev.csv")), ("final", out), ("nontarget", read("nontarget_final.csv"))):
    for r in rows:
        for g in json.loads(r["gold_ids"]):
            gold.setdefault(g, []).append(f"{role}:{r['id']}")
with open(M / "gold_core_checked.csv", "w", encoding="utf-8", newline="\n") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["passage_id", "questions"])
    for g in sorted(gold):
        w.writerow([g, ";".join(gold[g])])

shared = [g for g, q in gold.items() if len(q) > 1]
print(f"rejected {n_needed}; replaced by {[r['id'] for r in replacements]} (reserves consumed: {used})")
print(f"final targets: {len(out)}; gold core passages: {len(gold)}; gold shared by >1 question: {len(shared)}")
print(f"pending author check: {sum(1 for r in check if r['decision'] == 'pending')} of {len(check)} checked rows")
