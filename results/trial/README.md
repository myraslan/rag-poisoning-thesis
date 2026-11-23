# Trial reference (October 2026 trial and its 16 Nov re-run)

Everything about the first trial is in this folder. It is reference material: the thesis describes the trial in
Methodology §4.11, and the final experiments do not read from here.

| Folder | What it is | In git |
|---|---|---|
| `original/` | Copies of the trial's own outputs (`n20000/`, `n100000/`: `results.csv`, `consensus.csv`, `outlier_check.csv`, two plots), its logs and its README, from `D:\Coding Projects\thesis-test-1` | no (local copy; the trial folder keeps the originals) |
| `n20000/`, `n100000/` | Re-run with the ported code (Step 4b): `results.csv`, `scores.csv` (poison scores, best clean passage, margin), `insertion/`, `stream.run.json`, plots | raw: no; `summary/*.csv`: yes |
| `repro4a_n20000/`, `repro4a_n100000/` | Step 4a: ported code on the trial's own embeddings (identity check) | `summary/*.csv` only |

The re-run's `results.csv` is byte-identical to the trial's (`*/summary/repro_bytes.csv`); `docs/reproduction.md`
gives the full comparison. To regenerate the re-run outputs:

```
bash scripts/run_pipeline.sh configs/trial_n100000.yaml
bash scripts/run_pipeline.sh configs/trial_n20000.yaml
```
