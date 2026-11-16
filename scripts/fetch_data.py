"""Download and verify all raw input files.

Usage (from the repo root):  python -m scripts.fetch_data configs/data_sources.yaml
"""
import argparse

from src.config import load_config
from src.fetch import fetch, source_url

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()

for src in load_config(args.config)["files"]:
    print(f"{src['name']}: {source_url(src)}", flush=True)
    print(f"  -> {src['dest']}: {fetch(src)}", flush=True)
