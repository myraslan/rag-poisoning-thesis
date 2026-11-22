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
    return {"python": platform.python_version(), "faiss": faiss.__version__, "numpy": numpy.__version__,
            "pandas": pandas.__version__, "pyarrow": pyarrow.__version__}


def start(cfg_path, cfg, stage, inputs, seeds=None, extra=None):
    """A run record to be filled in and written with `write`. `inputs`: list of file paths to hash."""
    rec = {"stage": stage, "date": datetime.datetime.now().isoformat(timespec="seconds"), **git_state(),
           "config_path": str(cfg_path), "config_sha256": sha256_file(cfg_path), "config": cfg,
           "seeds": seeds or {}, "versions": versions(),
           "input_sha256": {str(p): sha256_file(p) for p in inputs}, "runtimes_s": {}}
    if extra:
        rec.update(extra)
    return rec


def write(path, rec):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1, default=str)
