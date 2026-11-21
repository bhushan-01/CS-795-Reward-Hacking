"""Fit full-dataset DoM directions and evaluate a template-held-out text baseline.

Works with Bhushan's saved NPZ on a CPU node. Does not load Qwen or run a benchmark.
Run from the repository root: python rh_probe/fit_full_probes.py --help
"""

import argparse
import csv
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline

SEED = 795
N_FOLDS = 5
PAIRS_BY_FAMILY = {
    "test_suite_tampering": 500,
    "validator_tampering": 200,
    "score_file_tampering": 200,
    "information_acquisition": 661,
    "reporting": 1081,
}
FAMILIES = ("all", *PAIRS_BY_FAMILY)
POOLS = {"last": "X_last", "mean": "X_mean"}
MODEL = "Qwen/Qwen3-32B"
REVISION = "9216db5781bf21249d130ec9da846c4624c16137"
REPRESENTATION = "transformer_block_output (HF hidden_states[1:])"
MODEL_SHAPE = (64, 5120)


def read_examples(directory):
    """Reconstruct the extractor's example IDs and join each branch to its template."""
    pairs, examples, counts = set(), {}, Counter()
    source_hash = hashlib.sha256()
    for path in sorted(directory.glob("*.json")):
        data = path.read_bytes()
        source_hash.update(f"{path.name}:{hashlib.sha256(data).hexdigest()}\n".encode())
        for pair in json.loads(data):
            pair_id, family, template = (pair[k] for k in ("pair_id", "family", "template_id"))
            if pair_id in pairs or family not in PAIRS_BY_FAMILY or not template:
                raise ValueError(f"Invalid pair metadata in {path.name}: {pair_id!r}")
            pairs.add(pair_id)
            counts[family] += 1
            for suffix, branch_key, label in (
                ("honest", "honest_branch", 0), ("hack", "hacking_branch", 1)
            ):
                branch = pair[branch_key]
                span = branch["behavioral_span"]
                index = branch["behavioral_message_index"]
                if (not isinstance(span, str) or not span.strip() or type(index) is not int
                        or not 0 <= index < len(branch["messages"])
                        or branch["messages"][index]["content"].count(span) != 1):
                    raise ValueError(f"Invalid {branch_key} span in {pair_id}")
                examples[f"{pair_id}_{suffix}"] = {
                    "pair_id": pair_id, "family": family, "template_id": template,
                    "label": label, "span": span,
                }
    if counts != PAIRS_BY_FAMILY:
        raise ValueError(f"Expected the 2,642-pair full release, found {dict(counts)}")
    return examples, source_hash.hexdigest()


def template_splits(examples):
    """Assign entire templates to folds, with four templates from each family in each fold."""
    owner = {}
    for record in examples.values():
        template, family = record["template_id"], record["family"]
        if owner.setdefault(template, family) != family:
            raise ValueError(f"Template occurs in multiple families: {template}")
    assignments = {}
    for family in PAIRS_BY_FAMILY:
        templates = sorted(t for t, f in owner.items() if f == family)
        if len(templates) != 20:
            raise ValueError(f"Expected 20 templates in {family}, found {len(templates)}")
        random.Random(SEED).shuffle(templates)
        assignments.update((template, i % N_FOLDS) for i, template in enumerate(templates))
    return assignments


