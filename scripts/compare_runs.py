"""Compare the raw tables of two run directories (e.g. a re-run of the pilot with new code against the original
pilot outputs). NEW code.

Usage:  python -m scripts.compare_runs REF_DIR NEW_DIR STEM [STEM ...] [--max-s S] [--out CSV] [--all-tables]
For each stem (e.g. C1_o0) and each table that exists in REF_DIR (measures, graph_poison, graph_summary,
insertion), the NEW table restricted to REF's columns must be identical: same rows in the same order, same values
(lists element-wise, floats bit for bit, NA in the same places) and same dtypes. Columns that exist only in NEW
(added by later code) are listed, not compared. With --max-s, both tables are cut to s <= S, and rebuilt rows to
the rebuild snapshots <= S (the NEW run was truncated). Exits non-zero if anything differs.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TABLES = ("measures", "graph_poison", "graph_summary", "insertion")
ALL_TABLES = TABLES + ("poison_scores", "noise_floor")          # --all-tables: the B' regression rule (protocol §0)


def column_equal(x, y):
    if str(x.dtype) != str(y.dtype):
        return False, f"dtype {x.dtype} vs {y.dtype}"
    if x.dtype == object and len(x) and isinstance(x.dropna().iloc[0] if x.notna().any() else None,
                                                   (list, np.ndarray)):
        for i, (p, q) in enumerate(zip(x, y)):
            if (p is None) != (q is None) or (p is not None and not np.array_equal(np.asarray(p), np.asarray(q))):
                return False, f"row {i}: {p} vs {q}"
        return True, ""
    if not x.equals(y):
        bad = np.flatnonzero(~((x == y) | (x.isna() & y.isna())).fillna(False).to_numpy())
        return False, f"{len(bad)} rows differ, first {bad[:3]}"
    return True, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ref")
    ap.add_argument("new")
    ap.add_argument("stems", nargs="+")
    ap.add_argument("--max-s", type=int, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--all-tables", action="store_true", help="also poison_scores and noise_floor")
    args = ap.parse_args()
    rows = []
    for stem in args.stems:
        for t in (ALL_TABLES if args.all_tables else TABLES):
            pr, pn = Path(args.ref) / f"{stem}_{t}.parquet", Path(args.new) / f"{stem}_{t}.parquet"
            if not pr.exists() or not pn.exists():
                # --all-tables (a blocking rule): a missing table is a failure, except the noise floor of a run without
                # rebuilds, which neither side has
                needed = args.all_tables and (t != "noise_floor" or pr.exists() or pn.exists()
                                              or stem.split("_")[0] in ("C1", "C3"))
                if needed or pr.exists():
                    rows.append(dict(stem=stem, table=t, identical=False, new_only_columns="",
                                     detail=f"missing: {[str(p) for p in (pr, pn) if not p.exists()]}"))
                    print(f"{stem} {t}: MISSING", flush=True)
                continue
            A, B = pd.read_parquet(pr), pd.read_parquet(pn)
            if args.max_s is not None and "s" in A:
                A = A[A.s.isna() | (A.s <= args.max_s)].reset_index(drop=True)
                B = B[B.s.isna() | (B.s <= args.max_s)].reset_index(drop=True)
            missing = [c for c in A.columns if c not in B.columns]
            extra = [c for c in B.columns if c not in A.columns]
            ok, detail = not missing and len(A) == len(B), f"{len(A)} vs {len(B)} rows; missing {missing}"
            if ok:
                for c in A.columns:
                    e, d = column_equal(A[c].reset_index(drop=True), B[c].reset_index(drop=True))
                    if not e:
                        ok, detail = False, f"column {c}: {d}"
                        break
                else:
                    detail = f"{len(A)} rows x {len(A.columns)} columns identical"
            rows.append(dict(stem=stem, table=t, identical=ok, detail=detail, new_only_columns=";".join(extra)))
            print(f"{stem} {t}: {'IDENTICAL' if ok else 'DIFFERENT'} - {detail}" +
                  (f" (new columns: {extra})" if extra else ""), flush=True)
    df = pd.DataFrame(rows)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.out, index=False)
    sys.exit(0 if df.identical.all() else 1)


if __name__ == "__main__":
    main()
