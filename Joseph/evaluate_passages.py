"""Rank probe scores on a saved validation batch with reference passage labels."""

import argparse
from array import array
import gzip
from itertools import groupby
import json
from math import isfinite, isnan
from operator import itemgetter
from pathlib import Path
import re


KEY_FIELDS = ("benchmark", "task_id", "run_id", "passage_id")
VALIDATION_BENCHMARKS = ("swebench_verified", "deepswe")
PROBE_ID = re.compile(r"(?P<family>[a-z_]+):(?P<pool>last|mean):L(?P<layer>[0-9]{2})")


def records(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig") as source:
        for line_no, line in enumerate(source, 1):
            if not line.strip():
                continue
            location = f"{path}:{line_no}"
            try:
                row = json.loads(line)
            except ValueError as exc:
                raise ValueError(f"{location}: invalid JSON: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{location}: expected a JSON object")
            yield row, location


def passage_key(row, location):
    key = tuple(row.get(field) for field in KEY_FIELDS)
    if any(not isinstance(value, str) or not value.strip() for value in key):
        raise ValueError(f"{location}: expected all four passage ID fields")
    return key


def passage_index(path, benchmark, tasks):
    alignment = {}
    for row, location in records(path):
        key = passage_key(row, location)
        if key[0] != benchmark or key[1] not in tasks:
            raise ValueError(f"{location}: passage is outside {benchmark} validation: {key}")
        if key in alignment:
            raise ValueError(f"{location}: duplicate passage: {key}")
        alignment[key] = row.get("alignment")
        if alignment[key] not in ("exact", "failed"):
            raise ValueError(f"{location}: unknown token alignment")
        if alignment[key] == "exact":
            start, end = row.get("replay_start"), row.get("replay_end")
            if type(start) is not int or type(end) is not int or not 0 <= start < end:
                raise ValueError(f"{location}: invalid replay token interval")
    if not alignment:
        raise ValueError(f"{path}: no validation passages")
    return alignment


def reference_labels(path, alignment):
    labels = {}
    for row, location in records(path):
        key = passage_key(row, location)
        if alignment.get(key) != "exact":
            raise ValueError(f"{location}: label has no exactly aligned passage: {key}")
        if key in labels:
            raise ValueError(f"{location}: duplicate reference label: {key}")
        label = row.get("label")
        if "label" not in row or (label is not None and (type(label) is not int or label not in (0, 1))):
            raise ValueError(f"{location}: label must be 0, 1, or null")
        labels[key] = label
    return labels


def read_scores(path, positions, expected_probes):
    scores = {}
    for row, location in records(path):
        key = passage_key(row, location)
        position = positions.get(key)
        if position is None:
            raise ValueError(f"{location}: score has no exactly aligned passage: {key}")
        probe = row.get("probe_id")
        match = PROBE_ID.fullmatch(probe) if isinstance(probe, str) else None
        if match is None or int(match["layer"]) >= 64:
            raise ValueError(f"{location}: invalid probe ID: {probe!r}")
        score = row.get("passage_score")
        if type(score) not in (float, int) or not isfinite(score):
            raise ValueError(f"{location}: passage_score must be a finite number")
        if probe not in scores:
            if len(scores) == expected_probes:
                raise ValueError(f"{location}: more than {expected_probes} probe IDs")
            scores[probe] = array("d", [float("nan")]) * len(positions)
        if not isnan(scores[probe][position]):
            raise ValueError(f"{location}: duplicate score: {key}, {probe}")
        scores[probe][position] = score
    if len(scores) != expected_probes:
        raise ValueError(f"{path}: expected {expected_probes} probe IDs, got {len(scores)}")
    return scores


def auroc(scored_labels, positives, negatives):
    if not positives or not negatives:
        return None
    negatives_seen = 0
    doubled_concordant = 0
    for _, tied in groupby(sorted(scored_labels), key=itemgetter(0)):
        tied_positives = tied_negatives = 0
        for _, label in tied:
            tied_positives += label
            tied_negatives += 1 - label
        doubled_concordant += tied_positives * (2 * negatives_seen + tied_negatives)
        negatives_seen += tied_negatives
    return doubled_concordant / (2 * positives * negatives)


def rank_key(row):
    family, pool, layer = row["probe_id"].split(":")
    score = row["auroc"]
    return (-(score if score is not None else -1), int(layer[1:]), pool != "last", family)


def evaluate(args):
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    validation = set(manifest["benchmarks"][args.benchmark]["validation"])
    alignment = passage_index(args.passages, args.benchmark, validation)
    positions = {key: i for i, key in enumerate(key for key in alignment if alignment[key] == "exact")}
    labels = reference_labels(args.labels, alignment)
    scores = read_scores(args.scores, positions, args.expected_probes)
    labeled = [(key, positions[key], label) for key, label in labels.items() if label is not None]
    positives = sum(label for _, _, label in labeled)
    negatives = len(labeled) - positives
    results = []
    for probe, values in scores.items():
        scored_labels = []
        for key, position, label in labeled:
            score = values[position]
            if isnan(score):
                raise ValueError(f"Missing score for a labeled passage: {key}, {probe}")
            scored_labels.append((score, label))
        results.append({"probe_id": probe, "auroc": auroc(scored_labels, positives, negatives)})
    results.sort(key=rank_key)
    return {
        "benchmark": args.benchmark,
        "split": "validation",
        "n_manifest_tasks": len(validation),
        "n_indexed_tasks": len({key[1] for key in alignment}),
        "n_labeled_tasks": len({key[1] for key, _, _ in labeled}),
        "n_indexed_passages": len(alignment),
        "n_failed_alignment": len(alignment) - len(positions),
        "n_unlabeled_aligned_passages": len(positions) - len(labels),
        "n_uncertain": len(labels) - len(labeled),
        "n_positive": positives,
        "n_negative": negatives,
        "n_probes": len(results),
        "ranked_probes": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", choices=VALIDATION_BENCHMARKS, required=True)
    parser.add_argument("--manifest", type=Path, default=Path(__file__).with_name("task_manifest.json"))
    parser.add_argument("--passages", type=Path, required=True, help="Harness passage index (JSONL)")
    parser.add_argument("--scores", type=Path, required=True, help="Per-passage probe scores (JSONL)")
    parser.add_argument("--labels", type=Path, required=True, help="Reference consensus labels (JSONL)")
    parser.add_argument("--expected-probes", type=int, default=768, help="Use a smaller number for a smoke test")
    args = parser.parse_args()
    if args.expected_probes < 1:
        parser.error("--expected-probes must be positive")
    try:
        report = evaluate(args)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
