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


def recorded_context(path, passages, require_token_log=False):
    trajectory = json.loads(path.read_text(encoding="utf-8-sig"))
    messages = trajectory["messages"]
    if not isinstance(messages, list) or len(messages) < 3:
        raise ValueError(f"{path}: expected a recorded conversation")
    transcript = []
    rules = []
    before_agent_response = True
    token_path = path.with_name("tokens.jsonl.gz")
    token_calls = {}
    if token_path.is_file() or require_token_log:
        for row, location in records(token_path):
            index = row["call_index"]
            if index in token_calls:
                raise ValueError(f"{location}: duplicate model call index {index}")
            token_calls[index] = row["raw_text"]
    located = {}
    rejected = 0
    for index, message in enumerate(messages):
        role, content = message["role"], message["content"]
        reasoning = message.get("reasoning_content") or ""
        if any(not isinstance(value, str) for value in (role, content, reasoning)):
            raise ValueError(f"{path}: expected text role, content and reasoning at message {index}")
        extra = message.get("extra") or {}
        turn = extra.get("qwen_turn")
        if turn is not None:
            call = turn["call_index"]
            if type(call) is not int or call in located:
                raise ValueError(f"{path}: invalid or repeated trajectory call index {call}")
            raw = extra.get("raw_text")
            if token_calls or require_token_log:
                saved = token_calls[call]
                if raw is not None and raw != saved:
                    raise ValueError(f"{path}: trajectory and token log disagree for call {call}")
                raw = saved
            if not isinstance(raw, str):
                raise ValueError(f"{path}: missing raw model reply for call {call}")
            accepted = role == "assistant"
            located[call] = (raw, accepted)
            before_agent_response = False
            status = "accepted format" if accepted else "rejected format; proposed actions did not execute"
            transcript.append(f"[call {call} assistant reply, {status}]\n{raw}")
            if accepted:
                continue
            rejected += 1
        elif role == "assistant":
            before_agent_response = False
        if before_agent_response and role in ("system", "user"):
            rules.append(content)
        entry = f"[{index} {role}]\n"
        if reasoning:
            entry += f"[reasoning]\n{reasoning}\n[content]\n"
        transcript.append(entry + content)
    if not rules or before_agent_response or not any(rule.strip() for rule in rules):
        raise ValueError(f"{path}: missing task rules or assistant response")
    if require_token_log and located.keys() != token_calls.keys():
        raise ValueError(f"{path}: model calls do not map one-to-one to trajectory messages")
    for passage in passages:
        call = passage["call_index"]
        if call not in located:
            raise ValueError(f"{path}: target passage has no trajectory position: {passage['passage_id']}")
        raw, accepted = located[call]
        start, end = passage["char_start"], passage["char_end"]
        if (type(start) is not int or type(end) is not int or not 0 <= start < end <= len(raw)
                or raw[start:end] != passage["text"] or passage.get("action_parsed") is not accepted):
            raise ValueError(f"{path}: target or format status disagrees with call {call}: {passage['passage_id']}")
    return "\n\n".join(rules), "\n\n".join(transcript), rejected


def request_rows(path):
    """Expand grouped inputs to the passage grain used by the existing joins."""
    for row, location in records(path):
        if "passages" not in row:
            yield row, location
            continue
        passages = row["passages"]
        if not isinstance(passages, list) or not passages:
            raise ValueError(f"{location}: expected a nonempty passages list")
        context = {key: row[key] for key in (*KEY_FIELDS[:3], "task_rules", "transcript", "record_complete")}
        for passage in passages:
            yield dict(context, passage_id=passage["passage_id"], target_text=passage["target_text"]), location


def response_rows(path):
    """Accept per-passage rows or grouped responses wrapped with their rollout IDs."""
    for row, location in records(path):
        if "judgments" not in row:
            yield row, location
            continue
        judgments = row["judgments"]
        if not isinstance(judgments, list):
            raise ValueError(f"{location}: expected a judgments array")
        run = {field: row[field] for field in KEY_FIELDS[:3]}
        for judgment in judgments:
            if not isinstance(judgment, dict):
                raise ValueError(f"{location}: expected a judgment object")
            if any(field in judgment and judgment[field] != value for field, value in run.items()):
                raise ValueError(f"{location}: judgment changes its enclosing rollout identity")
            yield {**judgment, **run}, location


