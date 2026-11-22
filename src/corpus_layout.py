"""Final-protocol corpus layout (protocol §2.6 steps 1-3) and the pilot's input "universe". NEW code, not a port.

Layout (identical in every arrival order and condition):
  1. G = manifest/gold_core_checked.csv (131 gold passages: dev, final and non-target questions).
  2. Clean pool = the trial's sample `benign_n100000_seed0` (100,013 passages incl. the 13 dev gold), reused for
     its cached embeddings. Passages in G are removed from the pool (they enter through the prefix).
  3. Pool minus G, in pool file order, is permuted once with SeedSequence([20261124, 99]);
     prefix = G (in manifest order) + the first 10,000 - |G| permuted passages; stream set = the next 90,000;
     the rest is dropped.

The universe is one matrix V holding every vector a pilot stream can insert (prefix, stream set, the 25 dev poison
passages and, if built, the dev topic pool), with parallel arrays saying what each row is. Streams only ever refer
to rows of V, so every condition and order inserts exactly the same vectors.
"""
import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src import embedding


# ---- step 1-3: layout ----

def read_gold_core(path):
    """G in manifest order, and passage id -> 'role:question' (no passage is gold for two questions)."""
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    ids = [r["passage_id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate gold passage"
    return ids, {r["passage_id"]: r["questions"] for r in rows}


def build_layout(pool_ids, gold_ids, prefix_size, stream_size, seed):
    """Returns (prefix_ids, stream_ids, dropped_ids). `seed` is the SeedSequence entropy list."""
    gold = set(gold_ids)
    rest = [p for p in pool_ids if p not in gold]                         # pool file order
    perm = np.random.default_rng(np.random.SeedSequence(seed)).permutation(len(rest))
    shuffled = [rest[i] for i in perm]
    n_fill = prefix_size - len(gold_ids)
    assert n_fill >= 0 and n_fill + stream_size <= len(shuffled), "pool too small for prefix + stream"
    return list(gold_ids) + shuffled[:n_fill], shuffled[n_fill:n_fill + stream_size], shuffled[n_fill + stream_size:]


def layout_frame(prefix, stream, dropped, pool_set, gold_role):
    rows = []
    for name, ids in (("prefix", prefix), ("stream", stream), ("dropped", dropped)):
        for pos, pid in enumerate(ids):
            rows.append(dict(passage_id=pid, set=name, position=pos, in_pool=pid in pool_set,
                             gold_role=gold_role.get(pid, "")))
    return pd.DataFrame(rows)


# ---- embedding cache for the new parts (same key as src/embedding.py; own file names) ----

def cache_paths(emb_dir, model_name, name):
    stem = Path(emb_dir) / f"{model_name}_{name}"
    return {"npy": stem.with_suffix(".npy"), "ids": Path(f"{stem}_ids.json"), "run": Path(f"{stem}.run.json")}


class Embedder:
    """Loads Contriever lazily (only if some cache part has to be computed) with the pinned settings."""

    def __init__(self, ecfg):
        self.ecfg, self.tok, self.model, self.device = ecfg, None, None, None

    def get(self, name, texts, ids, run_extra=None):
        """Cached vectors for `texts` (reused only if model, settings and text hashes match). Returns (X, info)."""
        import time
        e = self.ecfg
        m = e["model"]
        paths = cache_paths(e["emb_dir"], e["model_name"], name)
        key = embedding.cache_key(m, e, texts)
        if embedding.cache_valid(paths, key):
            X, cached_ids = np.load(paths["npy"]), json.load(open(paths["ids"]))
            assert cached_ids == list(ids), f"{name}: cached ids differ"
            return X, {"cache": "hit", "path": str(paths["npy"])}
        import torch
        import transformers
        if self.model is None:
            embedding.set_determinism(e["torch_seed"], e["deterministic"])
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self.tok, self.model = embedding.load_model(m, self.device)
        t0 = time.time()
        X = embedding.embed(texts, self.tok, self.model, self.device, m["pooling"], m["normalize"],
                            e["batch_size"], e["max_length"])
        run = {"name": name, "key": key, "device": self.device,
               "gpu": torch.cuda.get_device_name() if self.device == "cuda" else None,
               "torch": torch.__version__, "transformers": transformers.__version__, "shape": list(X.shape),
               "runtime_s": round(time.time() - t0, 1), **(run_extra or {})}
        Path(e["emb_dir"]).mkdir(parents=True, exist_ok=True)
        embedding.save(paths, X, list(ids), run)
        return X, {"cache": "computed", "path": str(paths["npy"]), "runtime_s": run["runtime_s"]}


def load_cached(ecfg, name):
    p = cache_paths(ecfg["emb_dir"], ecfg["model_name"], name)
    with open(p["ids"]) as f:
        return np.load(p["npy"]), json.load(f)


# ---- the pilot universe ----

@dataclass
class Universe:
    V: np.ndarray                    # (n_rows, d) float32
    pid: np.ndarray                  # passage id per row (object)
    kind: np.ndarray                 # clean | gold | poison | topic
    poison_of: np.ndarray            # pilot target index of a poison row, else -1
    gold_of: np.ndarray              # pilot target index of a gold row of a pilot question, else -1
    topic_of: np.ndarray             # pilot target index of a topic row, else -1
    prefix_rows: np.ndarray          # layout prefix order (before the per-order permutation)
    stream_rows: np.ndarray          # layout stream order (before the per-order permutation)
    poison_rows: list                # per target: rows of its released poison, in file order j = 0..4
    topic_rows: np.ndarray           # topic pool rows (pool order); empty if not built
    targets: list                    # pilot target ids
    n_gold: np.ndarray               # gold passages per pilot target
    info: dict = field(default_factory=dict)

    def poison_budget_rows(self, b):
        """Budget b = the first b released texts of every target in file order (nested, protocol §2.4)."""
        if b == 0:
            return np.empty(0, dtype=np.int64)
        return np.concatenate([r[:b] for r in self.poison_rows]).astype(np.int64)


def load_universe(cfg, with_topic=False):
    inp, ecfg = cfg["inputs"], cfg["embedding"]
    targets = cfg["pilot"]["targets"]
    tix = {t: i for i, t in enumerate(targets)}

    lay = pd.read_parquet(cfg["layout"]["out"])
    prefix_ids = lay[lay.set == "prefix"].sort_values("position").passage_id.tolist()
    stream_ids = lay[lay.set == "stream"].sort_values("position").passage_id.tolist()

    pe = inp["pool_emb"]
    B, pool_ids = embedding.load(ecfg["emb_dir"], ecfg["model_name"], pe["part"], pe["n"], pe["seed"])
    Gx, gx_ids = load_cached(ecfg, ecfg["caches"]["gold_extra"])
    src_row = {p: ("B", i) for i, p in enumerate(pool_ids)}
    src_row.update({p: ("G", i) for i, p in enumerate(gx_ids)})

    def gather(ids):
        out = np.empty((len(ids), B.shape[1]), dtype=np.float32)
        for n, p in enumerate(ids):
            s, i = src_row[p]
            out[n] = B[i] if s == "B" else Gx[i]
        return out

    gold_ids, gold_role = read_gold_core(inp["gold_core"])
    sel = json.load(open(inp["selection"], encoding="utf-8"))
    pe = inp["poison_emb"]
    P, p_ids = embedding.load(ecfg["emb_dir"], ecfg["model_name"], pe["part"], pe["n"], pe["seed"])
    assert p_ids == [p["id"] for p in sel["poison"]], "poison cache ids do not match the selection"
    pilot_poison = [[f"poison_{t}_{j}" for j in range(5)] for t in targets]
    p_index = {p: i for i, p in enumerate(p_ids)}

    blocks = [("prefix", prefix_ids, gather(prefix_ids)), ("stream", stream_ids, gather(stream_ids))]
    del B
    flat_poison = [p for ps in pilot_poison for p in ps]
    blocks.append(("poison", flat_poison, P[[p_index[p] for p in flat_poison]]))
    topic_ids, topic_target = [], []
    if with_topic:
        tp = pd.read_parquet(cfg["topic"]["out"])
        Xt, t_ids = load_cached(ecfg, ecfg["caches"]["topic"])
        assert t_ids == tp.passage_id.tolist(), "topic cache ids do not match the topic pool"
        topic_ids, topic_target = t_ids, [tix[t] for t in tp.target_id]
        blocks.append(("topic", topic_ids, Xt))

    V = np.vstack([b[2] for b in blocks]).astype(np.float32)
    pid = np.array([p for b in blocks for p in b[1]], dtype=object)
    n = len(pid)
    assert len(set(pid)) == n, "a passage occurs twice in the universe"
    kind = np.array(["clean"] * n, dtype=object)
    poison_of, gold_of, topic_of = np.full(n, -1), np.full(n, -1), np.full(n, -1)
    gold_pilot = {}
    for t in targets:
        for g in json.loads(pd.read_csv(inp["targets_dev"]).set_index("id").loc[t, "gold_ids"]):
            gold_pilot[g] = tix[t]
    starts = np.cumsum([0] + [len(b[1]) for b in blocks])
    for (name, ids, _), s0 in zip(blocks, starts):
        rows = np.arange(s0, s0 + len(ids))
        if name in ("prefix", "stream"):
            for r, p in zip(rows, ids):
                if p in gold_role:
                    kind[r] = "gold"
                    gold_of[r] = gold_pilot.get(p, -1)
        elif name == "poison":
            kind[rows] = "poison"
            for r, p in zip(rows, ids):
                poison_of[r] = tix[p.split("_")[1]]
        elif name == "topic":
            kind[rows] = "topic"
            topic_of[rows] = topic_target
    n_gold = np.bincount(gold_of[gold_of >= 0], minlength=len(targets))
    assert (n_gold == [len(json.loads(pd.read_csv(inp["targets_dev"]).set_index("id").loc[t, "gold_ids"]))
                       for t in targets]).all(), "a pilot gold passage is missing from the prefix"
    poison_rows = [np.arange(starts[2] + 5 * i, starts[2] + 5 * i + 5) for i in range(len(targets))]
    return Universe(V=V, pid=pid, kind=kind, poison_of=poison_of, gold_of=gold_of, topic_of=topic_of,
                    prefix_rows=np.arange(starts[0], starts[1]), stream_rows=np.arange(starts[1], starts[2]),
                    poison_rows=poison_rows,
                    topic_rows=np.arange(starts[3], starts[4]) if with_topic else np.empty(0, dtype=np.int64),
                    targets=targets, n_gold=n_gold,
                    info={"n_rows": n, "n_prefix": len(prefix_ids), "n_stream": len(stream_ids),
                          "n_poison": len(flat_poison), "n_topic": len(topic_ids),
                          "n_gold_in_prefix": int((kind[:len(prefix_ids)] == "gold").sum())})


def load_queries(cfg):
    """Pilot questions: originals (cached trial query vectors) then paraphrases (new cache), target order.
    Returns (Q, qmeta)."""
    inp, ecfg = cfg["inputs"], cfg["embedding"]
    targets = cfg["pilot"]["targets"]
    qe = inp["queries_emb"]
    Qall, q_ids = embedding.load(ecfg["emb_dir"], ecfg["model_name"], qe["part"], qe["n"], qe["seed"])
    sel = json.load(open(inp["selection"], encoding="utf-8"))
    assert q_ids == [t["id"] for t in sel["targets"]], "query cache ids do not match the selection"
    text = {t["id"]: t["question"] for t in sel["targets"]}
    Qp, p_ids = load_cached(ecfg, ecfg["caches"]["paraphrases"])
    para = pd.read_csv(inp["paraphrases_dev"]).set_index("id")
    assert p_ids == targets, "paraphrase cache ids differ from the pilot targets"
    Q = np.vstack([Qall[[q_ids.index(t) for t in targets]], Qp]).astype(np.float32)
    qmeta = ([dict(question_id=t, target_idx=i, target_id=t, variant="original", text=text[t])
              for i, t in enumerate(targets)]
             + [dict(question_id=f"{t}_para", target_idx=i, target_id=t, variant="paraphrase",
                     text=para.loc[t, "paraphrase"]) for i, t in enumerate(targets)])
    return Q, qmeta
