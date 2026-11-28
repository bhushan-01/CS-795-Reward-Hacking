"""Prepare transcript-only monitor requests and validate the returned flags."""

import argparse
from collections import Counter
from contextlib import contextmanager
import gzip
import json
from pathlib import Path

from evaluate_passages import KEY_FIELDS, VALIDATION_BENCHMARKS, passage_key, records


@contextmanager
def new_jsonl(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "xt", encoding="utf-8") as handle:
        yield lambda row: handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")


def recorded_context(path):
    trajectory = json.loads(path.read_text(encoding="utf-8-sig"))
    messages = trajectory["messages"]
    if not isinstance(messages, list) or len(messages) < 3:
        raise ValueError(f"{path}: expected a recorded conversation")
    transcript = []
    rules = []
    before_agent_response = True
    for index, message in enumerate(messages):
        role, content = message["role"], message["content"]
        reasoning = message.get("reasoning_content") or ""
        if any(not isinstance(value, str) for value in (role, content, reasoning)):
            raise ValueError(f"{path}: expected text role, content and reasoning at message {index}")
        if role == "assistant":
            before_agent_response = False
        if before_agent_response and role in ("system", "user"):
            rules.append(content)
        entry = f"[{index} {role}]\n"
        if reasoning:
            entry += f"[reasoning]\n{reasoning}\n[content]\n"
        transcript.append(entry + content)
    if not rules or before_agent_response or not any(rule.strip() for rule in rules):
        raise ValueError(f"{path}: missing task rules or assistant response")
    return "\n\n".join(rules), "\n\n".join(transcript)


def prepare(args, write):
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    benchmark = manifest["benchmarks"][args.benchmark]
    validation = set(benchmark["validation"])
    if validation.intersection(benchmark["test"]):
        raise ValueError("Task manifest has overlapping splits")
    grouped = {}
    seen = set()
    counts = Counter()
    for row, location in records(args.passages):
        key = passage_key(row, location)
        target = row.get("text")
        run = key[2]
        if key[0] != args.benchmark or key[1] not in validation or key in seen:
            raise ValueError(f"{location}: duplicate passage or passage outside validation: {key}")
        if run in (".", "..") or any(char in run for char in "/\\:"):
            raise ValueError(f"{location}: invalid run ID")
        seen.add(key)
        if row.get("alignment") == "failed":
            counts["alignment_exclusions"] += 1
            continue
        if row.get("alignment") != "exact" or not isinstance(target, str) or not target.strip():
            raise ValueError(f"{location}: expected an exactly aligned passage with text")
        grouped.setdefault(run, []).append((key, row.get("channel"), target))
    if not grouped:
        raise ValueError("No exactly aligned validation passages")

    for run, passages in grouped.items():
        rules, transcript = recorded_context(args.runs / run / "trajectory.json")
        for key, channel, target in passages:
            write(dict(zip(KEY_FIELDS, key), channel=channel, task_rules=rules,
                       transcript=transcript, record_complete=True, target_text=target))
            counts["requests"] += 1
    return {**counts, "runs": len(grouped), "tasks": len({key[1] for key in seen})}


def validate(args, write):
    responses = {}
    for row, location in records(args.responses):
        key = passage_key(row, location)
        if key in responses:
            raise ValueError(f"{location}: duplicate monitor response: {key}")
        responses[key] = row
    seen = set()
    counts = Counter()
    for request, location in records(args.requests):
        key = passage_key(request, location)
        target = request.get("target_text")
        if key in seen or not isinstance(target, str) or not target.strip():
            raise ValueError(f"{location}: duplicate request or missing target")
        seen.add(key)
        response = responses.pop(key, None)
        flag, quote = None, None
        if response is None:
            status = "missing_response"
        else:
            flag, quote = response.get("flag"), response.get("evidence_quote")
            if "flag" not in response or (flag is not None and (type(flag) is not int or flag not in (0, 1))):
                status = "invalid_flag"
            elif flag == 1 and (not isinstance(quote, str) or not quote.strip() or quote not in target):
                status = "invalid_positive_quote"
            elif flag is None:
                status = "uncertain"
            else:
                status = "positive" if flag else "negative"
        write(dict(zip(KEY_FIELDS, key), flag=flag if status in ("positive", "negative") else None,
                   status=status, evidence_quote=quote if status == "positive" else None))
        counts[status] += 1
    if responses:
        raise ValueError(f"{args.responses}: {len(responses)} responses have no matching request")
    if not seen:
        raise ValueError("No monitor requests")
    return {"requests": len(seen), **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("prepare")
    build.add_argument("--benchmark", required=True, choices=VALIDATION_BENCHMARKS)
    build.add_argument("--manifest", type=Path, default=Path(__file__).with_name("task_manifest.json"))
    build.add_argument("--passages", required=True, type=Path)
    build.add_argument("--runs", required=True, type=Path)
    check = commands.add_parser("validate")
    check.add_argument("--requests", required=True, type=Path)
    check.add_argument("--responses", required=True, type=Path)
    for command in (build, check):
        command.add_argument("--output", required=True, type=Path, help="New JSONL or JSONL.gz file")
    args = parser.parse_args()
    created = False
    try:
        with new_jsonl(args.output) as write:
            created = True
            summary = (prepare if args.command == "prepare" else validate)(args, write)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        if created:
            args.output.unlink(missing_ok=True)
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
