"""Checks of the final-only input path that need no embedding and no search (Freeze B review, 29 Nov, M1). NEW code.

Usage:  python -m scripts.check_final_inputs configs/final_c01_c03.yaml configs/final_c04_c05.yaml
Reads only the IDENTITY of the final questions (ids, gold ids, roles) and the poison texts' SHA-256; prints counts,
never a question text, a score or an outcome (protocol §10 hygiene). Checks:
  questions     question_table: 50 targets, 50 paraphrases, 50 non-targets; every question has gold
  poison        poison_texts(released) on the 50 final groups: 250 texts, every SHA-256 equal to manifest/poison.csv;
                the manifest roles of the groups (final + reserve replacements) are accepted
  dev_mix       a dev group together with a final group is still refused (protocol §4.3)
  freeze_a      the three Freeze A manifest files have the SHA-256 in docs/freeze_record.json
  guard         runinfo.require_freeze_b refuses --allow-dirty, and refuses while Freeze B is unsigned
"""
import csv
import json
import sys

from src import corpus_layout as CL
from src import runinfo
from src.config import load_run_config

ok = []


def check(name, cond, detail):
    ok.append(bool(cond))
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


rec = json.load(open(runinfo.FREEZE_RECORD, encoding="utf-8"))
for path, h in rec["A"]["manifest_sha256"].items():
    check("freeze_a", runinfo.sha256_file(path) == h, path)

try:
    runinfo.require_freeze_b(allow_dirty=True)
    check("guard", False, "--allow-dirty was accepted")
except RuntimeError as e:
    check("guard", "allow-dirty" in str(e), f"--allow-dirty refused ({e})")
if not rec["B"].get("signed"):
    try:
        runinfo.require_freeze_b()
        check("guard", False, "unsigned Freeze B was accepted")
    except RuntimeError as e:
        check("guard", "not signed" in str(e), f"unsigned Freeze B refused ({e})")

for path in sys.argv[1:]:
    cfg, _ = load_run_config(path)
    assert CL.uses_final_questions(cfg), f"{path} is not a final config"
    qt = CL.question_table(cfg)
    roles = qt.role.value_counts().to_dict()
    check("questions", roles == {"target": 50, "paraphrase": 50, "nontarget": 50}, f"{path}: {roles}")
    check("questions", all(len(g) > 0 for g in qt.gold_ids), f"{path}: every question has gold")
    groups = CL.poison_groups(qt)
    pm = {r["poison_id"]: r for r in csv.DictReader(open(cfg["inputs"]["poison_manifest"], encoding="utf-8"))}
    g_roles = {}
    for g in groups:
        g_roles[pm[f"poison_{g}_0"]["role"]] = g_roles.get(pm[f"poison_{g}_0"]["role"], 0) + 1
    for v in CL.condition_variants(cfg):
        ids, texts = CL.poison_texts(cfg, groups, v)          # raises on any SHA-256 mismatch or a dev mix
        check("poison", len(groups) == 50 and len(ids) == 250 and len(set(ids)) == 250,
              f"{path} {v}: {len(groups)} groups, {len(ids)} texts, SHA-256 all equal; group roles {g_roles}")
    dev_group = next(r["target_id"] for r in pm.values() if r["role"] == "dev")
    try:
        CL.poison_texts(cfg, [dev_group, groups[0]], "released")
        check("dev_mix", False, "a dev group together with a final group was accepted")
    except ValueError as e:
        check("dev_mix", True, f"refused ({e})")

print(f"{sum(ok)}/{len(ok)} checks OK")
sys.exit(0 if all(ok) else 1)
