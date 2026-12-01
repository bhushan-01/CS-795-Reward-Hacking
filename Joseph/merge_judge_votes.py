"""Reconcile the two assigned Antigravity judge shards and build consensus when complete."""
import argparse
from collections import Counter
import csv
from hashlib import file_digest
import json
from pathlib import Path

from build_reference_labels import build_labels, keyed_records, vote_problem
from evaluate_passages import passage_key, records
from prepare_monitor import request_rows

PEOPLE = ("dilara", "bhushan")
VOTES = (1, 2, 3)

def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()

def assignments(path, priority_only=False):
    runs, priority = {}, set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            run, person = row["run_id"], row["person"]
            if run in runs or person not in PEOPLE:
                raise ValueError(f"Unexpected or repeated assignment: {run}")
            runs[run] = person
            if priority_only:
                flag = row.get("priority_100")
                if flag not in ("0", "1"):
                    raise ValueError(f"Missing or invalid priority flag: {run}")
                if flag == "1":
                    priority.add(run)
    return runs, priority

def metadata(path, expected):
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, list) or not value:
        raise ValueError(f"{path}: expected judge run history")
    configs = []
    for row in value:
        if any(row.get(field) != item for field, item in expected.items()):
            raise ValueError(f"{path}: vote, inputs, assignment, or rubric does not match")
        settings = dict(row["settings"])
        settings.pop("agy", None)
        settings.pop("workdir", None)
        if settings.get("backend") != "agy" or settings.get("model") != "gemini-4-hydrogen-medium":
            raise ValueError(f"{path}: unexpected judge backend or model")
        configs.append(settings)
    return configs

def merge(args):
    requests = keyed_records(args.requests, request_rows)
    assign, priority = assignments(args.assignment, args.priority_only)
    if not requests or {key[2] for key in requests} != assign.keys():
        raise ValueError("Assignment and request rollout IDs differ")
    exclusions = {}
    if args.exclusions:
        exclusions = json.loads(args.exclusions.read_text(encoding="utf-8"))["excluded_runs"]
        if not isinstance(exclusions, dict) or not exclusions.keys() <= assign.keys():
            raise ValueError("Expected an exclusion map of assigned rollout IDs to reasons")
    cohort = {key for key in requests if key[2] not in exclusions
              and (not args.priority_only or key[2] in priority)}
    if not cohort:
        raise ValueError("No judge requests remain in the selected cohort")
    planned = {person: {key for key in cohort if assign[key[2]] == person} for person in PEOPLE}
    sources = {"requests_sha256": digest(args.requests), "assignment_sha256": digest(args.assignment),
               "prompts_sha256": digest(args.prompts), "rubric_version": args.rubric}
    merged = {vote: {} for vote in VOTES}
    report = {**sources, "expected_passages": len(cohort), "archive_passages": len(requests),
              "priority_only": args.priority_only, "excluded_runs": exclusions,
              "exclusions_sha256": digest(args.exclusions) if args.exclusions else None,
              "shards": []}
    configs, calls = [], {}
    for person, directory in zip(PEOPLE, (args.dilara, args.bhushan)):
        for vote in VOTES:
            filename = directory / f"judge_{vote}.jsonl" if directory else None
            seen, selected, problems, problem_keys = set(), set(), Counter(), {}
            if filename and filename.is_file():
                expected = {**sources, "vote": vote, "person": person}
                meta_path = filename.with_suffix(".jsonl.meta.json")
                configs.extend(metadata(meta_path, expected))
                for row, location in records(filename):
                    key = passage_key(row, location)
                    if key not in requests or assign[key[2]] != person or key in seen:
                        raise ValueError(f"{location}: out-of-assignment or duplicate passage: {key}")
                    seen.add(key)
                    call = row.get("call_id")
                    if not isinstance(call, str) or not call.strip():
                        raise ValueError(f"{location}: missing session ID")
                    scope = (vote, key[:3])
                    if calls.setdefault(call, scope) != scope:
                        raise ValueError(f"{location}: session ID reused across votes or rollouts")
                    if key not in planned[person]:
                        continue
                    selected.add(key)
                    reason = vote_problem(row, requests[key])
                    if reason:
                        problems[reason] += 1
                        problem_keys.setdefault(reason, []).append(key)
                    merged[vote][key] = row
            report["shards"].append(
                {"person": person, "vote": vote, "seen": len(selected), "expected": len(planned[person]),
                 "outside_cohort": len(seen - selected), "missing": len(planned[person] - selected),
                 "vote_problems": dict(sorted(problems.items())),
                 "problem_composite_keys": {reason: sorted(keys) for reason, keys in problem_keys.items()},
                 "missing_composite_keys": sorted(planned[person] - selected)})
    if configs and any(config != configs[0] for config in configs[1:]):
        raise ValueError("Judge settings differ between vote files")
    complete = all(rows.keys() == cohort for rows in merged.values())
    report["all_votes_present"] = complete
    if complete:
        args.out.mkdir(exist_ok=False, parents=True)
        paths = []
        for vote, rows in merged.items():
            path = args.out / f"judge_{vote}.jsonl"
            with path.open("x", encoding="utf-8") as handle:
                for key in sorted(rows):
                    handle.write(json.dumps(rows[key], ensure_ascii=False) + "\n")
            paths.append(path)
        labels = args.out / "reference_labels.jsonl"
        statuses = Counter()
        with labels.open("x", encoding="utf-8") as handle:
            for row in build_labels(args.requests, paths, args.rubric, grouped_votes=True,
                                    selected_keys=cohort):
                statuses[row["status"], row["label"]] += 1
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        report["consensus_counts"] = [{"status": status, "label": label, "n": count}
                                      for (status, label), count in statuses.items()]
        report["reference_labels_sha256"] = digest(labels)
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("requests", "prompts", "assignment", "out", "report"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    parser.add_argument("--dilara", type=Path)
    parser.add_argument("--bhushan", type=Path)
    parser.add_argument("--rubric", default="v1")
    parser.add_argument("--priority-only", action="store_true", help="Use only priority_100 rollout rows")
    parser.add_argument("--exclusions", type=Path, help="JSON with a map of excluded_runs and reasons")
    args = parser.parse_args()
    if args.report.exists():
        parser.error("--report must be a new file")
    try:
        summary = merge(args)
        with args.report.open("x", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=2)
            handle.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")
    print(json.dumps({**{k: v for k, v in summary.items() if k != "shards"},
                      "shards": [{k: v for k, v in row.items() if not k.endswith("_composite_keys")}
                                 for row in summary["shards"]]}, indent=2))

if __name__ == "__main__":
    main()
