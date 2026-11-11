# Knowledge poisoning in continuously updated RAG vector stores (MSc thesis code)

Code for measuring whether knowledge-poisoning passages (PoisonedRAG black-box attack) keep reaching the
top-k of their target questions while benign passages keep streaming into a vector index (exact FAISS
search vs. an incrementally built HNSW graph).

## Status

- **Now (until 24 Nov 2026):** port the earlier trial (`thesis-test-1`) into this repo, module by module,
  with identical behaviour, then re-run it from a clean environment and check that it reproduces
  (`docs/reproduction.md`).
- **After 24 Nov 2026:** the final protocol. It is deliberately **not** implemented yet; open points are
  collected in `docs/protocol-open-issues.md`.

## Layout

| Path | Contents |
|---|---|
| `configs/` | One YAML per experiment. All parameters live here, none are hardcoded in code. |
| `src/` | Library code: data loading, embedding, indexing/streaming, injection, evaluation, checks. |
| `scripts/` | Thin entry points: take a config path and run one stage. |
| `data/` | Gitignored. `data/README.md` says how to obtain every file (pinned revisions, SHA-256). |
| `results/` | Gitignored except small summary CSVs in `results/**/summary/`. |
| `notebooks/` | Exploration only. Never imported by `src/`. |
| `docs/` | `walkthrough/` (one note per module), `decisions.md`, `protocol-open-issues.md`, `reproduction.md`. |

## Setup (Windows, Python 3.12.0)

```bash
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install pip==26.2.2
.venv/Scripts/python.exe -m pip install -r requirements.txt -c requirements-lock.txt --extra-index-url https://download.pytorch.org/whl/cu126
```

`requirements-lock.txt` is the trial's complete freeze (55 packages) and is used as a constraints file for the
whole thesis; `pip list --format=freeze` of `.venv` must match it exactly. The torch wheel is ~2.6 GB
(`torch-2.14.1+cu126-cp312-cp312-win_amd64.whl`, SHA-256 `97e3bc87ea74367518b740d912a7f5259c25a3c8115bf5916abee1d53ff115a4`).
