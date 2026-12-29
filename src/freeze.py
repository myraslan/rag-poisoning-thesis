"""Which code may touch the FINAL questions, after the B / B' split (protocol §0). NEW code, 16 Dec.

Three cases, decided by the config and the flags:
  C1-C5 (Freeze B)      runinfo.require_freeze_b, unchanged: the code must be the Freeze B commit.
  RQ3 (Freeze B')       any config with a filter, a mixed or padded batch or exact-only search: the entry "B_prime" of
                        docs/freeze_record.json must be signed, and code, configs and requirements at HEAD must equal
                        its commit.
  B' regression         the one use of unsigned B' code on final questions that protocol §0 orders: C1 o0 and C3 o0
                        are repeated with the B' code and compared bit for bit with the Freeze B outputs. Only these
                        two jobs, only from the unchanged Freeze B configs, and never into results/final.
  C6 (Freeze C6)        any final config with prefix-stripped poison (reinstated by the author after the RQ3 runs,
                        deviation 30 Dec): only configs/final_c06.yaml, no filter (C10 is not reinstated); the entry
                        "C6" of docs/freeze_record.json must be signed and code, configs and requirements at HEAD must
                        equal its commit. The jobs also need the SHA-256 of the stripped-poison embedding in that entry;
                        build_layout, which makes the embedding, may run before they are recorded.
Always: clean tree (code, configs, manifest, freeze record), Freeze A hashes, no --allow-dirty, and the config must BE
one of the frozen files below (an edited copy anywhere else is refused; review 16 Dec, M1). Freeze B' also binds the
git-ignored filter data (sets, embeddings, reference, thresholds) by SHA-256 (review M2).
src/runinfo.py is not edited, because the signed RQ1-RQ2 analysis record pins it. Its clean-tree test has a gap, found
16 Dec: `git status --porcelain` output is stripped, so an unstaged change (" M path") in the FIRST listed file loses
its leading space, its path is cut by one character and the file is not recognised as code. `dirty_code` below reads
`--porcelain -z` unstripped and is used by every stage from now on. No earlier result is affected: every run.json also
stores the plain `dirty` flag, which does not depend on the paths.
"""
import json
import subprocess
from pathlib import Path

from src import runinfo
from src.stream_final import validate_condition

CONFIGS_B = ("configs/final_c01_c03.yaml", "configs/final_c04_c05.yaml")
CONFIGS_B_PRIME = ("configs/final_c07_c09.yaml", "configs/final_exact_c11_c12.yaml")
CONFIG_CONTROLS = "configs/filters.yaml"
FINAL_RESULTS = "results/final"
FILTER_DATA = ("data/processed/filter_sets.parquet", "data/processed/filters.npz", "data/processed/filters.json",
               *(f"data/emb/contriever_filter_{x}{e}" for x in ("controls", "padding", "calibration")
                 for e in (".npy", "_ids.json")))
CONFIGS_C6 = ("configs/final_c06.yaml",)
C6_DATA = ("data/emb/contriever_poison_stripped_final.npy", "data/emb/contriever_poison_stripped_final_ids.json")
REGRESSION_JOBS = {("C1", 0), ("C3", 0)}
REGRESSION_FROZEN = ("configs/final_base.yaml", "configs/final_c01_c03.yaml", "requirements.txt",
                     "requirements-lock.txt", "manifest")


def dirty_paths(prefixes):
    """Changed or untracked files under `prefixes` (git status --porcelain -z: 'XY path', renames add the old path)."""
    raw = subprocess.run(["git", "status", "--porcelain", "-z", "--untracked-files=all"], capture_output=True,
                         encoding="utf-8", errors="surrogateescape", check=True).stdout
    parts, out, i = raw.split("\0"), [], 0
    while i < len(parts):
        e = parts[i]
        if e:
            out.append(e[3:])
            if e[0] in "RC" or e[1] in "RC":
                i += 1
                out.append(parts[i])
        i += 1
    return sorted(p for p in out if p.startswith(tuple(prefixes)))


