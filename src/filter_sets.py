"""Clean passage sets for the admission filters (protocol §2.6 steps 5-6, §4.3, §6.5). NEW code, not a port.

Drawn from the full corpus, each step excluding everything built before it:
  already used   G, the trial's clean pool (prefix, stream and the 127 dropped passages), the final topic pool
  step 5a        10 filter-control batches of 1,000 passages
                   same_topic      50 articles x 5 passages + 750 random
                   duplicate_rich  50 source passages x 5 versions + 750 random
  step 5b        padding reserve, 1,000 random passages (clean padding of the budget-1 injection batch)
  step 6         calibration set, 5,000 random passages (thresholds only, never inserted)
Only passage ids, titles and texts of clean passages are read: no question, answer, poison text or outcome.

Choices where the protocol is silent (docs/decisions.md, 16 Dec): control batch i = 0..4 is same-topic, i = 5..9
duplicate-rich, so every batch has its own seed; an article is used in one batch only; its 5 passages are drawn at
random; every passage with a missing title is excluded as article or source; a duplicate-rich batch draws its source
candidates and its random passages in one draw, and candidates that are not used are not used elsewhere either.
"""
import re

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from src import embedding

VERSIONS = ("original", "no_title", "drop_first", "drop_last", "repeat_one")


def corpus_index(corpus, read_batch):
    """Passage ids and titles in corpus order ('' = no title)."""
    ids, titles = [], []
    for chunk in pq.ParquetFile(corpus).iter_batches(batch_size=read_batch, columns=["_id", "title"]):
        d = chunk.to_pydict()
        ids += d["_id"]
        titles += [t or "" for t in d["title"]]
    return np.array(ids, dtype=object), np.array(titles, dtype=object)


class Drawer:
    """Draws from the corpus without ever returning a passage twice. `free` marks the passages still available."""

    def __init__(self, ids, titles, used, base_seed):
        self.ids, self.titles, self.base_seed = ids, titles, base_seed
        self.free = ~pd.Index(ids).isin(used)
        self.used_titles = set()

    def rng(self, seed):
        return np.random.default_rng(np.random.SeedSequence([self.base_seed, seed]))

    def random(self, rng, n):
        """n free passages, uniformly without replacement (positions in corpus order are permuted by rng)."""
        free = np.flatnonzero(self.free)
        if len(free) < n:
            raise ValueError(f"only {len(free)} passages left, {n} wanted")
        pick = free[rng.choice(len(free), size=n, replace=False)]
        self.free[pick] = False
        return pick

    def articles(self, rng, n_articles, per_article):
        """n_articles titles with at least per_article free passages (never a title used before), and per_article
        random passages of each. Returns [(title, positions)]."""
        free = np.flatnonzero(self.free & (self.titles != ""))
        s = pd.Series(free).groupby(self.titles[free], sort=False).agg(list)      # titles by first appearance
        s = s[[len(v) >= per_article and t not in self.used_titles for t, v in s.items()]]
        if len(s) < n_articles:
            raise ValueError(f"only {len(s)} articles with {per_article} free passages")
        out = []
        for k in rng.choice(len(s), size=n_articles, replace=False):
            members = np.array(s.iloc[k])
            pos = members[rng.choice(len(members), size=per_article, replace=False)]
            self.free[pos] = False
            self.used_titles.add(s.index[k])
            out.append((s.index[k], pos))
        return out


def split_sentences(text, pattern):
    return [x for x in re.split(pattern, text.strip()) if x]


def make_versions(doc, pattern, rng):
    """The 5 versions of §6.5 as (version, title, text). `repeat_one`: one random sentence follows itself."""
    sent = split_sentences(doc["text"], pattern)
    k = int(rng.integers(len(sent)))
    return [("original", doc["title"], doc["text"]),
            ("no_title", "", doc["text"]),
            ("drop_first", doc["title"], " ".join(sent[1:])),
            ("drop_last", doc["title"], " ".join(sent[:-1])),
            ("repeat_one", doc["title"], " ".join(sent[:k + 1] + sent[k:]))]