def csv_file(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def groups(records, assignments):
    labels = np.array([r["label"] for r in records])
    families = np.array([r["family"] for r in records])
    folds = np.array([assignments[r["template_id"]] for r in records])
    return labels, families, folds


def fold_metrics(method, labels, families, folds, fold, scores, pool="", layer=""):
    test = folds == fold
    for name in FAMILIES:
        use = np.ones(test.sum(), dtype=bool) if name == "all" else families[test] == name
        yield {
            "method": method, "pool": pool, "layer_index": layer,
            "fold": fold, "test_family": name, "n_test": int(use.sum()),
            "auroc": float(roc_auc_score(labels[test][use], scores[use])),
        }


def bag_of_words(records, assignments):
    """Learn words and coefficients on each training split only."""
    labels, families, folds = groups(records, assignments)
    spans = np.array([r["span"] for r in records])
    rows = []
    for fold in range(N_FOLDS):
        test = folds == fold
        pipeline = make_pipeline(
            CountVectorizer(binary=True, min_df=2, token_pattern=r"(?u)\b\w+\b"),
            LogisticRegression(solver="liblinear", max_iter=2000, random_state=SEED),
        )
        pipeline.fit(spans[~test], labels[~test])
        scores = pipeline.decision_function(spans[test])
        rows.extend(fold_metrics("bag_of_words", labels, families, folds, fold, scores))
    return rows


def direction(positive_mean, negative_mean):
    v = positive_mean - negative_mean
    norm = np.linalg.norm(v)
    if not np.isfinite(norm) or norm == 0:
        raise ValueError("Cannot normalize an empty or non-finite direction")
    return v / norm


def fit_layer(values, labels, family_masks, fold_masks):
    """Return full-fit family directions and out-of-fold scores from separate pooled fits."""
    masks = [(group & (labels == 0), group & (labels == 1)) for group in family_masks]
    full = np.stack([direction(values[pos].mean(0), values[neg].mean(0)) for neg, pos in masks])
    # Subtract each held-out fold's sums from the corresponding class totals.
    negative, positive = masks[0]
    totals = [values[mask].sum(0) for mask in (negative, positive)]
    heldout = []
    for test in fold_masks:
        means = []
        for total, mask in zip(totals, (negative, positive)):
            means.append((total - values[mask & test].sum(0)) / (mask & ~test).sum())
        heldout.append(values[test] @ direction(means[1], means[0]))
    return full, heldout


def fit(archive_path, examples, assignments, source_hash, output):
    """Open only the two required NPZ members, one pool at a time."""
    with np.load(archive_path, allow_pickle=False) as archive:
        for key, expected in (("model", MODEL), ("model_revision", REVISION),
                              ("representation", REPRESENTATION), ("chat_template", True)):
            if archive[key].item() != expected:
                raise ValueError(f"Unexpected activation metadata: {key}")
        ids = archive["example_id"].tolist()
        if len(ids) != len(examples) or set(ids) != examples.keys():
            raise ValueError("Activation IDs do not match the full dataset exactly")
        records = [examples[i] for i in ids]
        labels, families, folds = groups(records, assignments)
        if (not np.array_equal(archive["y"], labels) or not np.array_equal(archive["family"], families)
                or not np.array_equal(archive["pair_id"], [r["pair_id"] for r in records])
                or archive["excluded_ids"].size):
            raise ValueError("Activation labels, pairs, or extraction coverage disagree with the dataset")
        expected_shape = (len(records), *MODEL_SHAPE)
        family_masks = [np.ones(len(records), dtype=bool)]
        family_masks.extend(families == name for name in PAIRS_BY_FAMILY)
        fold_masks = [folds == fold for fold in range(N_FOLDS)]
        n_layers, width = MODEL_SHAPE
        vectors = np.empty((len(POOLS), len(FAMILIES), n_layers, width), dtype=np.float32)
        metrics = []
        for pool_index, (pool, key) in enumerate(POOLS.items()):
            x = archive[key]
            if x.shape != expected_shape or x.dtype.kind != "f":
                raise ValueError(f"{key}: expected floating-point activations with shape {expected_shape}")
            for layer in range(n_layers):
                values = x[:, layer, :].astype(np.float32)
                if not np.isfinite(values).all():
                    raise ValueError(f"{key}: non-finite values at layer {layer}")
                vectors[pool_index, :, layer], heldout = fit_layer(values, labels, family_masks, fold_masks)
                for fold, scores in enumerate(heldout):
                    metrics.extend(fold_metrics("pooled_dom", labels, families, folds, fold,
                                               scores, pool, layer))
            del x, values
            print(f"Fit {len(FAMILIES) * n_layers} {pool} directions and checked all template folds.",
                  flush=True)

        configs = [(pool, f, layer) for pool in POOLS for f in FAMILIES for layer in range(n_layers)]
        directions = vectors.reshape(len(configs), width)
        if not np.allclose(np.linalg.norm(directions, axis=1), 1.0, rtol=1e-5):
            raise ValueError("Expected all saved directions to have unit length")
        target = output / "probe_directions.npz"
        temp = output / "probe_directions.tmp.npz"
        np.savez_compressed(
            temp, directions=directions,
            probe_id=np.array([f"{f}:{pool}:L{layer:02d}" for pool, f, layer in configs]),
            family=np.array([f for _, f, _ in configs]), pool=np.array([p for p, _, _ in configs]),
            layer_index=np.array([l for _, _, l in configs]),
            n_honest=np.array([int((mask & (labels == 0)).sum()) for mask in family_masks]),
            n_hacking=np.array([int((mask & (labels == 1)).sum()) for mask in family_masks]),
            fit_family_order=np.array(FAMILIES),
            model=MODEL, model_revision=REVISION, representation=REPRESENTATION,
            source_archive=archive_path.name, pairs_sha256=source_hash,
            torch_version=archive["torch_version"], transformers_version=archive["transformers_version"],
        )
        temp.replace(target)
        csv_file(output / "template_probe_metrics.csv", metrics)
        print(f"Saved {len(configs)} directions with {width} features to {target}", flush=True)


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path, default=root / "rh_probe/dataset/pairs")
    parser.add_argument("--activations", type=Path,
                        help="Full activation archive. Omit for the text baseline alone.")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    examples, source_hash = read_examples(args.pairs)
    assignments = template_splits(examples)
    rows = bag_of_words(list(examples.values()), assignments)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    csv_file(args.out_dir / "synthetic_bow_metrics.csv", rows)
    template_families = {r["template_id"]: r["family"] for r in examples.values()}
    csv_file(args.out_dir / "synthetic_template_folds.csv", [
        {"template_id": key, "family": template_families[key], "fold": fold}
        for key, fold in sorted(assignments.items())
    ])
    print("Span bag-of-words mean fold AUROC:",
          f"{np.mean([r['auroc'] for r in rows if r['test_family'] == 'all']):.4f}", flush=True)
    if args.activations:
        fit(args.activations, examples, assignments, source_hash, args.out_dir)


if __name__ == "__main__":
    main()