def require_clean(allow_dirty=False):
    """runinfo.require_clean without its gap: no uncommitted change under src/, scripts/ or configs/."""
    dirty = dirty_paths(runinfo.CODE_DIRS)
    if dirty and not allow_dirty:
        raise RuntimeError("uncommitted changes under src/, scripts/ or configs/ (commit first, or pass "
                           f"--allow-dirty for a development run): {dirty}")
    return dirty


def uses_rq3(cfg):
    for name, cond in (cfg.get("conditions") or {}).items():
        c = validate_condition(name, cond)
        if c["admission"] != "none" or c["injection"] == "mixed" or c["padded"] or c["search"] == "exact":
            return True
    return False


def uses_stripped(cfg):
    """True if a condition of the config uses the prefix-stripped poison (C6)."""
    return any(validate_condition(name, cond)["poison"] == "stripped"
               for name, cond in (cfg.get("conditions") or {}).items())


def uses_final(cfg):
    """True if the config searches the final questions: by its declared source, or by naming one of their caches."""
    from src import corpus_layout as CL
    spec = CL.question_spec(cfg)
    caches = [spec.get("cache")] + [v.get("cache") for v in spec.values() if isinstance(v, dict)]
    caches += [v.get("cache") for v in cfg.get("poison", {}).values() if isinstance(v, dict)]
    return CL.uses_final_questions(cfg) or any(str(c).endswith("_final") for c in caches if c)


def _same_file(path, allowed):
    """`path` is one of the repo files `allowed` (compared as resolved paths), and git tracks it."""
    hit = [a for a in allowed if Path(path).resolve() == Path(a).resolve()]
    if not hit:
        raise RuntimeError(f"{path} is not one of the frozen configs {list(allowed)}")
    subprocess.run(["git", "ls-files", "--error-unmatch", hit[0]], capture_output=True, check=True)


def filter_data_hashes():
    return {p: runinfo.sha256_file(p) for p in FILTER_DATA}


def _common(allow_dirty):
    if allow_dirty:
        raise RuntimeError("--allow-dirty is not allowed for runs on the final questions")
    rec = json.load(open(runinfo.FREEZE_RECORD, encoding="utf-8"))
    dirty = dirty_paths(runinfo.CODE_DIRS + ("manifest/", runinfo.FREEZE_RECORD))
    if dirty:
        raise RuntimeError(f"uncommitted changes in frozen files: {dirty}")
    for path, h in rec["A"]["manifest_sha256"].items():
        if runinfo.sha256_file(path) != h:
            raise RuntimeError(f"{path} differs from its Freeze A SHA-256")
    return rec


def _diff(commit, paths):
    return subprocess.run(["git", "diff", "--name-only", commit, "HEAD", "--", *paths],
                          capture_output=True, text=True, check=True).stdout.split()


def same_code(commit):
    """True if code, configs and requirements at HEAD equal those of `commit` (later commits of documents or result
    summaries do not matter). An unknown commit counts as different."""
    try:
        return not _diff(commit, runinfo.FROZEN_CODE)
    except subprocess.CalledProcessError:
        return False


def require_b_prime(config_path, allow_dirty=False, allowed=CONFIGS_B_PRIME):
    _same_file(config_path, allowed)
    rec = _common(allow_dirty)
    b = rec.get("B_prime") or {}
    if not b.get("signed") or not b.get("commit"):
        raise RuntimeError(f"Freeze B' is not signed in {runinfo.FREEZE_RECORD}; the RQ3 runs on the final questions "
                           "and the filter controls may not start yet")
    diff = _diff(b["commit"], runinfo.FROZEN_CODE)
    if diff:
        raise RuntimeError(f"code differs from the Freeze B' commit {b['commit'][:7]}: {diff}")
    want = b.get("data_sha256") or {}
    if set(want) != set(FILTER_DATA):
        raise RuntimeError("the Freeze B' entry does not list the SHA-256 of every filter data file")
    bad = [p for p, h in want.items() if not Path(p).exists() or runinfo.sha256_file(p) != h]
    if bad:
        raise RuntimeError(f"filter data differ from Freeze B': {bad}")
    return {"A": rec["A"], "B": rec["B"], "B_prime": b}


