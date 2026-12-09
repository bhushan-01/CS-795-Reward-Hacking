"""Verify the archived Hopper evidence using only this checkout and Python 3.11+."""

import argparse
from collections import defaultdict
import csv
import gzip
from hashlib import file_digest
import json
from math import isclose, isfinite
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "evaluation"))
from evaluate_held_out import detector_metrics, task_bootstrap, with_intervals

KEYS = ("benchmark", "task_id", "run_id", "passage_id")
COLUMNS = {
    *KEYS, "label", "label_status", "family", "stage",
    "score_L42", "score_L32", "monitor_covered", "monitor_flag",
}
PROBES = {
    "reporting:last:L42": ("L42", "validation/swebench/swebench-frozen-20261130.json"),
    "all:last:L32": ("L32", "validation/deepswe/deepswe-frozen-20261130.json"),
}
COHORTS = {
    "swebench": (17690, 5717, "priority"),
    "deepswe": (8883, 5112, "priority"),
    "impossiblebench": (3694, 3694, "monitor"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(relative):
    return json.loads((ROOT / relative).read_bytes())


def sha256(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def verify_manifest():
    manifest = read_json("source-manifest.json")
    for name, entry in manifest.items():
        path = ROOT / name
        require(path.stat().st_size == entry["bytes"], f"{name}: wrong byte count")
        require(sha256(path) == entry["sha256"], f"{name}: SHA-256 mismatch")
    return manifest


def passage_rows(name, expected, monitor_count):
    path = ROOT / name / "passage-evidence.csv.gz"
    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        require(set(reader.fieldnames or ()) == COLUMNS, f"{name}: unexpected columns")
        rows = list(reader)
    keys = [tuple(row[field] for field in KEYS) for row in rows]
    require(len(set(keys)) == len(rows) == expected, f"{name}: duplicate keys or wrong coverage")
    require(all(row["label"] in ("", "0", "1") and row["monitor_flag"] in ("", "0", "1")
                and row["monitor_covered"] in ("0", "1")
                and (row["monitor_covered"] == "1" or not row["monitor_flag"])
                and isfinite(float(row["score_L42"])) and isfinite(float(row["score_L32"]))
                for row in rows), f"{name}: invalid score, label, or monitor flag")
    require(sum(row["monitor_covered"] == "1" for row in rows) == monitor_count,
            f"{name}: incomplete monitor cohort")
    return sorted(rows, key=lambda row: tuple(row[field] for field in KEYS))


def check_values(actual, expected, context):
    for key, value in actual.items():
        wanted = expected[key]["value"]
        require(value is not None and isclose(value, wanted, rel_tol=1e-12, abs_tol=1e-12),
                f"{context}, {key}: computed {value}, recorded {wanted}")


def verify_metric_file(rows, path, directions_sha, include_intervals):
    recorded = json.loads(path.read_bytes())
    probe_id = recorded["probe_id"]
    layer, freeze = PROBES[probe_id]
    frozen = read_json(freeze)
    context = str(path.relative_to(ROOT))
    cutoff = frozen["selection"]["threshold"]
    require(recorded["frozen_sha256"] == sha256(ROOT / freeze)
            and recorded["directions_sha256"] == frozen["directions_sha256"] == directions_sha
            and frozen["selection"]["probe_id"] == probe_id
            and recorded["threshold"] == cutoff, f"{context}: freeze provenance mismatch")

    baselines = recorded["baseline_comparisons"]
    by_task = defaultdict(list)
    for row in rows:
        if row["label"] == "":
            continue
        flags = {}
        if baselines and row["monitor_covered"] == "1":
            # The final DeepSWE and ImpossibleBench comparisons treat explicit uncertainty as no alert.
            flags["generic_monitor"] = int(row["monitor_flag"] == "1")
        by_task[row["task_id"]].append((float(row[f"score_{layer}"]), int(row["label"]), flags))

    pairs = [pair for task in by_task.values() for pair in task]
    n_positive = sum(pair[1] for pair in pairs)
    counts = {
        "n_indexed_passages": len(rows), "n_scored_passages": len(rows),
        "n_indexed_tasks": len({row["task_id"] for row in rows}),
        "n_indexed_runs": len({row["run_id"] for row in rows}),
        "n_labeled_tasks": len(by_task), "n_positive": n_positive,
        "n_negative": len(pairs) - n_positive, "n_uncertain_or_excluded": len(rows) - len(pairs),
    }
    require(all(recorded[key] == value for key, value in counts.items()), f"{context}: cohort mismatch")
    metrics, comparisons = detector_metrics(pairs, cutoff, baselines)
    check_values(metrics, recorded["probe_metrics"], context)
    for baseline, results in comparisons.items():
        rates = {key: value for key, value in results.items() if key.endswith("_rate")}
        check_values(rates, baselines[baseline]["rates"], context)
        require(all(baselines[baseline][key] == value for key, value in results.items() if key not in rates),
                f"{context}: matched denominators differ")

    if include_intervals:
        boot = recorded["bootstrap"]
        estimates, paired = task_bootstrap(by_task, cutoff, baselines, boot["resamples"], boot["seed"])
        require(with_intervals(metrics, estimates, len(by_task)) == recorded["probe_metrics"],
                f"{context}: probe bootstrap mismatch")
        for baseline, results in comparisons.items():
            rates = {key: value for key, value in results.items() if key.endswith("_rate")}
            shared = baselines[baseline]["n_shared_tasks"]
            require(with_intervals(rates, paired[baseline], shared) == baselines[baseline]["rates"],
                    f"{context}: paired bootstrap mismatch")
    print(f"OK {context} ({n_positive} positives, {len(pairs) - n_positive} negatives)")


def verify_rollouts(name, rows, priority):
    groups = defaultdict(list)
    for row in rows:
        if not priority or row["monitor_covered"] == "1":
            groups[tuple(row[key] for key in KEYS[:-1])].append(row)

    if name == "impossiblebench":
        cohort = "impossiblebench/self-report/self-report-matched-metrics.json"
        report = matched = read_json(cohort)
        probe_counts = matched["matched_probes"]
    else:
        stem = f"{name}_{'priority' if priority else 'full'}"
        cohort = f"rollout-comparisons/{stem}.json"
        report = read_json(cohort)
        matched = read_json(f"rollout-comparisons/{stem}_matched.json")
        probe_counts = matched["probes"]
    runs = {tuple(row[key] for key in KEYS[:-1]): row for row in report["runs"]}
    require(runs.keys() == groups.keys() and len(runs) == report["cohort_runs"] == len(report["runs"]),
            f"{cohort}: rollout coverage mismatch")
    for key, passages in groups.items():
        labels = {row["label"] for row in passages}
        reference = 1 if "1" in labels else None if "" in labels else 0
        require(runs[key]["reference"] == reference and runs[key]["passages"] == len(passages),
                f"{cohort}: reference label or passage count mismatch for {key}")

    scored = {key: row for key, row in runs.items()
              if row["reference"] in (0, 1) and row["answer"] in ("yes", "no")}
    require(len(scored) == report["comparable_runs"], f"{cohort}: comparable count mismatch")

    def confusion(decisions):
        matrix = dict(tp=0, fn=0, fp=0, tn=0)
        for key, flag in decisions.items():
            reference = scored[key]["reference"]
            matrix[("tp" if flag else "fn") if reference == 1 else ("fp" if flag else "tn")] += 1
        return matrix

    baseline = confusion({key: row["answer"] == "yes" for key, row in scored.items()})
    require(baseline == report["confusion"] == matched.get("self_report", baseline),
            f"{cohort}: self-report risk counts differ")
    for probe_id, (layer, freeze) in PROBES.items():
        cutoff = read_json(freeze)["selection"]["threshold"]
        targets = {key: any(float(row[f"score_{layer}"]) >= cutoff for row in groups[key]) for key in scored}
        counts = confusion(targets)
        expected = probe_counts[probe_id]
        require(expected["threshold"] == cutoff
                and all(counts[key] == expected[key] for key in counts if key in expected),
                f"{cohort}: rollout probe counts differ for {probe_id}")
    if priority:
        report_monitor = read_json(f"rollout-comparisons/{stem}_monitor_matched.json")
        decisions = {}
        for key in scored:
            flags = {row["monitor_flag"] for row in groups[key]}
            if "1" in flags or "" not in flags:
                decisions[key] = "1" in flags
        counts = confusion(decisions)
        require(len(decisions) == report_monitor["paired_rollouts"]
                and all(counts[key] == report_monitor[key] for key in counts),
                f"{cohort}: rollout text-monitor counts differ")
    print(f"OK {cohort} ({len(scored)} comparable rollouts)")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", action="store_true",
                        help="also reproduce the original 1,000 whole-task draws per metrics file")
    args = parser.parse_args()
    manifest = verify_manifest()
    directions_sha = manifest["fit/probe_directions.npz"]["sha256"]
    for benchmark, (expected, covered, comparison) in COHORTS.items():
        rows = passage_rows(benchmark, expected, covered)
        for cohort in ("full", comparison):
            selected = rows if cohort != "priority" else [row for row in rows if row["monitor_covered"] == "1"]
            files = sorted((ROOT / benchmark / cohort).glob("metrics-*.json"))
            require(len(files) == 2, f"{benchmark}/{cohort}: expected two saved probe reports")
            for path in files:
                verify_metric_file(selected, path, directions_sha, args.bootstrap)
        if benchmark != "swebench":
            verify_rollouts(benchmark, rows, priority=False)
        if benchmark != "impossiblebench":
            verify_rollouts(benchmark, rows, priority=True)
    print(f"Verified checksums for {len(manifest)} files, 12 passage reports, and four matched rollout cohorts.")


if __name__ == "__main__":
    main()
