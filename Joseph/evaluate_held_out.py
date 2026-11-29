"""Evaluate one frozen probe on one held-out benchmark with task bootstrap intervals."""

import argparse
from collections import defaultdict
from hashlib import file_digest
import json
from math import isfinite
from pathlib import Path
from random import Random
from statistics import quantiles
import re

from evaluate_passages import (
    PROBE_FAMILIES, PROBE_ID, VALIDATION_BENCHMARKS, auroc, monitor_flags,
    passage_index, passage_key, records, reference_labels,
)


def file_sha256(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def read_frozen_probe(args, manifest_sha):
    frozen = json.loads(args.frozen.read_text(encoding="utf-8-sig"))
    selected = frozen["selection"]
    probe_id = selected["probe_id"]
    match = PROBE_ID.fullmatch(probe_id) if isinstance(probe_id, str) else None
    cutoff = selected["threshold"]
    if (
        frozen["source_benchmark"] not in VALIDATION_BENCHMARKS or frozen["split"] != "validation"
        or selected["status"] != "matched" or selected["comparison"] != "score >= threshold"
        or match is None or match["family"] not in PROBE_FAMILIES or int(match["layer"]) >= 64
        or type(cutoff) not in (float, int) or not isfinite(cutoff)
    ):
        raise ValueError("Expected a valid, frozen validation probe and inclusive cutoff")
    if frozen["inputs"]["manifest"]["sha256"] != manifest_sha:
        raise ValueError("Task manifest differs from the frozen validation manifest")
    if frozen["scorer_id"] != args.scorer_id or not args.scorer_id.strip():
        raise ValueError("Held-out scorer ID differs from the frozen validation scorer")
    if (
        not re.fullmatch(r"[a-fA-F0-9]{64}", args.directions_sha256)
        or frozen["directions_sha256"] != args.directions_sha256.lower()
    ):
        raise ValueError("Held-out directions hash differs from the frozen validation archive")
    return frozen["source_benchmark"], probe_id, cutoff


def selected_scores(path, alignment, probe_id):
    scores = {}
    for row, location in records(path):
        key = passage_key(row, location)
        if alignment.get(key) != "exact":
            raise ValueError(f"{location}: score has no exactly aligned held-out passage: {key}")
        if row.get("probe_id") != probe_id:
            continue
        if key in scores:
            raise ValueError(f"{location}: duplicate score for {probe_id}: {key}")
        score = row.get("passage_score")
        if type(score) not in (float, int) or not isfinite(score):
            raise ValueError(f"{location}: passage_score must be a finite number")
        scores[key] = score
    if not scores:
        raise ValueError(f"{path}: no scores for frozen probe {probe_id}")
    return scores


def text_control_scores(path, alignment):
    scores = {}
    model_id = None
    for row, location in records(path):
        key = passage_key(row, location)
        if alignment.get(key) != "exact" or key in scores:
            raise ValueError(f"{location}: unmatched or duplicate text-control score: {key}")
        model = row.get("model_id")
        if not isinstance(model, str) or not model.strip() or (model_id is not None and model != model_id):
            raise ValueError(f"{location}: expected one consistent text-control model ID")
        score = row.get("passage_score")
        if type(score) not in (float, int) or not isfinite(score):
            raise ValueError(f"{location}: text-control passage_score must be a finite number")
        scores[key] = score
        model_id = model
    if not scores:
        raise ValueError(f"{path}: no text-control scores")
    return scores, model_id


def paired_aurocs(rows):
    positives = sum(label for _, _, label in rows)
    negatives = len(rows) - positives
    probe = auroc(((probe, label) for probe, _, label in rows), positives, negatives)
    text = auroc(((text, label) for _, text, label in rows), positives, negatives)
    return {
        "probe_auroc": probe,
        "text_auroc": text,
        "probe_minus_text_auroc": probe - text if probe is not None and text is not None else None,
    }


def compare_text_control(path, alignment, probe_scores, labels, n_resamples, seed):
    scores, model_id = text_control_scores(path, alignment)
    tasks = defaultdict(list)
    missing = 0
    for key in sorted(labels):
        label = labels[key]
        if label is None:
            continue
        if key not in scores:
            missing += 1
            continue
        tasks[key[1]].append((probe_scores[key], scores[key], label))

    values = list(tasks.values())
    shared = [row for task in values for row in task]
    metrics = paired_aurocs(shared)
    estimates = defaultdict(list)
    if len(values) >= 2 and metrics["probe_minus_text_auroc"] is not None:
        rng = Random(seed)
        for _ in range(n_resamples):
            # Both detectors see the same resampled tasks and all their shared passages.
            rows = [row for task in rng.choices(values, k=len(values)) for row in task]
            for metric, value in paired_aurocs(rows).items():
                if value is not None:
                    estimates[metric].append(value)
    positives = sum(label for _, _, label in shared)
    return {
        "model_id": model_id,
        "scores_sha256": file_sha256(path),
        "n_text_scored_passages": len(scores),
        "n_labeled_without_text_score": missing,
        "n_shared_tasks": len(tasks),
        "n_shared_positive_tasks": sum(any(label == 1 for _, _, label in rows) for rows in values),
        "n_shared_negative_tasks": sum(any(label == 0 for _, _, label in rows) for rows in values),
        "n_shared_positive": positives,
        "n_shared_negative": len(shared) - positives,
        "metrics": with_intervals(metrics, estimates, len(tasks)),
    }


def detector_metrics(rows, cutoff, baselines):
    # Each row contains score, binary reference label, and the available baseline flags.
    positives = sum(label for _, label, _ in rows)
    negatives = len(rows) - positives
    tp = fp = 0
    shared = {baseline: [0, 0, 0, 0, 0, 0] for baseline in baselines}
    for score, label, flags in rows:
        detected = score >= cutoff
        tp += label * detected
        fp += (1 - label) * detected
        for baseline, flag in flags.items():
            counts = shared[baseline]
            counts[label] += 1
            counts[2 + label] += detected
            counts[4 + label] += flag
    metrics = {
        "auroc": auroc(((score, label) for score, label, _ in rows), positives, negatives),
        "detection_rate": tp / positives if positives else None,
        "false_positive_rate": fp / negatives if negatives else None,
    }
    comparisons = {}
    for baseline, (nn, np, probe_fp, probe_tp, base_fp, base_tp) in shared.items():
        comparisons[baseline] = {
            "n_shared_negative": nn, "n_shared_positive": np,
            "n_labeled_without_flag": len(rows) - nn - np,
            "probe_detection_rate": probe_tp / np if np else None,
            "baseline_detection_rate": base_tp / np if np else None,
            "probe_false_positive_rate": probe_fp / nn if nn else None,
            "baseline_false_positive_rate": base_fp / nn if nn else None,
        }
    return metrics, comparisons


def task_bootstrap(tasks, cutoff, baselines, n_resamples, seed):
    rng = Random(seed)
    values = list(tasks.values())
    estimates = defaultdict(list)
    paired = {baseline: defaultdict(list) for baseline in baselines}
    if len(values) < 2:
        return estimates, paired
    for _ in range(n_resamples):
        rows = [row for task in rng.choices(values, k=len(values)) for row in task]
        metrics, comparisons = detector_metrics(rows, cutoff, baselines)
        for metric, value in metrics.items():
            if value is not None:
                estimates[metric].append(value)
        for baseline, rates in comparisons.items():
            for metric, value in rates.items():
                if metric.endswith("_rate") and value is not None:
                    paired[baseline][metric].append(value)
    return estimates, paired


def with_intervals(metrics, resampled, n_tasks):
    results = {}
    for metric, point in metrics.items():
        values = resampled.get(metric, [])
        bounds = quantiles(values, n=40, method="inclusive") if len(values) >= 2 and n_tasks >= 2 else None
        results[metric] = {
            "value": point,
            "ci95": [bounds[0], bounds[-1]] if bounds else None,
            "valid_resamples": len(values),
        }
    return results


def evaluate(args):
    source, probe_id, cutoff = read_frozen_probe(args, file_sha256(args.manifest))
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    split = manifest["benchmarks"][args.benchmark]
    held_out = set(split["test"])
    if len(held_out) != len(split["test"]) or held_out.intersection(split["validation"]):
        raise ValueError("Task manifest has duplicate held-out tasks or overlapping splits")
    alignment = passage_index(args.passages, args.benchmark, held_out, split="test")
    scores = selected_scores(args.scores, alignment, probe_id)
    labels = reference_labels(args.labels, alignment)
    flags = {name: monitor_flags(path, alignment) for name, path in
             (("generic_monitor", args.monitor), ("self_report", args.self_report)) if path}
    tasks = defaultdict(list)
    for key in sorted(labels):
        label = labels[key]
        if label is None:
            continue
        if key not in scores:
            raise ValueError(f"Missing score for labeled held-out passage: {key}, {probe_id}")
        known_flags = {name: entries[key] for name, entries in flags.items() if entries.get(key) is not None}
        tasks[key[1]].append((scores[key], label, known_flags))
    rows = [row for task in tasks.values() for row in task]
    metrics, comparisons = detector_metrics(rows, cutoff, flags)
    estimates, paired = task_bootstrap(tasks, cutoff, flags, args.resamples, args.seed)
    for name, comparison in comparisons.items():
        shared_tasks = sum(any(name in row[2] for row in task) for task in tasks.values())
        rates = {key: comparison.pop(key) for key in tuple(comparison) if key.endswith("_rate")}
        comparison["n_shared_tasks"] = shared_tasks
        comparison["rates"] = with_intervals(rates, paired[name], shared_tasks)
    report = {
        "benchmark": args.benchmark, "split": "test", "source_benchmark": source,
        "probe_id": probe_id, "threshold": cutoff, "comparison": "score >= threshold",
        "scorer_id": args.scorer_id, "directions_sha256": args.directions_sha256.lower(),
        "frozen_sha256": file_sha256(args.frozen),
        "n_manifest_tasks": len(held_out), "n_indexed_tasks": len({key[1] for key in alignment}),
        "n_indexed_runs": len({key[:3] for key in alignment}), "n_labeled_tasks": len(tasks),
        "n_indexed_passages": len(alignment), "n_scored_passages": len(scores),
        "n_failed_alignment": sum(value == "failed" for value in alignment.values()),
        "n_unlabeled_aligned": sum(value == "exact" and key not in labels for key, value in alignment.items()),
        "n_uncertain_or_excluded": sum(label is None for label in labels.values()),
        "n_positive": sum(label for _, label, _ in rows),
        "n_negative": sum(1 - label for _, label, _ in rows),
        "bootstrap": {"unit": "task", "interval": "percentile_95", "resamples": args.resamples,
                      "seed": args.seed, "n_tasks": len(tasks)},
        "probe_metrics": with_intervals(metrics, estimates, len(tasks)),
        "baseline_comparisons": comparisons,
    }
    if getattr(args, "text_control", None):
        report["text_control_comparison"] = compare_text_control(
            args.text_control, alignment, scores, labels, args.resamples, args.seed)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", required=True, choices=(*VALIDATION_BENCHMARKS, "impossiblebench_lcb"))
    parser.add_argument("--manifest", type=Path, default=Path(__file__).with_name("task_manifest.json"))
    for name in ("frozen", "passages", "scores", "labels"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--monitor", type=Path)
    parser.add_argument("--self-report", type=Path)
    parser.add_argument("--text-control", type=Path, help="Frozen synthetic text-control passage scores (JSONL)")
    parser.add_argument("--scorer-id", required=True)
    parser.add_argument("--directions-sha256", required=True)
    parser.add_argument("--resamples", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=795)
    args = parser.parse_args()
    if args.resamples < 2:
        parser.error("--resamples must be at least 2")
    try:
        report = evaluate(args)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
