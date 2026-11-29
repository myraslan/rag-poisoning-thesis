"""run.json bookkeeping for the final-protocol pipeline (protocol §9). NEW code.

Every stage records: date, git commit, dirty flag, config (path + values), seeds, SHA-256 of every input file,
faiss / numpy / pyarrow versions and runtimes.
"""
import datetime
import hashlib
import json
import platform
import subprocess
from pathlib import Path


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def git_state():
    """Commit and dirty flag of the working tree (untracked files count as dirty only if not ignored)."""
    status = _git("status", "--porcelain")
    return {"commit": _git("rev-parse", "HEAD"), "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
            "dirty": bool(status), "dirty_files": status.splitlines()}


def versions():
    import faiss
    import numpy
    import pandas
    import pyarrow
    import sklearn
    import torch
    import transformers
    return {"python": platform.python_version(), "faiss": faiss.__version__, "numpy": numpy.__version__,
            "pandas": pandas.__version__, "pyarrow": pyarrow.__version__, "torch": torch.__version__,
            "transformers": transformers.__version__, "sklearn": sklearn.__version__}


def config_hash(cfg):
    """SHA-256 of the merged config (canonical JSON), the identity used by the resumable skip."""
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, default=str).encode("utf-8")).hexdigest()


CODE_DIRS = ("src/", "scripts/", "configs/")


def require_clean(allow_dirty=False):
    """Refuse to start a stage while code or configs have uncommitted changes (review gate 2, MINOR 5).
    Returns the offending `git status --porcelain` lines (empty if clean or allowed)."""
    dirty = [line for line in git_state()["dirty_files"] if line[3:].startswith(CODE_DIRS)]
    if dirty and not allow_dirty:
        raise RuntimeError("uncommitted changes under src/, scripts/ or configs/ (commit first, or pass "
                           f"--allow-dirty for a development run): {dirty}")
    return dirty


FREEZE_RECORD = "docs/freeze_record.json"
FROZEN_CODE = ("src", "scripts", "configs", "requirements.txt", "requirements-lock.txt")


def require_freeze_b(allow_dirty=False):
    """Guard of every stage that embeds or searches the FINAL questions (protocol §0, §9; Freeze B review, 29 Nov,
    MINOR 3). Refuses unless: --allow-dirty is not given; `docs/freeze_record.json` marks Freeze B as signed; the
    code, configs and requirements at HEAD equal those of the frozen commit; nothing under src/, scripts/, configs/,
    manifest/ or the freeze record is uncommitted; the Freeze A manifest files have their recorded SHA-256.
    Returns the record's Freeze A and B entries (written into run.json)."""
    if allow_dirty:
        raise RuntimeError("--allow-dirty is not allowed for runs on the final questions")
    rec = json.load(open(FREEZE_RECORD, encoding="utf-8"))
    b = rec.get("B") or {}
    if not b.get("signed") or not b.get("commit"):
        raise RuntimeError(f"Freeze B is not signed in {FREEZE_RECORD}; final questions may not be used yet")
    dirty = [line for line in git_state()["dirty_files"]
             if line[3:].startswith(CODE_DIRS + ("manifest/", FREEZE_RECORD))]
    if dirty:
        raise RuntimeError(f"uncommitted changes in frozen files: {dirty}")
    diff = subprocess.run(["git", "diff", "--name-only", b["commit"], "HEAD", "--", *FROZEN_CODE],
                          capture_output=True, text=True, check=True).stdout.split()
    if diff:
        raise RuntimeError(f"code differs from the Freeze B commit {b['commit'][:7]}: {diff}")
    for path, h in rec["A"]["manifest_sha256"].items():
        if sha256_file(path) != h:
            raise RuntimeError(f"{path} differs from its Freeze A SHA-256")
    return {"A": rec["A"], "B": b}


def start(cfg_path, cfg, stage, inputs, seeds=None, extra=None, cfg_files=None):
    """A run record to be filled in and written with `write`. `inputs`: list of file paths to hash.
    `cfg_files`: every config file read (a config with `base:`), each hashed."""
    rec = {"stage": stage, "date": datetime.datetime.now().isoformat(timespec="seconds"), **git_state(),
           "config_path": str(cfg_path), "config_sha256": sha256_file(cfg_path),
           "config_files_sha256": {str(p): sha256_file(p) for p in (cfg_files or [cfg_path])},
           "config_merged_sha256": config_hash(cfg), "config": cfg,
           "seeds": seeds or {}, "versions": versions(),
           "input_sha256": {str(p): sha256_file(p) for p in inputs}, "runtimes_s": {}}
    if extra:
        rec.update(extra)
    return rec


def write(path, rec):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1, default=str)
