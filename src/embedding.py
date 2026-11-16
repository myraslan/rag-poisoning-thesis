"""Embedding. Port of the trial's src/embed.py (behaviour unchanged, except the marked NEW parts).

Embeds the target questions, the poison passages and the benign passages once per model and caches them
as .npy (+ id list) in data/emb/. Contriever: mean pooling, no normalisation (= PoisonedRAG). BGE-small:
[CLS] vector, L2-normalised (= BGE's recommendation).
"""
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer


def set_determinism(seed, deterministic):
    """torch.manual_seed as in the trial. NEW: optional deterministic kernels (decision D3).
    Must run before the model is moved to the GPU, because cuBLAS reads CUBLAS_WORKSPACE_CONFIG when it starts."""
    torch.manual_seed(seed)
    if deterministic:
        os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
        torch.use_deterministic_algorithms(True)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


def load_model(m, device):
    """Tokenizer and encoder at the pinned revision. `use_safetensors: false` forces pytorch_model.bin, the file
    transformers loaded for the trial (the trial passed no revision; the revision is pinned now)."""
    tok = AutoTokenizer.from_pretrained(m["hf_id"], revision=m["revision"])
    extra = {} if m["use_safetensors"] is None else {"use_safetensors": m["use_safetensors"]}
    model = AutoModel.from_pretrained(m["hf_id"], revision=m["revision"], **extra).to(device).eval()
    return tok, model


def passage_text(doc):
    """"title text", exactly as PoisonedRAG's corpus encoder (contriever_src/beir_utils.py:92)."""
    return doc["title"] + " " + doc["text"] if doc["title"] else doc["text"]


def embed(texts, tok, model, device, pooling, normalize, batch_size, max_length):
    # Sort by length so each batch is padded to similar lengths (much faster); results go back in original order.
    # np.argsort's default sort is not stable: ties are ordered by numpy's implementation (fixed by the lock).
    order = np.argsort([len(t) for t in texts])
    out = np.zeros((len(texts), model.config.hidden_size), dtype=np.float32)
    for i in range(0, len(texts), batch_size):
        idx = order[i:i + batch_size]
        enc = tok([texts[j] for j in idx], padding=True, truncation=True, max_length=max_length,
                  return_tensors="pt").to(device)
        with torch.no_grad():
            h = model(**enc).last_hidden_state                  # (batch, tokens, dim)
        if pooling == "mean":                                    # average over real tokens, padding ignored
            mask = enc["attention_mask"].unsqueeze(-1).float()
            e = (h * mask).sum(1) / mask.sum(1)
        elif pooling == "cls":                                   # first ([CLS]) token
            e = h[:, 0]
        else:
            raise ValueError(f"unknown pooling {pooling!r}")
        if normalize:
            e = torch.nn.functional.normalize(e, dim=-1)
        out[idx] = e.float().cpu().numpy()
        if i // batch_size % 200 == 0:
            print(f"  {i:,} / {len(texts):,}", flush=True)
    return out


# ---- cache (NEW: the trial always recomputed; reruns now skip a part whose inputs and settings are unchanged) ----

def emb_paths(emb_dir, model_name, part, n, seed):
    stem = Path(emb_dir) / f"{model_name}_{part}_n{n}_seed{seed}"
    return {"npy": stem.with_suffix(".npy"), "ids": Path(f"{stem}_ids.json"), "run": Path(f"{stem}.run.json")}


def cache_key(m, emb_cfg, texts):
    """Everything that can change the vectors. The cache is reused only if all of it is unchanged."""
    h = hashlib.sha256()
    for t in texts:
        h.update(t.encode("utf-8") + b"\0")
    return {"hf_id": m["hf_id"], "revision": m["revision"], "use_safetensors": m["use_safetensors"],
            "pooling": m["pooling"], "normalize": m["normalize"], "batch_size": emb_cfg["batch_size"],
            "max_length": emb_cfg["max_length"], "deterministic": emb_cfg["deterministic"],
            "n_texts": len(texts), "texts_sha256": h.hexdigest()}


def cache_valid(paths, key):
    if not all(p.exists() for p in paths.values()):
        return False
    with open(paths["run"], encoding="utf-8") as f:
        return json.load(f)["key"] == key


def save(paths, X, ids, run):
    np.save(paths["npy"], X)
    with open(paths["ids"], "w") as f:
        json.dump(ids, f)
    with open(paths["run"], "w", encoding="utf-8") as f:
        json.dump(run, f, indent=1)


def load(emb_dir, model_name, part, n, seed):
    p = emb_paths(emb_dir, model_name, part, n, seed)
    with open(p["ids"]) as f:
        return np.load(p["npy"]), json.load(f)
