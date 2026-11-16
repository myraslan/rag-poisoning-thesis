"""Download the raw input files at pinned revisions and verify their SHA-256.

NEW code, not a port: the trial downloaded with `git clone --depth 1` and `curl .../resolve/main/...` in run_all.sh,
without pinned revisions or hash checks.
"""
import hashlib
import time
import urllib.request
from pathlib import Path

URL_TEMPLATES = {
    "hf_dataset": "https://huggingface.co/datasets/{repo}/resolve/{revision}/{path}",
    "github": "https://raw.githubusercontent.com/{repo}/{revision}/{path}",
}
CHUNK = 1 << 20              # read/write 1 MiB at a time
REPORT_EVERY = 64 << 20      # print progress every 64 MiB
ATTEMPTS = 5                 # a dropped connection resumes from the partial file


def source_url(src):
    return URL_TEMPLATES[src["kind"]].format(**src)


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def _download(url, part):
    """Append to `part` from where it stops (HTTP Range), so an interrupted download resumes."""
    start = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={start}-"} if start else {}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        if start and r.status != 206:          # server ignored the Range header: start over
            start = 0
        with open(part, "ab" if start else "wb") as f:
            done, next_report = start, start + REPORT_EVERY
            for block in iter(lambda: r.read(CHUNK), b""):
                f.write(block)
                done += len(block)
                if done >= next_report:
                    print(f"    {done / 2**20:,.0f} MiB", flush=True)
                    next_report += REPORT_EVERY


def fetch(src, root="."):
    """Make sure src["dest"] exists with the expected SHA-256. Never overwrites a file with a different hash."""
    dest = Path(root) / src["dest"]
    if dest.exists():
        h = sha256_of(dest)
        if h != src["sha256"]:
            raise RuntimeError(f"{dest} exists but its SHA-256 is {h}, expected {src['sha256']}. Not overwriting.")
        return "already present, SHA-256 ok"

    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    url = source_url(src)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            _download(url, part)
            break
        except OSError as e:                   # URLError, connection reset, timeout
            print(f"    attempt {attempt} failed: {e}", flush=True)
            if attempt == ATTEMPTS:
                raise
            time.sleep(10)

    h = sha256_of(part)
    if h != src["sha256"]:
        bad = part.with_name(dest.name + ".sha256-mismatch")
        part.replace(bad)
        raise RuntimeError(f"{url}: SHA-256 is {h}, expected {src['sha256']}. Kept as {bad} for inspection.")
    part.replace(dest)
    return "downloaded, SHA-256 ok"
