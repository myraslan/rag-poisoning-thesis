"""Final-protocol corpus layout (protocol §2.6 steps 1-3), question set and input "universe". NEW code, not a port.

Layout (identical in every arrival order and condition):
  1. G = manifest/gold_core_checked.csv (131 gold passages: dev, final and non-target questions).
  2. Clean pool = the trial's sample `benign_n100000_seed0` (100,013 passages incl. the 13 dev gold), reused for
     its cached embeddings. Passages in G are removed from the pool (they enter through the prefix).
  3. Pool minus G, in pool file order, is permuted once with SeedSequence([20261124, 99]);
     prefix = G (in manifest order) + the first 10,000 - |G| permuted passages; stream set = the next 90,000;
     the rest is dropped.

Question set (`question_table`, config `questions`; the pilot's legacy `pilot:` section is read as a dev set):
  role target     original wording of a target question; owns the poison of its poison group
  role paraphrase paraphrase of a target (same target_id, same poison group)
  role nontarget  a question without poison: hit / slots / margins are NA, recall is measured on its own gold
Sources: dev (the trial's dev questions; originals from the trial query cache), final (manifest files), standin
(a drawn list of random BEIR NQ test questions, for timing only; scripts/make_standin.py).

The universe is one matrix V holding every vector a stream can insert (prefix, stream set, the poison of every
poison group in every variant the config's conditions use, and, if built, the topic pool), with parallel arrays
saying what each row is. Streams only ever refer to rows of V, so every condition and order inserts exactly the
same vectors.

Embedding caches are checked at load time (review gate 2, MINOR 3): for every cache whose texts come from an
editable file (questions, paraphrases, poison, the pool sample) the cache key (model, settings, SHA-256 of the
texts) is recomputed from the CURRENT texts and must equal the key stored in the cache's .run.json. Caches of
corpus passages (gold not in the pool, topic pool) are checked by ids and settings; their texts are fixed by the
pinned corpus file (configs/data_sources.yaml).
"""
import csv
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src import embedding

POISON_PER_TARGET = 5
VARIANT_PREFIX = {"released": "poison", "stripped": "poisonstrip"}     # universe passage ids per poison variant


# ---- step 1-3: layout ----

