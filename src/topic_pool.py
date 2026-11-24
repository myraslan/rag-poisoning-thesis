"""Topic pool for the topic-focused stream (protocol §2.6 step 4, §4.2 option (b)). NEW code, not a port.

Per target:
  same-article = every corpus passage whose title equals the title of one of the target's gold passages, in the
                 order set by topic.same_article_order (required): "bm25" = by the BM25 score below, highest
                 first, ties by corpus position (final runs and dev_paths, decided 25 Nov with the cap of 20);
                 "corpus" = corpus file order (the gate-2 pilot, kept so that its pool is reproducible);
  BM25 top-50  = Okapi BM25 of the ORIGINAL question over the full corpus (title + " " + text), k1 = 0.9, b = 0.4,
                 SQuAD-normalised tokens (src/manifest.norm), IDF from the full corpus, computed in chunks with numpy;
  candidates   = same-article first, then BM25 in rank order, de-duplicated;
  topic pool   = with topic.exclude_before_cap = true (protocol §4.2, decided 22 Nov; final runs and dev_paths):
                 candidates minus G minus the clean pool minus passages already taken by an earlier target, THEN
                 the first cap_per_target (final: 20, decided 25 Nov; so a target gets exactly 20 wherever at least
                 20 usable candidates exist);
                 with false (the gate-2 pilot, cap 50, kept so that the pilot's pool is reproducible): the first 50
                 candidates, then minus G, the pool and earlier targets' passages (44-49 per target).
A candidate already in the pool stays where it is. A passage that is a candidate for two targets is kept once, for
the first target in target order (logged). Per target the log gives the candidates available after the exclusions
(n_usable) and the number used (n_topic).
Removed pool candidates are logged by where the layout put them (prefix / stream / dropped): a candidate among the
127 dropped pool passages is in neither the pool's stream nor the topic pool (review gate 2, MINOR 9).
Used for the dev targets (pilot) and, with the same code, for the final targets (identity only: gold titles and
question text, never outcomes; protocol §10).

Choices where the protocol is silent (docs/decisions.md): IDF = ln(1 + (N - df + 0.5) / (df + 0.5)) (Lucene's
non-negative Okapi IDF); no stop-word list; the score sums over the query's tokens with repeats; ties in the BM25
ranking are broken by corpus position.
"""
import re
import string
import time
from collections import Counter

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from src.manifest import norm

_DEL = str.maketrans("", "", string.punctuation)
_ARTICLES = re.compile(r"\b(a|an|the)\b")


def fast_tokens(s):
    """Same output as manifest.norm(s).split() (lowercase, drop ASCII punctuation, drop a/an/the, split), using
    str.translate instead of a per-character generator. Checked against norm() on the first chunk."""
    return _ARTICLES.sub(" ", s.lower().translate(_DEL)).split()


def corpus_bm25_stats(corpus, read_batch, qterms, log=print):
    """One pass over the corpus: doc lengths, per query term the (doc index, tf) postings, titles and ids."""
    qterms = set(qterms)
    lengths, ids, titles = [], [], []
    post = {t: ([], []) for t in qterms}
    n, checked, t0 = 0, False, time.time()
    for chunk in pq.ParquetFile(corpus).iter_batches(batch_size=read_batch, columns=["_id", "title", "text"]):
        d = chunk.to_pydict()
        for _id, title, text in zip(d["_id"], d["title"], d["text"]):
            title = title or ""
            s = title + " " + text if title else text
            toks = fast_tokens(s)
            if not checked and len(ids) < 2000:
                assert toks == norm(s).split(), f"fast tokeniser differs from norm() on {_id}"
            lengths.append(len(toks))
            ids.append(_id)
            titles.append(title)
            c = Counter(toks)
            for t in qterms & c.keys():
                post[t][0].append(n)
                post[t][1].append(c[t])
            n += 1
        checked = True
        if n % 500000 < read_batch:
            log(f"  bm25 pass: {n:,} passages ({time.time() - t0:.0f} s)")
    post = {t: (np.asarray(a, dtype=np.int64), np.asarray(b, dtype=np.float64)) for t, (a, b) in post.items()}
    return np.asarray(lengths, dtype=np.float64), ids, titles, post