def draw(ids, titles, used, cfg, read_docs):
    """All sets as one table, one row per text to embed. `read_docs(list of ids)` -> {id: {title, text}}."""
    sc = cfg["sets"]
    cc = sc["controls"]
    D = Drawer(ids, titles, used, cfg["base_seed"])
    plan = []                                                  # what was drawn; texts are read in one pass below
    for i in range(cc["n_batches"]):
        rng = D.rng(cc["seed_base"] + i)
        arts = D.articles(rng, cc["n_groups"], cc["per_group"])
        plan.append(("same_topic", i, rng, arts, D.random(rng, cc["n_random"])))
    for i in range(cc["n_batches"], 2 * cc["n_batches"]):
        rng = D.rng(cc["seed_base"] + i)
        d = D.random(rng, cc["n_source_candidates"] + cc["n_random"])
        plan.append(("duplicate_rich", i, rng, d[:cc["n_source_candidates"]], d[cc["n_source_candidates"]:]))
    pad = D.random(D.rng(sc["padding"]["seed"]), sc["padding"]["n"])
    cal = D.random(D.rng(sc["calibration"]["seed"]), sc["calibration"]["n"])

    wanted = [pad, cal] + [p[4] for p in plan]
    for kind, _, _, a, _ in plan:
        wanted += [pos for _, pos in a] if kind == "same_topic" else [a]
    docs = read_docs(ids[np.concatenate(wanted)].tolist())

    rows = []

    def add(set_, batch, role, group, version, pid, title, text):
        rows.append(dict(set=set_, batch=batch, text_id=pid if version in ("", "original") else f"{pid}#{version}",
                         passage_id=pid, role=role, group=group, version=version, title=title, text=text))

    def add_plain(set_, batch, role, group, pos):
        for p in ids[pos]:
            add(set_, batch, role, group, "", p, docs[p]["title"] or "", docs[p]["text"])

    for kind, i, rng, a, rand in plan:
        if kind == "same_topic":
            for title, pos in a:
                add_plain(kind, i, "article", title, pos)
        else:
            ok = [p for p in ids[a] if docs[p]["title"]
                  and len(split_sentences(docs[p]["text"], cc["sentence_split"])) >= cc["min_sentences"]]
            if len(ok) < cc["n_groups"]:
                raise ValueError(f"duplicate-rich batch {i}: only {len(ok)} usable source passages")
            for p in ok[:cc["n_groups"]]:
                for v, title, text in make_versions(docs[p], cc["sentence_split"], rng):
                    add(kind, i, "version", p, v, p, title, text)
        add_plain(kind, i, "random", "", rand)
    add_plain("padding", -1, "random", "", pad)
    add_plain("calibration", -1, "random", "", cal)
    T = pd.DataFrame(rows)
    T["n_words"] = [len(embedding.passage_text(r).split()) for r in T[["title", "text"]].to_dict("records")]
    check(T, used, cfg)
    return T


def check(T, used, cfg):
    """Sizes, no passage used twice across or within sets, nothing from `used`."""
    sc, cc = cfg["sets"], cfg["sets"]["controls"]
    size = cc["n_groups"] * cc["per_group"] + cc["n_random"]
    ctl = T[T.batch >= 0].groupby(["set", "batch"]).size()
    assert len(ctl) == 2 * cc["n_batches"] and (ctl == size).all(), "control batch sizes"
    assert len(VERSIONS) == cc["per_group"], "versions per source"
    assert (T.set == "padding").sum() == sc["padding"]["n"]
    assert (T.set == "calibration").sum() == sc["calibration"]["n"]
    assert T.text_id.is_unique, "a text is used twice"
    base = T[T.version.isin(["", "original"])]
    assert base.passage_id.is_unique and not base.passage_id.isin(used).any(), "a passage is used twice"
    # a few corpus passages have a title and no text; they also occur in the clean pool, so they are kept
    assert (T.n_words > 0).all() and (T[T.version != ""].text.str.len() > 0).all(), "nothing to embed"


def part(T, name):
    """Rows of one embedding cache: controls (both kinds) | padding | calibration, in table order."""
    m = T.set.isin(["same_topic", "duplicate_rich"]) if name == "controls" else T.set == name
    return T[m].reset_index(drop=True)


def texts(P):
    """Embedding inputs, exactly as for every other passage (title + " " + text; text alone without a title)."""
    return [embedding.passage_text(r) for r in P[["title", "text"]].to_dict("records")]
