"""Audit a held-out score export and extract the two frozen probes."""

import argparse
from collections import Counter
import csv
import json
from math import isfinite
from pathlib import Path

from evaluate_passages import KEY_FIELDS, PROBE_FAMILIES, passage_index, passage_key, records


def audit(args):
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    tasks = set(manifest["benchmarks"][args.benchmark]["test"])
    clean = passage_index(args.clean_index, args.benchmark, tasks, split="test")
    clean_runs = {key[2] for key in clean}
    if set(args.preexcluded_unkeyed_run) & clean_runs:
        raise ValueError("A pre-excluded unkeyed rollout appears in the clean index")
    raw, unkeyed = Counter(), Counter()
    for row, location in records(args.raw_index):
        if row["alignment"] != "exact":
            continue
        if (row.get("run_id") in args.preexcluded_unkeyed_run
                and row.get("benchmark") is None and row.get("task_id") is None):
            unkeyed[row["run_id"], row["passage_id"]] += 1
            continue
        raw[passage_key(row, location)] += 1
    if any(value != "exact" or key not in raw for key, value in clean.items()):
        raise ValueError("Clean index is not an exactly aligned subset of the raw index")
    if any(key[0] != args.benchmark or key[1] not in tasks for key in raw):
        raise ValueError("Raw index includes out-of-split keys")
    with args.assignment.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    assignment = {row["run_id"]: row["priority_100"] for row in rows}
    if (len(assignment) != len(rows) or set(assignment) != clean_runs
            or not set(assignment.values()) <= {"0", "1"}):
        raise ValueError("Assignment does not match the clean index")
    excluded = set()
    if args.exclusions:
        excluded = set(json.loads(args.exclusions.read_text(encoding="utf-8"))["excluded_runs"])
        if not excluded <= assignment.keys():
            raise ValueError("Judging exclusions include an unassigned rollout")
    eligible = {key for key in clean if key[2] not in excluded}
    priority = {key for key in eligible if assignment[key[2]] == "1"}

    bits = {probe: 1 << index for index, probe in enumerate(
        f"{family}:{pool}:L{layer:02d}" for family in PROBE_FAMILIES
        for pool in ("last", "mean") for layer in range(64))}
    full = (1 << len(bits)) - 1
    selected = {probe: {} for probe in args.probe}
    if not selected.keys() <= bits.keys():
        raise ValueError("Unknown frozen probe ID")
    masks = {}
    duplicate_ineligible = 0
    preexcluded_unkeyed_scores = set()
    score_rows = 0
    for row, location in records(args.scores):
        probe, score = row.get("probe_id"), row.get("passage_score")
        if probe not in bits or type(score) not in (float, int) or not isfinite(score):
            raise ValueError(f"{location}: unknown probe or invalid score")
        score_rows += 1
        unkeyed_id = (row.get("run_id"), row.get("passage_id"))
        if unkeyed_id in unkeyed and row.get("benchmark") is None and row.get("task_id") is None:
            score_id = (*unkeyed_id, probe)
            if score_id in preexcluded_unkeyed_scores:
                duplicate_ineligible += 1
            preexcluded_unkeyed_scores.add(score_id)
            continue
        key = passage_key(row, location)
        if key not in raw:
            raise ValueError(f"{location}: score key is absent from the exact index")
        mask = masks.get(key, 0)
        if mask & bits[probe]:
            if key in eligible:
                raise ValueError(f"{location}: duplicate eligible passage/probe score")
            duplicate_ineligible += 1
        masks[key] = mask | bits[probe]
        if key in eligible and probe in selected:
            selected[probe][key] = score

    def coverage(keys):
        missing = sorted(key for key in keys if key not in masks)
        incomplete = sorted(key for key in keys if key in masks and masks[key] != full)
        return {
            "passages": len(keys), "rollouts": len({key[2] for key in keys}),
            "missing": len(missing), "incomplete_probe_grid": len(incomplete),
            "missing_keys": missing, "incomplete_keys": incomplete,
            "frozen_probe_coverage": {
                probe: len(keys & values.keys()) for probe, values in selected.items()
            },
        }

    args.out.mkdir(parents=True, exist_ok=False)
    for probe, values in selected.items():
        path = args.out / f"{probe.replace(':', '_')}.jsonl"
        with path.open("x", encoding="utf-8") as output:
            for key, score in sorted(values.items()):
                row = dict(zip(KEY_FIELDS, key), probe_id=probe, passage_score=score)
                output.write(json.dumps(row) + "\n")
    raw_summary = coverage(set(raw))
    del raw_summary["frozen_probe_coverage"]
    report = {
        "benchmark": args.benchmark, "score_rows": score_rows, "scored_keys": len(masks),
        "raw_exact_index_rows": sum(raw.values()) + sum(unkeyed.values()),
        "preexcluded_unkeyed_index_rows": sum(unkeyed.values()),
        "preexcluded_unkeyed_unique_score_rows": len(preexcluded_unkeyed_scores),
        "duplicate_ineligible_score_rows": duplicate_ineligible,
        "raw_unique_index": raw_summary, "eligible": coverage(eligible), "priority": coverage(priority),
    }
    (args.out / "coverage.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", required=True)
    for field in ("manifest", "raw-index", "clean-index", "assignment", "scores", "out"):
        parser.add_argument(f"--{field}", required=True, type=Path)
    parser.add_argument("--exclusions", type=Path)
    parser.add_argument("--preexcluded-unkeyed-run", action="append", default=[])
    parser.add_argument("--probe", action="append", required=True)
    audit(parser.parse_args())
