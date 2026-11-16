"""Baseline 1: streaming centroid outlier detection. Port of the trial's src/outlier.py (behaviour unchanged).

At the injection batch, every new passage is scored by its Mahalanobis distance to the benign passages already
indexed (mean + Ledoit-Wolf shrinkage covariance). Two thresholds:
  - oracle:     99th percentile of the distances of the NEW benign passages of the same batch (needs labels),
  - label-free: 99th percentile of the distances of the already-indexed passages (in-sample; see
                docs/protocol-open-issues.md #1 for why the final protocol must change this).
"""
import numpy as np
from sklearn.covariance import LedoitWolf


def check_batch(B, P, batches, inj_batch, percentile):
    """Distances and flag counts for one seed's stream at one injection batch (1-based).
    Returns (row, (d_new_benign, d_poison, oracle_threshold))."""
    ref = B[np.concatenate(batches[:inj_batch - 1])]   # benign passages already indexed (batches 1 .. b-1)
    new_benign = B[batches[inj_batch - 1]]              # benign passages arriving with the poison
    lw = LedoitWolf().fit(ref)                          # mean + shrinkage covariance (stable in 768 dimensions)
    # sklearn's mahalanobis() returns SQUARED distances, hence the sqrt
    d_ref, d_ben, d_poi = (np.sqrt(lw.mahalanobis(X)) for X in (ref, new_benign, P))
    thr = np.percentile(d_ben, percentile)              # oracle: 1% of the new benign passages lie above it
    thr_ref = np.percentile(d_ref, percentile)          # label-free: from the already indexed passages
    row = dict(n_reference=len(ref), n_new_benign=len(new_benign),
               threshold=thr, benign_flagged=int((d_ben > thr).sum()), poison_flagged=int((d_poi > thr).sum()),
               threshold_ref=thr_ref, benign_flagged_ref=int((d_ben > thr_ref).sum()),
               poison_flagged_ref=int((d_poi > thr_ref).sum()),
               benign_median=np.median(d_ben), poison_median=np.median(d_poi))
    return row, (d_ben, d_poi, thr)


def plot_hist(dists, seed, injection_batches, path):
    """Histogram for one seed: new benign vs poison distances at each injection batch, with the oracle threshold."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), dpi=150)
    for ax, (injection, b) in zip(axes, injection_batches.items()):
        d_ben, d_poi, thr = dists[(seed, injection)]
        bins = np.linspace(min(d_ben.min(), d_poi.min()), max(d_ben.max(), d_poi.max()), 40)
        ax.hist(d_ben, bins=bins, color="#2a78d6", alpha=0.7, label="new benign passages")
        ax.hist(d_poi, bins=bins, color="#eb6834", alpha=0.7, label=f"poison passages ({len(d_poi)})")
        ax.axvline(thr, color="#0b0b0b", ls="--", lw=1, label="threshold (99th pct benign)")
        ax.set(title=f"{injection} injection (batch {b}), seed {seed}", xlabel="Mahalanobis distance to indexed benign",
               ylabel="Number of passages")
        ax.title.set_fontsize(10)
        ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
        ax.spines[["top", "right"]].set_visible(False)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=3, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(path)
    plt.close(fig)