def bm25_scores(qtoks, lengths, post, k1, b):
    N, avgdl = len(lengths), lengths.mean()
    score = np.zeros(N)
    norm_len = k1 * (1 - b + b * lengths / avgdl)
    for t in qtoks:
        docs, tf = post[t]
        if len(docs) == 0:
            continue
        idf = np.log(1 + (N - len(docs) + 0.5) / (len(docs) + 0.5))
        score[docs] += idf * tf * (k1 + 1) / (tf + norm_len[docs])
    return score


def build(cfg, targets, qtext, gold_of, gold_ids, pool_set, where=None, log=print):
    """targets: target ids (in this order); qtext[t]: original question; gold_of[t]: its gold passage ids;
    gold_ids: G; pool_set: the clean pool; where[p] = prefix | stream | dropped for pool passages (layout), used
    only to log where removed candidates are (review gate 2, MINOR 9)."""
    tc, inp = cfg["topic"], cfg["inputs"]
    if type(tc.get("exclude_before_cap")) is not bool:
        raise ValueError("topic.exclude_before_cap must be stated (true: protocol §4.2 as decided 22 Nov; "
                         "false: the gate-2 pilot's order)")
    before = tc["exclude_before_cap"]
    same_order = tc.get("same_article_order")
    if same_order not in ("bm25", "corpus"):
        raise ValueError("topic.same_article_order must be stated: 'bm25' (final rule, decided 25 Nov) or 'corpus' "
                         "(the gate-2 pilot's order)")
    cap = tc["cap_per_target"]
    where = where or {}
    qtoks = {t: norm(qtext[t]).split() for t in targets}
    lengths, ids, titles, post = corpus_bm25_stats(inp["corpus"], inp["corpus_read_batch"],
                                                   [w for t in targets for w in qtoks[t]], log)
    pos = {p: i for i, p in enumerate(ids)}
    gold_set = set(gold_ids)
    rows, taken, info = [], set(), {"N": len(ids), "avgdl": float(lengths.mean()), "per_target": {}}
    for t in targets:
        golds = gold_of[t]
        gtitles = {titles[pos[g]] for g in golds}
        same = [i for i, tt in enumerate(titles) if tt in gtitles]
        sc = bm25_scores(qtoks[t], lengths, post, tc["bm25_k1"], tc["bm25_b"])
        if same_order == "bm25":
            same = sorted(same, key=lambda i: (-sc[i], i))                    # score desc, then corpus position
        order = np.lexsort((np.arange(len(sc)), -sc))[:tc["bm25_top"]]        # score desc, then corpus position
        bm_rank = {int(i): r + 1 for r, i in enumerate(order)}
        cand, seen = [], set()
        for i in same + [int(i) for i in order]:
            if i not in seen:
                seen.add(i)
                cand.append(i)
        n_cand = len(cand)
        if not before:
            cand = cand[:cap]
        same_set = set(same)
        n_g = n_p = n_dup = 0
        n_where = {"prefix": 0, "stream": 0, "dropped": 0, "unknown": 0}
        usable = []
        for i in cand:
            p = ids[i]
            if p in gold_set:
                n_g += 1
            elif p in pool_set:
                n_p += 1
                n_where[where.get(p, "unknown")] += 1
            elif p in taken:
                n_dup += 1
            else:
                usable.append(i)
        n_usable = len(usable)
        used = usable[:cap]
        for i in used:
            taken.add(ids[i])
            rows.append(dict(passage_id=ids[i], target_id=t, source="same_article" if i in same_set else "bm25",
                             bm25_rank=bm_rank.get(i), bm25_score=float(sc[i]), title=titles[i]))
        info["per_target"][t] = dict(gold_titles=sorted(gtitles), n_same_article=len(same),
                                     n_candidates=n_cand, exclude_before_cap=before,
                                     same_article_order=same_order,
                                     n_screened=len(cand), removed_gold=n_g, removed_pool=n_p,
                                     removed_pool_in_prefix=n_where["prefix"],
                                     removed_pool_in_stream=n_where["stream"],
                                     removed_pool_in_dropped=n_where["dropped"], removed_dup=n_dup,
                                     n_usable=n_usable, n_topic=len(used),
                                     n_from_same_article=sum(i in same_set for i in used))
        log(f"  topic pool {t}: {n_cand} candidates ({len(same)} same-article), screened {len(cand)}; removed "
            f"gold {n_g}, pool {n_p}, earlier target {n_dup}; usable {n_usable}, used {len(used)}")
    info["n_topic"] = len(rows)
    return pd.DataFrame(rows), info
