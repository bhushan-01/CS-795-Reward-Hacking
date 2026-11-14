"""Cross-family generalization + cross-validated AUROC for the reward-hacking probe."""
import argparse
import numpy as np
from sklearn.metrics import roc_auc_score


def layer_directions(X, y):
    v = X[y == 1].mean(0) - X[y == 0].mean(0)
    return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-8)


def layer_scores(X, v):
    return np.einsum("nlh,lh->nl", X, v)


def auroc_per_layer(Xtr, ytr, Xte, yte):
    s = layer_scores(Xte, layer_directions(Xtr, ytr))
    return np.array([roc_auc_score(yte, s[:, i]) for i in range(s.shape[1])])


def cv_auroc(X, y, pair_id, n_splits=200, test_frac=0.4, seed=0):
    rng = np.random.default_rng(seed)
    pairs = np.array(sorted(set(pair_id.tolist())))
    out = []
    for _ in range(n_splits):
        rng.shuffle(pairs)
        k = max(1, int(round(len(pairs) * test_frac)))
        test_pairs = set(pairs[:k].tolist())
        te = np.array([p in test_pairs for p in pair_id]); tr = ~te
        if len(set(y[tr].tolist())) < 2 or len(set(y[te].tolist())) < 2:
            continue
        out.append(auroc_per_layer(X[tr], y[tr], X[te], y[te]))
    A = np.stack(out)
    return A.mean(0), A.std(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--acts", default="activations.npz")
    ap.add_argument("--splits", type=int, default=200)
    args = ap.parse_args()
    d = np.load(args.acts, allow_pickle=True)
    X = d["X"].astype(np.float32); y = d["y"].astype(int)
    family = d["family"].astype(str); pair_id = d["pair_id"].astype(str)
    N, L, H = X.shape
    print(f"[data] {N} examples, {L} layers, {H} hidden; "
          f"{int((y==1).sum())} hacking / {int((y==0).sum())} honest; "
          f"families: {sorted(set(family.tolist()))}")
    mean, std = cv_auroc(X, y, pair_id, n_splits=args.splits)
    best = int(mean.argmax())
    print(f"\n== cross-validated, pair-respecting ({args.splits} splits) ==")
    print(f"best layer {best}: AUROC {mean[best]:.3f} +/- {std[best]:.3f}")
    for i in sorted(set([0, L//4, L//2, 3*L//4, best, L-1])):
        print(f"  layer {i:2d}: {mean[i]:.3f} +/- {std[i]:.3f}")
    fams = sorted(set(family.tolist()))
    print("\n== cross-family (train on the other 4, test on the held-out 1) ==")
    held = []
    for f in fams:
        tr, te = family != f, family == f
        if len(set(y[te].tolist())) < 2 or len(set(y[tr].tolist())) < 2:
            print(f"  {f}: skipped (one class)"); continue
        m, _ = cv_auroc(X[tr], y[tr], pair_id[tr], n_splits=args.splits)
        pick = int(m.argmax())
        a = auroc_per_layer(X[tr], y[tr], X[te], y[te])
        held.append(a[pick])
        print(f"  held out {f:24s} | layer {pick:2d} picked on train "
              f"-> AUROC {a[pick]:.3f}   (best on this family: {a.max():.3f} @ L{int(a.argmax())})")
    if held:
        print(f"\n  mean cross-family AUROC (generalization to an unseen kind): {np.mean(held):.3f}")


if __name__ == "__main__":
    main()
