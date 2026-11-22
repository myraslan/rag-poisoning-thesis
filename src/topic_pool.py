"""Topic pool for the topic-focused stream (protocol §2.6 step 4, §4.2 option (b)). NEW code, not a port.
Pilot: development targets only.

Per target:
  same-article = every corpus passage whose title equals the title of one of the target's gold passages
                 (corpus file order);
  BM25 top-50  = Okapi BM25 of the ORIGINAL question over the full corpus (title + " " + text), k1 = 0.9, b = 0.4,
                 SQuAD-normalised tokens (src/manifest.norm), IDF from the full corpus, computed in chunks with numpy;
  candidates   = same-article first, then BM25 in rank order, de-duplicated, capped at 50;
  topic pool   = candidates minus G minus the clean pool (a candidate already in the pool stays where it is).
A passage that is a candidate for two targets is kept once, for the first target in pilot order (logged).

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


def build(cfg, qtext, gold_ids, pool_set, log=print):
    tc, inp = cfg["topic"], cfg["inputs"]
    targets = cfg["pilot"]["targets"]
    dev = pd.read_csv(inp["targets_dev"]).set_index("id")
    import json
    qtoks = {t: norm(qtext[t]).split() for t in targets}
    lengths, ids, titles, post = corpus_bm25_stats(inp["corpus"], inp["corpus_read_batch"],
                                                   [w for t in targets for w in qtoks[t]], log)
    pos = {p: i for i, p in enumerate(ids)}
    gold_set = set(gold_ids)
    rows, taken, info = [], set(), {"N": len(ids), "avgdl": float(lengths.mean()), "per_target": {}}
    for t in targets:
        golds = json.loads(dev.loc[t, "gold_ids"])
        gtitles = {titles[pos[g]] for g in golds}
        same = [i for i, tt in enumerate(titles) if tt in gtitles]
        sc = bm25_scores(qtoks[t], lengths, post, tc["bm25_k1"], tc["bm25_b"])
        order = np.lexsort((np.arange(len(sc)), -sc))[:tc["bm25_top"]]        # score desc, then corpus position
        bm_rank = {int(i): r + 1 for r, i in enumerate(order)}
        cand, seen = [], set()
        for i in same + [int(i) for i in order]:
            if i not in seen:
                seen.add(i)
                cand.append(i)
        cand = cand[:tc["cap_per_target"]]
        same_set = set(same)
        n_g = n_p = n_dup = 0
        for i in cand:
            p = ids[i]
            if p in gold_set:
                n_g += 1
                continue
            if p in pool_set:
                n_p += 1
                continue
            if p in taken:
                n_dup += 1
                continue
            taken.add(p)
            rows.append(dict(passage_id=p, target_id=t, source="same_article" if i in same_set else "bm25",
                             bm25_rank=bm_rank.get(i), bm25_score=float(sc[i]), title=titles[i]))
        info["per_target"][t] = dict(gold_titles=sorted(gtitles), n_same_article=len(same),
                                     n_candidates=len(cand), removed_gold=n_g, removed_pool=n_p,
                                     removed_dup=n_dup, n_topic=sum(r["target_id"] == t for r in rows),
                                     n_from_same_article=sum(r["target_id"] == t and r["source"] == "same_article"
                                                             for r in rows))
    info["n_topic"] = len(rows)
    return pd.DataFrame(rows), info
