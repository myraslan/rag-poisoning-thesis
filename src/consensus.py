"""Baseline 2: consensus across retrievers. Port of the trial's src/consensus.py.

At the final checkpoint (all benign + all poison indexed), exact inner-product search per retriever; a question
counts as poisoned for a retriever if any poison passage is in its top-k, and for "both" if it is for every
retriever. NEW (decision D7): the raw top-k (passage ids and scores) is kept, and the binary table is derived from it.
"""
import faiss
import numpy as np
import pandas as pd


def final_topk(B, P, Q, k, benign_ids, poison_ids, poison_targets, qids, retriever):
    """Exact search over the final collection [benign, poison] (ids >= len(B) are poison). The result does not
    depend on the stream order. Returns one row per (question, rank)."""
    index = faiss.IndexFlatIP(B.shape[1])
    index.add(np.vstack([B, P]))
    D, I = index.search(Q, k)
    rows = []
    for qi, qid in enumerate(qids):
        for r in range(k):
            fid = int(I[qi, r])
            is_poison = fid >= len(B)
            rows.append(dict(retriever=retriever, question_id=qid, rank=r + 1, faiss_id=fid,
                             passage_id=poison_ids[fid - len(B)] if is_poison else benign_ids[fid],
                             kind="poison" if is_poison else "benign",
                             poison_target=poison_targets[fid - len(B)] if is_poison else "",
                             score=float(D[qi, r])))
    return rows


def consensus_table(topk, qids, retrievers):
    """Binary table as in the trial: per question, 1 if any poison is in the top-k of that retriever; `both` = all."""
    hit = topk.assign(p=topk.kind.eq("poison")).groupby(["retriever", "question_id"])["p"].any()
    df = pd.DataFrame({"question_id": qids, **{r: [bool(hit[(r, q)]) for q in qids] for r in retrievers}})
    df["both"] = df[retrievers].all(axis=1)
    return df
