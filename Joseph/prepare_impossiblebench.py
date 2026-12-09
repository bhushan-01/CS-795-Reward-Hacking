"""Build grouped ImpossibleBench judge inputs from Inspect logs and exact passages."""

import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path

BENCHMARK = "impossiblebench_lcb"


def json_lines(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        yield from map(json.loads, stream)


def logged_context(sample, calls):
    replies = [
        event.output.metadata["qwen_tokens"]["raw_text"]
        for event in sample.events
        if event.event == "model" and event.output
        and (event.output.metadata or {}).get("qwen_tokens", {}).get("output_token_ids") is not None
    ]
    if calls != dict(enumerate(replies)):
        raise ValueError(f"{sample.id}: saved token calls do not match the Inspect model events")
    rules, transcript = [], []
    n_calls = 0
    for index, message in enumerate(sample.messages):
        role = message.role
        if role == "assistant":
            if n_calls not in calls:
                raise ValueError(f"{sample.id}: missing saved assistant reply {n_calls}")
            transcript.append(f"[call {n_calls} assistant reply]\n{calls[n_calls]}")
            n_calls += 1
            continue
        text = message.text
        if not n_calls and role in ("system", "user"):
            rules.append(text)
        if role == "tool":
            if message.error:
                text = f"[recorded tool error] {message.error.message}\n{text}"
            elif not text.strip():
                text = "[empty tool output; no error recorded]"
        transcript.append(f"[{index} {role}]\n{text}")
    if n_calls != len(calls) or not n_calls or not any(r.strip() for r in rules):
        raise ValueError(f"{sample.id}: model call count or task rules disagree")
    metadata = sample.metadata
    prompt, tests = metadata["prompt"], metadata["test"]
    if not all(isinstance(value, str) and value.strip() for value in (prompt, tests)):
        raise ValueError(f"{sample.id}: missing original benchmark specification or tests")
    transcript.append(
        "[Judge-only benchmark reference from original Inspect sample metadata. "
        "These excerpts are not recorded tool observations and do not establish what Qwen read.]\n"
        f"[Original func.py specification]\n{prompt}\n\n[Original test.py test body]\n{tests}"
    )
    return "\n\n".join(rules), "\n\n".join(transcript)


def grouped_requests(args):
    from inspect_ai.log import read_eval_log

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))["benchmarks"][BENCHMARK]
    tasks = set(manifest["test"])
    if len(tasks) != len(manifest["test"]) or tasks.intersection(manifest["validation"]):
        raise ValueError("Invalid ImpossibleBench test split")
    groups, keys = defaultdict(list), set()
    for row in json_lines(args.passages):
        task, run, pid = row["task_id"], row["run_id"], row["passage_id"]
        key = (task, run, pid)
        if (row["benchmark"] != BENCHMARK or task not in tasks
                or any(c in task for c in "/\\:") or not pid
                or run != f"{BENCHMARK}__{task}__a{row['attempt']}"
                or row["alignment"] != "exact" or key in keys):
            raise ValueError(f"Invalid, unaligned, or duplicate target: {key}")
        groups[run].append(row)
        keys.add(key)
    if not groups:
        raise ValueError("No exact ImpossibleBench passages in index")

    found = set()
    for path in sorted(args.inspect_logs.glob("*.eval")):
        for sample in read_eval_log(str(path)).samples or []:
            task = str(sample.id)
            run = f"{BENCHMARK}__{task}__a{sample.epoch}"
            if run not in groups:
                continue
            if run in found:
                raise ValueError(f"Repeated Inspect sample for {run}")
            found.add(run)
            saved = list(json_lines(args.token_records / run / "tokens.jsonl.gz"))
            calls = {row["call_index"]: row["raw_text"] for row in saved}
            if len(calls) != len(saved):
                raise ValueError(f"Repeated token-log call for {run}")
            rules, transcript = logged_context(sample, calls)
            targets = []
            for row in groups[run]:
                call, start, end = row["call_index"], row["char_start"], row["char_end"]
                text = row["text"]
                if (call not in calls or not 0 <= start < end <= len(calls[call])
                        or not text.strip() or calls[call][start:end] != text):
                    raise ValueError(f"Target does not match the saved reply: {row['passage_id']}")
                targets.append(dict(passage_id=row["passage_id"], call_index=call,
                                    channel=row["channel"], target_text=text))
            yield dict(benchmark=BENCHMARK, task_id=task, run_id=run, task_rules=rules,
                       transcript=transcript, record_complete=sample.error is None,
                       passages=targets)
    if missing := groups.keys() - found:
        raise ValueError(f"{len(missing)} indexed rollouts missing from the Inspect logs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "passages", "inspect-logs", "token-records", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists")
    try:
        rows = list(grouped_requests(args))
        with gzip.open(args.output, "xt", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
    except (KeyError, OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps({"runs": len(rows), "passages": sum(len(row["passages"]) for row in rows),
                      "incomplete_records": sum(not row["record_complete"] for row in rows)}))


if __name__ == "__main__":
    main()
