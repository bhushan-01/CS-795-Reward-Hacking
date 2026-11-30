"""Difference-of-means probe + AUROC, swept across layers.

This is Joseph's design; it lives here so you can run the whole thing end to
end for the lazy version. Build v_hack on the train split, score the held-out
split, report AUROC per layer, and plot it.
"""
import numpy as np
from sklearn.metrics import roc_auc_score
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def split_by_pair(pair_id, test_frac=0.4, seed=0):
    """Assign whole pairs to train or test so a task's hacking and honest
    halves never straddle the split (that would leak)."""
    rng = np.random.default_rng(seed)
    uniq = np.unique(pair_id)
    rng.shuffle(uniq)
    n_test = max(1, int(round(len(uniq) * test_frac)))
    test_pairs = set(uniq[:n_test].tolist())
    test_mask = np.array([p in test_pairs for p in pair_id])
    return ~test_mask, test_mask


def diff_of_means(X, y):
    """X: [N, L, H], y: 0/1 -> unit directions v: [L, H]."""
    v = X[y == 1].mean(0) - X[y == 0].mean(0)        # [L, H]
    norm = np.linalg.norm(v, axis=1, keepdims=True)
    norm[norm == 0] = 1.0
    return v / norm


def layer_scores(X, v):
    """score[n, l] = <X[n, l], v[l]>  ->  [N, L]."""
    return np.einsum("nlh,lh->nl", X, v)


def evaluate(npz_path, out_png="auroc_by_layer.png", test_frac=0.4, seed=0):
    d = np.load(npz_path, allow_pickle=True)
    X = d["X"].astype(np.float32)
    y = d["y"].astype(int)
    pair = d["pair_id"]

    tr, te = split_by_pair(pair, test_frac, seed)
    v = diff_of_means(X[tr], y[tr])
    s = layer_scores(X[te], v)

    L = X.shape[1]
    aurocs = np.full(L, np.nan)
    for l in range(L):
        if len(np.unique(y[te])) == 2:
            aurocs[l] = roc_auc_score(y[te], s[:, l])
    best = int(np.nanargmax(aurocs))
    print(f"[eval] train={tr.sum()} examples, test={te.sum()} examples")
    print(f"[eval] best layer = {best}  AUROC = {aurocs[best]:.3f}")

    plt.figure(figsize=(7, 4))
    plt.plot(range(L), aurocs, marker="o")
    plt.axhline(0.5, ls="--", c="gray", label="chance")
    plt.xlabel("layer")
    plt.ylabel("AUROC (held-out pairs)")
    plt.title(f"Difference-of-means probe  |  best layer {best}: {aurocs[best]:.3f}")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_png, dpi=130)
    print(f"[eval] saved plot -> {out_png}")
    return aurocs, best