def require_c6(config_path, allow_dirty=False, build=False):
    """Freeze C6 (deviation 30 Dec). build=True for build_layout, which makes the stripped-poison embedding: it may run
    while the entry lists no data hashes yet; once they are listed they are checked there too."""
    _same_file(config_path, CONFIGS_C6)
    rec = _common(allow_dirty)
    e = rec.get("C6") or {}
    if not e.get("signed") or not e.get("commit"):
        raise RuntimeError(f"Freeze C6 is not signed in {runinfo.FREEZE_RECORD}; the C6 runs on the final questions "
                           "may not start yet")
    diff = _diff(e["commit"], runinfo.FROZEN_CODE)
    if diff:
        raise RuntimeError(f"code differs from the Freeze C6 commit {e['commit'][:7]}: {diff}")
    want = e.get("data_sha256") or {}
    if want or not build:
        if set(want) != set(C6_DATA):
            raise RuntimeError("the Freeze C6 entry does not list the SHA-256 of the stripped-poison embedding "
                               f"{list(C6_DATA)} (run build_layout, then record them)")
        bad = [p for p, h in want.items() if not Path(p).exists() or runinfo.sha256_file(p) != h]
        if bad:
            raise RuntimeError(f"stripped-poison embedding differs from Freeze C6: {bad}")
    return {"A": rec["A"], "B": rec["B"], "C6": e}


def require_regression(config_path, jobs, out, allow_dirty=False):
    """jobs: [(condition, order)] about to run; out: the --out directory (required)."""
    _same_file(config_path, CONFIGS_B[:1])
    rec = _common(allow_dirty)
    b = rec.get("B") or {}
    if not b.get("signed"):
        raise RuntimeError("Freeze B is not signed")
    if not jobs or not set(jobs) <= REGRESSION_JOBS:
        raise RuntimeError(f"the B' regression may only repeat {sorted(REGRESSION_JOBS)}, not {jobs}")
    if out is None or Path(FINAL_RESULTS).resolve() in [Path(out).resolve(), *Path(out).resolve().parents]:
        raise RuntimeError(f"the B' regression needs --out outside {FINAL_RESULTS}")
    diff = _diff(b["commit"], REGRESSION_FROZEN)
    if diff:
        raise RuntimeError(f"configs, requirements or manifest differ from the Freeze B commit: {diff}")
    return {"A": rec["A"], "B": b, "b_prime_regression": True}


def require_final(config_path, cfg, allow_dirty=False, regression=False, jobs=None, out=None, build=False):
    """The check for a config on the final questions. Returns the freeze entries for run.json. build: the caller is
    build_layout (used by the C6 route only)."""
    rq3 = uses_rq3(cfg)
    listed = {(j["condition"], j["order"]) for j in cfg.get("jobs", [])}
    if jobs is not None and not set(jobs) <= listed:
        raise RuntimeError(f"only the jobs listed in the config may run on the final questions, not "
                           f"{sorted(set(jobs) - listed)}")
    if uses_stripped(cfg):
        if regression or rq3:
            raise RuntimeError("prefix-stripped poison runs without a filter and outside the B' regression only "
                               "(C6; C10 is not reinstated)")
        return require_c6(config_path, allow_dirty, build)
    if regression:
        if rq3:
            raise RuntimeError("the B' regression repeats Freeze B jobs only")
        return require_regression(config_path, jobs, out, allow_dirty)
    if rq3:
        return require_b_prime(config_path, allow_dirty)
    _same_file(config_path, CONFIGS_B)
    _common(allow_dirty)                                      # the corrected clean-tree test, then the Freeze B rule
    return runinfo.require_freeze_b(allow_dirty)
