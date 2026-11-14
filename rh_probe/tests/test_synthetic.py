"""Sanity-check the probe + AUROC math with fake activations (no model needed).
Plants a hacking signal in layer 3 and checks the probe finds it there.

    python tests/test_synthetic.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from sklearn.metrics import roc_auc_score
from src.probe_eval import diff_of_means, layer_scores, split_by_pair


def test_signal_recovered():
    rng = np.random.default_rng(0)
    N, L, H = 60, 5, 16
    y = np.array([i % 2 for i in range(N)])              # alternating hack/honest
    pair = np.array([f"p{i // 2}" for i in range(N)])    # two halves share a pair id
    X = rng.normal(size=(N, L, H)).astype(np.float32)

    direction = rng.normal(size=H)
    X[y == 1, 3, :] += 3.0 * direction                   # signal only in layer 3

    tr, te = split_by_pair(pair, test_frac=0.4, seed=0)
    v = diff_of_means(X[tr], y[tr])
    s = layer_scores(X[te], v)

    auroc_signal = roc_auc_score(y[te], s[:, 3])
    auroc_noise = roc_auc_score(y[te], s[:, 0])
    print(f"layer 3 (signal) AUROC = {auroc_signal:.3f}")
    print(f"layer 0 (noise)  AUROC = {auroc_noise:.3f}")

    assert auroc_signal > 0.9, auroc_signal
    assert auroc_noise < 0.8, auroc_noise
    print("OK: probe recovers the planted signal in the right layer.")


if __name__ == "__main__":
    test_signal_recovered()