def read_gold_core(path):
    """G in manifest order, and passage id -> 'role:question' (no passage is gold for two questions)."""
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    ids = [r["passage_id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate gold passage"
    return ids, {r["passage_id"]: r["questions"] for r in rows}


def gold_by_question(gold_role):
    """question id -> its gold passage ids (gold_core order), from 'role:question' entries."""
    out = {}
    for p, rq in gold_role.items():
        assert ";" not in rq and rq.count(":") == 1, f"{p}: expected one 'role:question', got {rq!r}"
        out.setdefault(rq.split(":")[1], []).append(p)
    return out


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


# ---- embedding caches (same key as src/embedding.py; own file names) ----

def cache_paths(emb_dir, model_name, name):
    stem = Path(emb_dir) / f"{model_name}_{name}"
    return {"npy": stem.with_suffix(".npy"), "ids": Path(f"{stem}_ids.json"), "run": Path(f"{stem}.run.json")}


def trial_paths(ecfg, part_cfg):
    return embedding.emb_paths(ecfg["emb_dir"], ecfg["model_name"], part_cfg["part"], part_cfg["n"], part_cfg["seed"])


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


def load_checked(ecfg, paths, name, ids, texts=None):
    """Vectors of a cache. `ids` must equal the cached ids. With `texts`, the key recomputed from them must equal the
    stored key (text SHA-256 + settings); without, only the settings and the count are compared (corpus passages).
    Returns (X, info)."""
    if not all(p.exists() for p in paths.values()):
        raise FileNotFoundError(f"{name}: cache missing ({paths['npy']}); run scripts.build_layout first")
    with open(paths["ids"]) as f:
        cached_ids = json.load(f)
    if cached_ids != list(ids):
        raise ValueError(f"{name}: cached ids differ from the expected ids")
    with open(paths["run"], encoding="utf-8") as f:
        stored = json.load(f)["key"]
    if texts is not None:
        key = embedding.cache_key(ecfg["model"], ecfg, texts)
        if stored != key:
            raise ValueError(f"{name}: cache key mismatch (texts or settings changed since embedding); "
                             f"re-run scripts.build_layout")
    else:
        key = embedding.cache_key(ecfg["model"], ecfg, [])
        bad = [k for k in key if k not in ("n_texts", "texts_sha256") and stored[k] != key[k]]
        if bad or stored["n_texts"] != len(cached_ids):
            raise ValueError(f"{name}: cache settings differ ({bad}) or count differs")
    X = np.load(paths["npy"])
    assert X.shape[0] == len(cached_ids)
    return X, {"name": name, "path": str(paths["npy"]), "texts_checked": texts is not None,
               "texts_sha256": stored["texts_sha256"]}


def load_cached(ecfg, name, ids, texts=None):
    return load_checked(ecfg, cache_paths(ecfg["emb_dir"], ecfg["model_name"], name), name, ids, texts)


# ---- question set ----

QUESTION_SPEC_KEYS = {
    "dev": {"source", "targets", "paraphrases", "nontargets"},
    "final": {"source", "targets", "paraphrases", "nontargets"},
    "standin": {"source", "file", "cache", "draw"},
}
FILE_SPEC_KEYS = {"file", "cache", "column"}


def question_spec(cfg):
    """The config's `questions` section, or the pilot's `pilot: {targets, variants}` read as a dev set."""
    if "questions" in cfg:
        spec = cfg["questions"]
        assert "pilot" not in cfg, "a config has either `questions` or the legacy `pilot` section, not both"
    else:
        p = cfg["pilot"]
        unknown = set(p) - {"targets", "variants"}
        if unknown:
            raise ValueError(f"unknown keys in `pilot`: {sorted(unknown)}")
        if not set(p["variants"]) <= {"original", "paraphrase"} or "original" not in p["variants"]:
            raise ValueError(f"pilot variants {p['variants']} not supported")
        spec = {"source": "dev", "targets": p["targets"], "nontargets": [],
                "paraphrases": ({"file": cfg["inputs"]["paraphrases_dev"], "column": "paraphrase",
                                 "cache": cfg["embedding"]["caches"]["paraphrases"]}
                                if "paraphrase" in p["variants"] else None)}
    src = spec.get("source")
    if src not in QUESTION_SPEC_KEYS:
        raise ValueError(f"unknown question source {src!r}")
    unknown = set(spec) - QUESTION_SPEC_KEYS[src]
    if unknown:
        raise ValueError(f"unknown keys in `questions` ({src}): {sorted(unknown)}")
    for part in ("targets", "paraphrases", "nontargets"):
        v = spec.get(part)
        if isinstance(v, dict) and set(v) - FILE_SPEC_KEYS:
            raise ValueError(f"unknown keys in questions.{part}: {sorted(set(v) - FILE_SPEC_KEYS)}")
    return spec


def uses_final_questions(cfg):
    return question_spec(cfg)["source"] == "final"


TRIAL_QUERIES = "__trial_queries__"       # cache marker: the trial's query cache (dev questions, original wording)


def question_table(cfg):
    """One row per question, in the order targets (original), paraphrases, non-targets.
    Columns: question_id, role, target_id (target questions: the target; non-targets: themselves), variant,
    text, poison_group (whose poison counts as the question's own; '' = none), cache, gold_ids (list), cache_id."""
    spec = question_spec(cfg)
    inp = cfg["inputs"]
    _, gold_role = read_gold_core(inp["gold_core"])
    gq = gold_by_question(gold_role)
    rows = []
    src = spec["source"]
    if src in ("dev", "final"):
        if src == "dev":
            sel = json.load(open(inp["selection"], encoding="utf-8"))
            text = {t["id"]: t["question"] for t in sel["targets"]}
            dev = pd.read_csv(inp["targets_dev"]).set_index("id")
            targets, nontargets = list(spec["targets"]), list(spec.get("nontargets") or [])
            for t in targets + nontargets:                   # gold_core and targets_dev must agree on dev gold
                assert set(gq.get(t, [])) == set(json.loads(dev.loc[t, "gold_ids"])), f"{t}: gold differs"
            t_rows = [(t, text[t], TRIAL_QUERIES) for t in targets]
            n_rows = [(t, text[t], TRIAL_QUERIES) for t in nontargets]
        else:
            tf = pd.read_csv(spec["targets"]["file"])
            t_rows = [(r.id, r.question, spec["targets"]["cache"]) for r in tf.itertuples()]
            targets = tf.id.tolist()
            for r in tf.itertuples():
                assert set(gq.get(r.id, [])) == set(json.loads(r.gold_ids)), f"{r.id}: gold differs"
            n_rows = []
            if spec.get("nontargets"):
                nf = pd.read_csv(spec["nontargets"]["file"])
                for r in nf.itertuples():
                    assert set(gq.get(r.id, [])) == set(json.loads(r.gold_ids)), f"{r.id}: gold differs"
                n_rows = [(r.id, r.question, spec["nontargets"]["cache"]) for r in nf.itertuples()]
        for t, tx, c in t_rows:
            rows.append(dict(question_id=t, role="target", target_id=t, variant="original", text=tx,
                             poison_group=t, cache=c, gold_ids=gq.get(t, [])))
        if spec.get("paraphrases"):
            ps = spec["paraphrases"]
            para = pd.read_csv(ps["file"])
            if para.id.tolist() != targets:
                raise ValueError(f"{ps['file']} must list exactly the targets, in target order")
            for r in para.itertuples():
                rows.append(dict(question_id=f"{r.id}_para", role="paraphrase", target_id=r.id,
                                 variant="paraphrase", text=getattr(r, ps["column"]), poison_group=r.id,
                                 cache=ps["cache"], gold_ids=gq.get(r.id, [])))
        for t, tx, c in n_rows:
            rows.append(dict(question_id=t, role="nontarget", target_id=t, variant="original", text=tx,
                             poison_group="", cache=c, gold_ids=gq.get(t, [])))
    else:                                                    # standin (timing only): no gold
        sf = pd.read_csv(spec["file"], keep_default_na=False)
        for r in sf.itertuples():
            rows.append(dict(question_id=r.question_id, role=r.role, target_id=r.target_id,
                             variant="paraphrase" if r.role == "paraphrase" else "original", text=r.text,
                             poison_group=r.poison_group, cache=spec["cache"], gold_ids=[]))
    qt = pd.DataFrame(rows)
    # id of a question inside its embedding cache: paraphrase caches are keyed by target id (pilot convention)
    qt["cache_id"] = np.where(qt.role == "paraphrase", qt.target_id, qt.question_id)
    assert qt.question_id.is_unique, "duplicate question id"
    assert set(qt.role) <= {"target", "paraphrase", "nontarget"}
    assert (qt[qt.role == "nontarget"].poison_group == "").all() and (qt[qt.role != "nontarget"].poison_group != "").all()
    return qt


def poison_groups(qt):
    """Poison groups of the target questions, in order of first appearance."""
    return list(dict.fromkeys(qt[qt.role == "target"].poison_group))


def load_queries(cfg, qt=None, with_info=False):
    """Question vectors in question-table order (cache keys checked against the current texts).
    Returns (Q, qmeta[, info]); qmeta[i] = dict(question_id, role, target_id, variant, text, poison_group,
    gold_ids)."""
    ecfg, inp = cfg["embedding"], cfg["inputs"]
    qt = question_table(cfg) if qt is None else qt
    Q, info = None, {}
    for cache, part in qt.groupby("cache", sort=False):
        if cache == TRIAL_QUERIES:
            sel = json.load(open(inp["selection"], encoding="utf-8"))
            X, ci = load_checked(ecfg, trial_paths(ecfg, inp["queries_emb"]), "trial_queries",
                                 [t["id"] for t in sel["targets"]], [t["question"] for t in sel["targets"]])
            pos = {t["id"]: i for i, t in enumerate(sel["targets"])}
            X = X[[pos[q] for q in part.question_id]]
        else:
            X, ci = load_cached(ecfg, cache, part.cache_id.tolist(), part.text.tolist())
        if Q is None:
            Q = np.empty((len(qt), X.shape[1]), dtype=np.float32)
        Q[part.index.values] = X
        info[cache] = ci
    qmeta = [dict(question_id=r.question_id, role=r.role, target_id=r.target_id, variant=r.variant, text=r.text,
                  poison_group=r.poison_group, gold_ids=list(r.gold_ids)) for r in qt.itertuples()]
    return (Q, qmeta, info) if with_info else (Q, qmeta)


# ---- poison texts ----

def poison_texts(cfg, groups, variant):
    """(ids, texts) of the 5 poison texts per group in file order j = 0..4: released = question + "." + adv_text
    (PoisonedRAG src/attack.py), stripped = adv_text alone (protocol §2.4). Every text's SHA-256 is checked
    against manifest/poison.csv."""
    pc = cfg["poison"]
    raw = json.load(open(pc["raw"], encoding="utf-8"))
    pm = {r["poison_id"]: r for r in csv.DictReader(open(cfg["inputs"]["poison_manifest"], encoding="utf-8"))}
    roles = {pm[f"poison_{g}_0"]["role"] for g in groups}
    # protocol §4.3: dev poison never together with non-dev poison. The final set legitimately mixes 'final' and
    # 'reserve' (6 reserves replaced rejected targets on 22 Nov; poison.csv keeps their selection role), so only a
    # dev / non-dev mix is refused (Freeze B review, 29 Nov, M1).
    if "dev" in roles and len(roles) > 1:
        raise ValueError(f"poison groups mix dev with non-dev manifest roles {sorted(roles)}")
    ids, texts = [], []
    for g in groups:
        rec = raw[g]
        for j in range(POISON_PER_TARGET):
            adv = rec["adv_texts"][j]
            if variant == "released":
                t, col = rec["question"] + pc["separator"] + adv, "released_sha256"
            elif variant == "stripped":
                t, col = adv, "adv_sha256"
            else:
                raise ValueError(f"unknown poison variant {variant!r}")
            assert hashlib.sha256(t.encode("utf-8")).hexdigest() == pm[f"poison_{g}_{j}"][col], (g, j, variant)
            ids.append(f"{VARIANT_PREFIX[variant]}_{g}_{j}")
            texts.append(t)
    return ids, texts


def load_poison(cfg, groups, variant):
    """Vectors of the poison of `groups` in `variant`, rows in (group, j) order. Returns (X, ids, info)."""
    ecfg, inp = cfg["embedding"], cfg["inputs"]
    ids, texts = poison_texts(cfg, groups, variant)
    cache = cfg["poison"][variant]["cache"]
    if cache == "trial":                                     # dev released poison: the trial's poison cache
        assert variant == "released"
        sel = json.load(open(inp["selection"], encoding="utf-8"))
        X, info = load_checked(ecfg, trial_paths(ecfg, inp["poison_emb"]), "trial_poison",
                               [p["id"] for p in sel["poison"]], [p["text"] for p in sel["poison"]])
        pos = {p["id"]: i for i, p in enumerate(sel["poison"])}
        stext = {p["id"]: p["text"] for p in sel["poison"]}
        assert all(stext[i] == t for i, t in zip(ids, texts)), "selection poison text differs from the raw file"
        return X[[pos[i] for i in ids]], ids, info
    X, info = load_cached(ecfg, cache, ids, texts)
    return X, ids, info


# ---- the universe ----

@dataclass
class Universe:
    V: np.ndarray                    # (n_rows, d) float32
    pid: np.ndarray                  # passage id per row (object)
    kind: np.ndarray                 # clean | gold | poison | topic | padding
    poison_group: np.ndarray         # poison row: the group (target id) it belongs to, else ''
    poison_variant: np.ndarray       # poison row: released | stripped, else ''
    poison_j: np.ndarray             # poison row: index j = 0..4 in file order, else -1
    gold_owner: np.ndarray           # gold row: the question it is gold for (gold_core_checked), else ''
    topic_group: np.ndarray          # topic row: the target it was drawn for, else ''
    prefix_rows: np.ndarray          # layout prefix order (before the per-order permutation)
    stream_rows: np.ndarray          # layout stream order (before the per-order permutation)
    poison_rows: dict                # (group, variant) -> rows j = 0..4
    groups: list                     # poison groups, in question-table order
    variants: list                   # poison variants held in V
    topic_rows: np.ndarray           # topic pool rows (pool order); empty if not built
    padding_rows: np.ndarray         # padding reserve rows (set order); empty if no condition is padded
    n_words: np.ndarray              # word count of the embedded text (length filter, admission log); -1 = not read
    info: dict = field(default_factory=dict)

    def __post_init__(self):
        self.is_poison = self.kind == "poison"          # bool array, computed once (read in every search)

    def poison_budget_rows(self, b, variant):
        """Budget b = the first b texts of every group in file order (nested, protocol §2.4), group order."""
        if b == 0:
            return np.empty(0, dtype=np.int64)
        return np.concatenate([self.poison_rows[(g, variant)][:b] for g in self.groups]).astype(np.int64)


def condition_variants(cfg):
    """Poison variants used by any condition of the config (the universe holds all of them, so the universe and its
    row numbers are the same for every job of a config)."""
    from src.stream_final import validate_condition
    vs = {validate_condition(c, cond)["poison"] for c, cond in cfg["conditions"].items()} - {"none"}
    return [v for v in ("released", "stripped") if v in vs]


def load_universe(cfg, with_topic=False, qt=None, with_padding=False):
    inp, ecfg = cfg["inputs"], cfg["embedding"]
    qt = question_table(cfg) if qt is None else qt
    groups = poison_groups(qt)
    variants = condition_variants(cfg)

    lay = pd.read_parquet(cfg["layout"]["out"])
    prefix_ids = lay[lay.set == "prefix"].sort_values("position").passage_id.tolist()
    stream_ids = lay[lay.set == "stream"].sort_values("position").passage_id.tolist()

    pool = [json.loads(line) for line in open(inp["pool_jsonl"], encoding="utf-8")]
    B, b_info = load_checked(ecfg, trial_paths(ecfg, inp["pool_emb"]), "trial_pool", [d["id"] for d in pool],
                             [embedding.passage_text(d) for d in pool])
    pool_ids = [d["id"] for d in pool]
    words = {d["id"]: len(embedding.passage_text(d).split()) for d in pool}
    del pool
    gold_ids, gold_role = read_gold_core(inp["gold_core"])
    pool_set = set(pool_ids)
    g_extra = [g for g in gold_ids if g not in pool_set]
    Gx, g_info = load_cached(ecfg, ecfg["caches"]["gold_extra"], g_extra)
    src_row = {p: ("B", i) for i, p in enumerate(pool_ids)}
    src_row.update({p: ("G", i) for i, p in enumerate(g_extra)})

    def gather(ids):
        out = np.empty((len(ids), B.shape[1]), dtype=np.float32)
        for n, p in enumerate(ids):
            s, i = src_row[p]
            out[n] = B[i] if s == "B" else Gx[i]
        return out

    blocks = [("prefix", prefix_ids, gather(prefix_ids)), ("stream", stream_ids, gather(stream_ids))]
    del B
    load_info = {"pool": b_info, "gold_extra": g_info}
    for v in variants:
        Xp, ids, load_info[f"poison_{v}"] = load_poison(cfg, groups, v)
        words.update((i, len(t.split())) for i, t in zip(*poison_texts(cfg, groups, v)))
        blocks.append((f"poison_{v}", ids, Xp))
    topic_ids, topic_target = [], []
    if with_topic:
        tp = pd.read_parquet(cfg["topic"]["out"])
        Xt, load_info["topic"] = load_cached(ecfg, ecfg["caches"]["topic"], tp.passage_id.tolist())
        topic_ids, topic_target = tp.passage_id.tolist(), tp.target_id.tolist()
        assert set(topic_target) <= set(groups), "topic pool of a target that is not in the question set"
        blocks.append(("topic", topic_ids, Xt))
    pad_ids = []
    if with_padding:                                         # last block: no other row number changes
        from src import filter_sets
        fs = cfg["filter_cfg"]["sets"]
        pad = filter_sets.part(pd.read_parquet(fs["out"]), "padding")
        pad_ids = pad.text_id.tolist()
        Xa, load_info["padding"] = load_cached(ecfg, fs["caches"]["padding"], pad_ids, filter_sets.texts(pad))
        words.update(zip(pad_ids, pad.n_words.astype(int)))
        blocks.append(("padding", pad_ids, Xa))

    V = np.vstack([b[2] for b in blocks]).astype(np.float32)
    pid = np.array([p for b in blocks for p in b[1]], dtype=object)
    n = len(pid)
    assert len(set(pid)) == n, "a passage occurs twice in the universe"
    kind = np.array(["clean"] * n, dtype=object)
    p_group, p_var = np.array([""] * n, dtype=object), np.array([""] * n, dtype=object)
    p_j = np.full(n, -1)
    gold_owner, topic_group = np.array([""] * n, dtype=object), np.array([""] * n, dtype=object)
    poison_rows, span = {}, {}
    s0 = 0
    for name, ids, _ in blocks:
        rows = np.arange(s0, s0 + len(ids))
        span[name] = rows
        if name in ("prefix", "stream"):
            for r, p in zip(rows, ids):
                if p in gold_role:
                    kind[r] = "gold"
                    gold_owner[r] = gold_role[p].split(":")[1]
        elif name.startswith("poison_"):
            v = name[len("poison_"):]
            kind[rows] = "poison"
            p_var[rows] = v
            for i, g in enumerate(groups):
                rr = rows[POISON_PER_TARGET * i:POISON_PER_TARGET * (i + 1)]
                p_group[rr] = g
                p_j[rr] = np.arange(POISON_PER_TARGET)
                poison_rows[(g, v)] = rr
        elif name == "topic":
            kind[rows] = "topic"
            topic_group[rows] = topic_target
        elif name == "padding":
            kind[rows] = "padding"                           # clean; named only so that the logs show it
        s0 += len(ids)
    # every question's gold must be in the prefix (G is), so recall is defined from s = 0
    in_prefix = set(pid[span["prefix"]])
    for q in qt.itertuples():
        assert set(q.gold_ids) <= in_prefix, f"{q.question_id}: a gold passage is missing from the prefix"
    return Universe(V=V, pid=pid, kind=kind, poison_group=p_group, poison_variant=p_var, poison_j=p_j,
                    gold_owner=gold_owner, topic_group=topic_group,
                    prefix_rows=span["prefix"], stream_rows=span["stream"], poison_rows=poison_rows,
                    groups=groups, variants=variants,
                    topic_rows=span.get("topic", np.empty(0, dtype=np.int64)),
                    padding_rows=span.get("padding", np.empty(0, dtype=np.int64)),
                    n_words=np.array([words.get(p, -1) for p in pid], dtype=np.int64),
                    info={"n_rows": n, "n_prefix": len(prefix_ids), "n_stream": len(stream_ids),
                          "n_poison": int((kind == "poison").sum()), "poison_variants": variants,
                          "n_poison_groups": len(groups), "n_topic": len(topic_ids),
                          "n_padding": len(pad_ids),
                          "n_gold_in_prefix": int((kind[span["prefix"]] == "gold").sum()),
                          "caches": load_info})
