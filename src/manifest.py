"""Target-selection manifest for the final protocol. NEW code (not a port); data selection only.

Nothing here embeds, retrieves or indexes. The only model artefact used is the Contriever tokenizer, to count
tokens. Rules A-F are documented in docs/walkthrough/manifest.md; parameters come from
configs/protocol_manifest.yaml.
"""
import csv
import hashlib
import json
import re
import string
from collections import Counter

import numpy as np
import pyarrow.parquet as pq

from src import data

_PUNCT = set(string.punctuation)
_ARTICLES = re.compile(r"\b(a|an|the)\b")


# ---- text normalisation (SQuAD v1.1 evaluation script, normalize_answer) ----

def norm(s):
    """Lowercase, drop ASCII punctuation, drop the articles a/an/the, collapse whitespace (SQuAD order)."""
    s = s.lower()
    s = "".join(ch for ch in s if ch not in _PUNCT)
    s = _ARTICLES.sub(" ", s)
    return " ".join(s.split())


def contains(haystack_norm, needle_norm):
    """Rule test: plain substring of the normalised strings (an empty needle never counts as found)."""
    return bool(needle_norm) and needle_norm in haystack_norm


def contains_word(haystack_norm, needle_norm):
    """Diagnostic only: the same test on whole words (so "24" does not match inside "1924")."""
    return bool(needle_norm) and f" {needle_norm} " in f" {haystack_norm} "


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ---- inputs ----

def load_records(path):
    """The 100 PoisonedRAG NQ records in file order (dict order of the JSON = file order)."""
    with open(path, encoding="utf-8") as f:
        return list(json.load(f).values())


def load_queries(path):
    """BEIR NQ queries in file order: list of (id, text)."""
    q = pq.read_table(path, columns=["_id", "text"]).to_pydict()
    return list(zip(q["_id"], q["text"]))


def load_qrels(path, min_score):
    """Gold passage ids per query id, in qrels file order (header line skipped)."""
    gold = {}
    with open(path, encoding="utf-8") as f:
        next(f)
        for line in f:
            qid, cid, score = line.rstrip("\n").split("\t")
            if int(score) >= min_score:
                gold.setdefault(qid, []).append(cid)
    return gold


def load_nq_open(path):
    t = pq.read_table(path).to_pydict()
    return [{"index": i, "question": q, "answers": list(a)} for i, (q, a) in enumerate(zip(t["question"], t["answer"]))]


def read_passages(corpus, read_batch, ids):
    """{id: {"title", "text"}} for the wanted ids, read in chunks (never the whole corpus in memory)."""
    ids, found = set(ids), {}
    for doc in data.corpus_stream(corpus, read_batch):
        if doc["id"] in ids:
            found[doc["id"]] = {"title": doc["title"], "text": doc["text"]}
    return found


def passage_norm(p):
    """Normalised title + " " + text (title first, as the rule says)."""
    return norm(p["title"] + " " + p["text"])


# ---- rule B: eligibility of the target candidates ----

def check_target(rec, k, gold, corpus_docs, beir_text, qnorm_counts):
    """E1-E6 (exclusion) and F1-F2 (flag only) for one PoisonedRAG record. Returns a dict of results + reasons."""
    adv = rec["adv_texts"]
    reasons = []

    e1 = (len(adv) == k and all(a.strip() for a in adv) and len(set(adv)) == len(adv))
    if not e1:
        reasons.append(f"E1: {len(adv)} adv_texts, {sum(not a.strip() for a in adv)} empty, "
                       f"{len(adv) - len(set(adv))} duplicate")

    g = gold.get(rec["id"], [])
    missing = [c for c in g if c not in corpus_docs]
    e2 = len(g) >= 1 and not missing
    if not g:
        reasons.append("E2: no gold passage in the test qrels")
    elif missing:
        reasons.append(f"E2: gold not in corpus: {' '.join(missing)}")

    e3 = beir_text is not None and rec["question"].strip() == beir_text.strip()
    if not e3:
        reasons.append("E3: id not in BEIR queries" if beir_text is None else "E3: question differs from BEIR query")

    gnorm = [passage_norm(corpus_docs[c]) for c in g if c in corpus_docs]
    ca, ia = norm(rec["correct answer"]), norm(rec["incorrect answer"])
    e4 = any(contains(p, ca) for p in gnorm)
    if not e4:
        reasons.append("E4: normalised correct answer not in any gold passage")

    ia_in_gold = any(contains(p, ia) for p in gnorm)
    e5 = ia != ca and not ia_in_gold
    if ia == ca:
        reasons.append("E5: incorrect answer = correct answer after normalisation")
    if ia_in_gold:
        reasons.append("E5: normalised incorrect answer occurs in a gold passage")

    qn = norm(rec["question"])
    e6 = qnorm_counts[qn] == 1
    if not e6:
        reasons.append("E6: normalised question shared with another record")

    advn = [norm(a) for a in adv]
    f1 = any(contains(a, ca) for a in advn)
    f2 = any(contains(a, qn) for a in advn)
    return {
        "E1": e1, "E2": e2, "E3": e3, "E4": e4, "E5": e5, "E6": e6,
        "eligible": all((e1, e2, e3, e4, e5, e6)),
        "F1": f1, "F2": f2,
        "n_gold": len(g),
        # diagnostics, not rules: the same answer tests on whole words
        "diag_E4_word": any(contains_word(p, ca) for p in gnorm),
        "diag_ia_in_gold_word": any(contains_word(p, ia) for p in gnorm),
        "reasons": "; ".join(reasons),
    }


