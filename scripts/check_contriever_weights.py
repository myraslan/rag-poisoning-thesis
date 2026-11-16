"""Check that Contriever's pytorch_model.bin (the file the trial loaded, main = 2bd46a2) and the safetensors
conversion (refs/pr/2 = 4bce1e1) hold identical tensors. NEW code (verification, not a port).

Usage (from the repo root):  python -m scripts.check_contriever_weights configs/trial_n100000.yaml
"""
import argparse

from src.checks import compare_checkpoint_files
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
args = ap.parse_args()
m = load_config(args.config)["embedding"]["models"]["contriever"]

r = compare_checkpoint_files(m["hf_id"], m["revision"], m["safetensors_pr_revision"])
print(f".bin:         {r['bin_file']}")
print(f"safetensors:  {r['safetensors_file']}")
print(f"tensors in both: {r['n_shared']} ({r['n_params']:,} values); only in .bin: {r['only_in_bin']}; "
      f"only in safetensors: {r['only_in_safetensors']}")
print(f"tensors that differ (dtype, shape or any value): {r['unequal'] or 'none'}")
print("IDENTICAL" if not (r["unequal"] or r["only_in_bin"] or r["only_in_safetensors"]) else "NOT IDENTICAL")
