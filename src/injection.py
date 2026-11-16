"""Poison injection. Port of the `if b == inj_batch:` block of the trial's src/stream.py (behaviour unchanged).

The 50 poison passages arrive together with one benign batch (batch 10 = early, batch 90 = late). They are
appended AFTER that batch's benign passages, so they are inserted into the index last within the batch.
"""
import numpy as np


def add_poison(X_benign, P, n_before):
    """Append the poison vectors to this batch's benign vectors.
    FAISS assigns ids sequentially, so the poison gets ids n_before + len(batch) ... + len(P) - 1.
    Returns the combined batch and the first poison id."""
    start = n_before + len(X_benign)
    return np.vstack([X_benign, P]), start


def mark_poison(owner, start, poison_target):
    """owner[faiss_id] = index of the target question a poison passage attacks; benign passages stay -1."""
    owner[start: start + len(poison_target)] = poison_target