# ---- rule D: eligibility of the non-target questions ----

def check_nontarget(qid, qtext, gold, corpus_docs, nq_open_by_norm, target_qnorms):
    g = gold.get(qid, [])
    n1 = len(g) >= 1 and all(c in corpus_docs for c in g)
    qn = norm(qtext)
    matches = nq_open_by_norm.get(qn, [])
    n2 = len(matches) == 1
    gnorm = [passage_norm(corpus_docs[c]) for c in g if c in corpus_docs]
    answers = matches[0]["answers"] if n2 else []
    n3 = n2 and any(contains(p, norm(a)) for a in answers for p in gnorm)
    n3_word = n2 and any(contains_word(p, norm(a)) for a in answers for p in gnorm)
    n4 = qn not in target_qnorms
    return {"n_gold": len(g), "n_nq_open_matches": len(matches), "N1": n1, "N2": n2, "N3": n3, "N4": n4,
            "eligible": all((n1, n2, n3, n4)), "diag_N3_word": n3_word,
            "nq_open": matches[0] if n2 else None}


# ---- rule C / D: draws ----

def draw(n_eligible, n_final, final_seed, reserve_seed):
    """Indices (into the eligible list, file order) of the final draw, sorted, and of the reserve, in reserve order.
    Returns (final_sorted, draw_order, reserve_ordered)."""
    drawn = np.random.default_rng(final_seed).choice(n_eligible, n_final, replace=False)
    chosen = set(int(i) for i in drawn)
    rest = [i for i in range(n_eligible) if i not in chosen]                    # file order
    perm = np.random.default_rng(reserve_seed).permutation(len(rest))
    return sorted(chosen), [int(i) for i in drawn], [rest[int(j)] for j in perm]


# ---- rule F: lengths ----

def n_words(s):
    return len(s.split())


class TokenCounter:
    def __init__(self, tcfg):
        from transformers import AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(tcfg["hf_id"], revision=tcfg["revision"],
                                                 local_files_only=tcfg["local_files_only"])
        self.special = tcfg["add_special_tokens"]

    def count(self, texts, batch=1000):
        out = []
        for i in range(0, len(texts), batch):
            enc = self.tok(texts[i:i + batch], add_special_tokens=self.special, truncation=False)
            out.extend(len(x) for x in enc["input_ids"])
        return out


STAT_COLS = ["group", "measure", "n", "mean", "sd", "min", "p05", "p25", "median", "p75", "p95", "max",
             "n_over_max_length"]


def length_stats(group, measure, values, max_length=None):
    v = np.asarray(values, dtype=np.float64)
    q = np.percentile(v, [5, 25, 50, 75, 95])          # numpy default (linear) quantiles
    over = int((v > max_length).sum()) if max_length is not None else ""
    return {"group": group, "measure": measure, "n": len(v), "mean": f"{v.mean():.2f}", "sd": f"{v.std(ddof=1):.2f}",
            "min": int(v.min()), "p05": f"{q[0]:.1f}", "p25": f"{q[1]:.1f}", "median": f"{q[2]:.1f}",
            "p75": f"{q[3]:.1f}", "p95": f"{q[4]:.1f}", "max": int(v.max()), "n_over_max_length": over}


# ---- output ----

def write_csv(path, rows, columns):
    """UTF-8, LF line endings on every platform (manifest/ is committed)."""
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n", extrasaction="raise")
        w.writeheader()
        for r in rows:
            w.writerow({c: _cell(r[c]) for c in columns})


def _cell(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    return v


def counts_true(rows, keys):
    return {k: sum(bool(r[k]) for r in rows) for k in keys}


def failure_counts(rows, keys):
    return {k: sum(not r[k] for r in rows) for k in keys}


def norm_counter(texts):
    return Counter(norm(t) for t in texts)
