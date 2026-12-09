"""Probe analysis on already-extracted activations (no GPU, no model needed).

Reads dataset_activations.npz (keys X_last, X_mean, y, family, pair_id) and:
  1. compares last-token vs mean pooling, AUROC per layer (split by pair so a
     task's honest and hacking halves never straddle train/test),
  2. runs the cross-family check: train the direction on 4 families, pick the
     best layer on those families only, then test on the held-out 5th family.

Outputs two plots + a printed summary. Pure numpy / sklearn / matplotlib.
"""
import argparse
import os
import numpy as np
from sklearn.metrics import roc_auc_score
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def split_by_pair(pair_id, test_frac, seed):
    rng = np.random.default_rng(seed)
    uniq = np.unique(pair_id)
    rng.shuffle(uniq)
    n_test = max(1, int(round(len(uniq) * test_frac)))
    test = set(uniq[:n_test].tolist())
    te = np.array([p in test for p in pair_id])
    return ~te, te


def layer_auroc(Xl, y, tr, te):
    """One layer slice Xl:[N,H] -> AUROC on the test split."""
    v = Xl[tr][y[tr] == 1].mean(0) - Xl[tr][y[tr] == 0].mean(0)
    n = np.linalg.norm(v)
    v = v / (n if n else 1.0)
    s = Xl[te] @ v
    if len(np.unique(y[te])) < 2:
        return np.nan
    return roc_auc_score(y[te], s)


def per_layer_cv(X, y, pair_id, n_splits=30, test_frac=0.3):
    """Mean AUROC per layer over several random pair-splits."""
    L = X.shape[1]
    out = np.zeros(L)
    for l in range(L):
        Xl = X[:, l, :].astype(np.float32)          # cast one layer at a time
        vals = []
        for s in range(n_splits):
            tr, te = split_by_pair(pair_id, test_frac, s)
            vals.append(layer_auroc(Xl, y, tr, te))
        out[l] = np.nanmean(vals)
    return out


def cross_family(X, y, pair_id, family, n_splits=15, test_frac=0.3):
    """Train on 4 families, pick best layer on those only, test on the 5th."""
    L = X.shape[1]
    fams = sorted(set(family.tolist()))
    rows = []
    for held in fams:
        tr_all = family != held
        te_all = family == held
        # pick best layer using only the training families (honest)
        layer_mean = np.zeros(L)
        for l in range(L):
            Xl = X[:, l, :].astype(np.float32)
            vals = []
            for s in range(n_splits):
                tr, te = split_by_pair(pair_id[tr_all], test_frac, s)
                idx = np.where(tr_all)[0]
                vals.append(layer_auroc(Xl[idx], y[tr_all], tr, te))
            layer_mean[l] = np.nanmean(vals)
        best = int(np.nanargmax(layer_mean))
        # train on all 4 families at best layer, test on held-out family
        Xb = X[:, best, :].astype(np.float32)
        auroc = layer_auroc(Xb, y, tr_all, te_all)
        rows.append((held, best, auroc))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", default="data/dataset_activations.npz")
    ap.add_argument("--out", default="analysis_out")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    d = np.load(args.npz, allow_pickle=True)
    y = d["y"].astype(int)
    pair_id = d["pair_id"]
    family = d["family"]
    pools = {"last": d["X_last"], "mean": d["X_mean"]}
    print(f"[load] {args.npz}: {len(y)} examples, "
          f"{pools['last'].shape[1]} layers, families={sorted(set(family.tolist()))}")

    # ---- 1. last vs mean, AUROC per layer ----
    plt.figure(figsize=(8, 5))
    best_summary = {}
    for name, X in pools.items():
        a = per_layer_cv(X, y, pair_id)
        b = int(np.nanargmax(a))
        best_summary[name] = (b, a[b])
        plt.plot(range(len(a)), a, marker="o", ms=3, label=f"{name} (best L{b}: {a[b]:.3f})")
        print(f"[pooling] {name:4s}  best layer {b}  AUROC {a[b]:.3f}")
    plt.axhline(0.5, ls="--", c="gray", label="chance")
    plt.xlabel("layer"); plt.ylabel("AUROC (held-out pairs)")
    plt.title("Reward-hack probe: last-token vs mean pooling")
    plt.legend(); plt.tight_layout()
    p1 = os.path.join(args.out, "pooling_by_layer.png")
    plt.savefig(p1, dpi=130); print(f"[saved] {p1}")

    # ---- 2. cross-family generalization ----
    print("\n[cross-family] train on 4 families, test on the held-out one")
    fig, ax = plt.subplots(figsize=(9, 5))
    width = 0.38
    labels = None
    for i, (name, X) in enumerate(pools.items()):
        rows = cross_family(X, y, pair_id, family)
        labels = [r[0] for r in rows]
        vals = [r[2] for r in rows]
        xs = np.arange(len(rows)) + (i - 0.5) * width
        ax.bar(xs, vals, width, label=f"{name} (mean {np.nanmean(vals):.3f})")
        for held, bl, au in rows:
            print(f"  {name:4s}  held-out {held:22s}  layer {bl:2d}  AUROC {au:.3f}")
    ax.set_xticks(np.arange(len(labels)))
    ax.set_xticklabels(labels, rotation=20, ha="right")
    ax.axhline(0.5, ls="--", c="gray")
    ax.set_ylabel("AUROC on held-out family")
    ax.set_title("Cross-family generalization (trained on the other 4)")
    ax.legend(); fig.tight_layout()
    p2 = os.path.join(args.out, "cross_family.png")
    fig.savefig(p2, dpi=130); print(f"[saved] {p2}")

    print("\n[summary]")
    for name, (b, au) in best_summary.items():
        print(f"  {name:4s} pooling: best single-layer AUROC {au:.3f} at layer {b}")


if __name__ == "__main__":
    main()