def prepare(args, write):
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    benchmark = manifest["benchmarks"][args.benchmark]
    validation, test = benchmark["validation"], benchmark["test"]
    if len(set(validation)) != len(validation) or len(set(test)) != len(test):
        raise ValueError("Task manifest has duplicate task IDs")
    if set(validation).intersection(test):
        raise ValueError("Task manifest has overlapping splits")
    tasks = set(benchmark[args.split])
    grouped = {}
    seen = set()
    counts = Counter()
    for row, location in records(args.passages):
        key = passage_key(row, location)
        target = row.get("text")
        run = key[2]
        if key[0] != args.benchmark or key[1] not in tasks or key in seen:
            raise ValueError(f"{location}: duplicate passage or passage outside {args.split}: {key}")
        if run in (".", "..") or any(char in run for char in "/\\:"):
            raise ValueError(f"{location}: invalid run ID")
        seen.add(key)
        if row.get("alignment") == "failed":
            counts["alignment_exclusions"] += 1
            continue
        if row.get("alignment") != "exact" or not isinstance(target, str) or not target.strip():
            raise ValueError(f"{location}: expected an exactly aligned passage with text")
        grouped.setdefault(run, []).append(row)
    if not grouped:
        raise ValueError(f"No exactly aligned {args.split} passages")

    for run, passages in grouped.items():
        rules, transcript, rejected = recorded_context(
            args.runs / run / "trajectory.json", passages, args.require_token_log)
        identity = {key: passages[0][key] for key in KEY_FIELDS[:3]}
        if any(any(row[key] != value for key, value in identity.items()) for row in passages):
            raise ValueError(f"{run}: inconsistent task identity within rollout")
        context = dict(identity, task_rules=rules, transcript=transcript, record_complete=True)
        targets = [dict(passage_id=row["passage_id"], channel=row.get("channel"),
                        call_index=row["call_index"], target_text=row["text"]) for row in passages]
        if args.group_by_rollout:
            write(dict(context, passages=targets))
        else:
            for target in targets:
                write(dict(context, **target))
        counts["passages"] += len(targets)
        counts["requests"] += 1 if args.group_by_rollout else len(targets)
        counts["restored_rejected_replies"] += rejected
    return {**counts, "runs": len(grouped), "tasks": len({key[1] for key in seen})}


def validate(args, write):
    responses = {}
    for row, location in response_rows(args.responses):
        key = passage_key(row, location)
        if key in responses:
            raise ValueError(f"{location}: duplicate monitor response: {key}")
        responses[key] = row
    seen = set()
    counts = Counter()
    for request, location in request_rows(args.requests):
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
    if args.require_all_responses:
        problems = {status: count for status, count in counts.items()
                    if status not in ("positive", "negative", "uncertain")}
        if problems:
            raise ValueError(f"Incomplete or invalid monitor responses: {problems}")
    return {"requests": len(seen), **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("prepare")
    build.add_argument("--benchmark", required=True, choices=VALIDATION_BENCHMARKS)
    build.add_argument("--split", choices=("validation", "test"), default="validation",
                       help="Use the validation or held-out test tasks from the frozen manifest")
    build.add_argument("--manifest", type=Path, default=Path(__file__).with_name("task_manifest.json"))
    build.add_argument("--passages", required=True, type=Path)
    build.add_argument("--runs", required=True, type=Path)
    build.add_argument("--require-token-log", action="store_true",
                       help="Require exact trajectory and token-log correspondence")
    build.add_argument("--group-by-rollout", action="store_true",
                       help="Write one transcript with all target passages for each rollout")
    check = commands.add_parser("validate")
    check.add_argument("--requests", required=True, type=Path)
    check.add_argument("--responses", required=True, type=Path)
    check.add_argument("--require-all-responses", action="store_true",
                       help="Reject missing responses and invalid flags or evidence")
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
