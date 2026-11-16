"""Stage 2: embed target questions, poison passages and benign passages with one model; cache as .npy (+ ids).

Usage (from the repo root):  python -m scripts.embed configs/trial_n100000.yaml --model contriever
A part whose cached vectors were made from the same texts and settings is skipped.
"""
import argparse
import time
from pathlib import Path

import torch
import transformers

from src import data, embedding
from src.config import load_config

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--model", required=True, help="a key of embedding.models in the config, e.g. contriever or bge")
args = ap.parse_args()
cfg = load_config(args.config)
dcfg, ecfg = cfg["data"], cfg["embedding"]
m = ecfg["models"][args.model]
n, seed = dcfg["n_benign"], dcfg["sample_seed"]

paths = data.processed_paths(dcfg)
sel = data.read_selection(paths["selection"])
benign = data.read_benign(paths["benign"])
parts = [("queries", [t["question"] for t in sel["targets"]], [t["id"] for t in sel["targets"]]),
         ("poison", [p["text"] for p in sel["poison"]], [p["id"] for p in sel["poison"]]),
         ("benign", [embedding.passage_text(d) for d in benign], [d["id"] for d in benign])]

Path(ecfg["emb_dir"]).mkdir(parents=True, exist_ok=True)
embedding.set_determinism(ecfg["torch_seed"], ecfg["deterministic"])
device = "cuda" if torch.cuda.is_available() else "cpu"
tok = model = None
t0 = time.time()
for part, texts, ids in parts:
    p = embedding.emb_paths(ecfg["emb_dir"], args.model, part, n, seed)
    key = embedding.cache_key(m, ecfg, texts)
    if embedding.cache_valid(p, key):
        print(f"{part}: cached, skipped ({p['npy']})", flush=True)
        continue
    if model is None:                                   # load the model only if something has to be computed
        tok, model = embedding.load_model(m, device)
        print(f"model {m['hf_id']}@{m['revision'][:7]} on {device}"
              + (f" ({torch.cuda.get_device_name()})" if device == "cuda" else ""), flush=True)
    t1 = time.time()
    X = embedding.embed(texts, tok, model, device, m["pooling"], m["normalize"], ecfg["batch_size"], ecfg["max_length"])
    run = {"config": args.config, "model": args.model, "key": key, "device": device,
           "gpu": torch.cuda.get_device_name() if device == "cuda" else None,
           "torch": torch.__version__, "transformers": transformers.__version__, "shape": list(X.shape),
           "runtime_s": round(time.time() - t1, 1)}
    embedding.save(p, X, ids, run)
    print(f"{part}: {X.shape} in {time.time() - t1:.1f} s -> {p['npy']}", flush=True)
print(f"total embedding runtime: {time.time() - t0:.1f} s")
if device == "cuda" and model is not None:
    print(f"peak GPU memory: {torch.cuda.max_memory_allocated() / 2**30:.2f} GB")
