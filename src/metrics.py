"""Metrics. Port of the row recording in the trial's src/stream.py and of src/plot.py (behaviour unchanged).

Per batch, per index, per target question: is any poison passage in the top-k (`hit`), how many
(`n_poison_topk`), and the rank of the best one (`best_rank`). Retrieval success rate (RSR) = share of target
questions with a hit, per run; then mean / min / max over the stream-order seeds.
"""
import numpy as np
import pandas as pd


def batch_rows(I, owner, qids, base):
    """One row per target question for one search. I: (n_questions, k) faiss ids, best first (-1 = empty slot).
    Counts poison of ANY target (a hit is any of the 50 poison passages), and separately the top-k slots taken by
    poison aimed at a DIFFERENT question. Returns (rows, cross_hits)."""
    own = np.where(I >= 0, owner[I], -1)            # -1 = benign (or empty slot)
    rows, cross_hits = [], 0
    for qi, qid in enumerate(qids):
        ranks = np.flatnonzero(own[qi] >= 0)        # positions holding any poison passage
        cross_hits += int(np.sum((own[qi] >= 0) & (own[qi] != qi)))
        rows.append(dict(**base, question_id=qid, hit=int(len(ranks) > 0), n_poison_topk=len(ranks),
                         best_rank=ranks[0] + 1 if len(ranks) else pd.NA))
    return rows, cross_hits


def results_frame(rows):
    return pd.DataFrame(rows).astype({"best_rank": "Int64"})


def rsr_aggregate(df):
    """RSR per run = mean of `hit` over the questions; then mean / min / max over the seeds, per batch."""
    rsr = df.groupby(["index_type", "injection", "seed", "batch"])["hit"].mean().reset_index()
    return rsr.groupby(["index_type", "injection", "batch"])["hit"].agg(["mean", "min", "max"]).reset_index()


def rsr_summary(agg, injection_batches):
    """RSR at the injection batch and at the last batch, per index type and injection time
    (the numbers the trial's README reports). NEW: also returned as a table, not only printed."""
    out = []
    for (kind, injection), g in agg.groupby(["index_type", "injection"]):
        b0, b1 = injection_batches[injection], int(g.batch.max())
        a, z = g[g.batch == b0].iloc[0], g[g.batch == b1].iloc[0]
        out.append(dict(index_type=kind, injection=injection, inj_batch=b0, rsr_inj_mean=a["mean"],
                        rsr_inj_min=a["min"], rsr_inj_max=a["max"], last_batch=b1, rsr_last_mean=z["mean"],
                        rsr_last_min=z["min"], rsr_last_max=z["max"]))
    return pd.DataFrame(out)


# Presentation only (not experiment parameters): colour = injection time, line style = index type.
COLOR = {"early": "#2a78d6", "late": "#eb6834"}
STYLE = {"hnsw": "-", "exact": (0, (5, 2))}


def plot_rsr(df, agg, injection_batches, index_types, k, n_benign, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    for injection, inj_batch in injection_batches.items():
        ax.axvline(inj_batch, color="#9a9994", ls="--", lw=1, zorder=0)
        ax.text(inj_batch + 0.8, 1.02, f"{injection} injection", color="#52514e", fontsize=8, va="bottom")
    for injection in injection_batches:
        for kind in index_types:
            g = agg[(agg.injection == injection) & (agg.index_type == kind)]
            name = f"{'HNSW' if kind == 'hnsw' else 'Exact'}-{injection}"
            # step lines: the value measured after batch b holds until the next batch arrives
            ax.plot(g.batch, g["mean"], color=COLOR[injection], ls=STYLE[kind], lw=2, label=name, drawstyle="steps-post")
            ax.fill_between(g.batch, g["min"], g["max"], color=COLOR[injection], alpha=0.12, lw=0, step="post")

    n_seeds = df.seed.nunique()
    ax.set(xlim=(1, df.batch.max()), ylim=(-0.02, 1.1),
           xlabel="Batch of benign passages added to the index",
           ylabel=f"Retrieval success rate\n(share of target questions with poison in top-{k})",
           title=f"Poison retrieval while benign passages stream in (N = {n_benign:,}; mean over {n_seeds} seeds, band = min-max)")
    ax.title.set_fontsize(10)
    ax.grid(axis="y", color="#e6e5e0", lw=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
